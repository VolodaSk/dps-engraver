# DPS Engraver – doplnok do KiCadu (laser / CNC gravírovanie DPS)
# Copyright (C) 2026 Vladimír Zibura <vladimir.zibura@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Tento program je slobodný softvér: môžete ho šíriť a/alebo upravovať podľa
# GNU General Public License verzie 3 alebo (podľa vašej voľby) neskoršej,
# ako ju vydala Free Software Foundation. Program je šírený BEZ AKEJKOĽVEK
# ZÁRUKY. Podrobnosti v súbore LICENSE.
"""SpaceMouse (3Dconnexion) priamo cez Windows HID – bez SDK.

KiCad 10 si SpaceMouse berie cez 3DxWare navlib len pre svoje plátna, okno doplnku
nič nedostane. Preto čítame HID hlásenia priamo (zdieľané otvorenie, 3DxWare
môže bežať ďalej). Vlákno ukladá posledný stav osí, GUI si ho číta časovačom.
"""
import ctypes
import sys
import threading
from ctypes import wintypes

VIDS = ("vid_046d", "vid_256f")
# 3Dconnexion PID pod Logitech VID (aby sme nechytili obyčajnú myš)
LOGI_PIDS = {"c603", "c605", "c606", "c621", "c623", "c625", "c626", "c627", "c628", "c629", "c62b", "c640"}


class GUID(ctypes.Structure):
    _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD), ("Data3", wintypes.WORD),
                ("Data4", ctypes.c_ubyte * 8)]


class SP_DEVICE_INTERFACE_DATA(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("InterfaceClassGuid", GUID),
                ("Flags", wintypes.DWORD), ("Reserved", ctypes.c_void_p)]


class HIDP_CAPS(ctypes.Structure):
    _fields_ = [("Usage", wintypes.USHORT), ("UsagePage", wintypes.USHORT),
                ("InputReportByteLength", wintypes.USHORT), ("OutputReportByteLength", wintypes.USHORT),
                ("FeatureReportByteLength", wintypes.USHORT), ("Reserved", wintypes.USHORT * 17),
                ("Counts", wintypes.USHORT * 10)]


def _paths():
    """[(cesta, dĺžka hlásenia)] – multi-axis controller (usage page 1, usage 8)."""
    if sys.platform != "win32":
        return []
    hid = ctypes.WinDLL("hid")
    setupapi = ctypes.WinDLL("setupapi")
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    setupapi.SetupDiGetClassDevsW.restype = ctypes.c_void_p
    setupapi.SetupDiGetClassDevsW.argtypes = [ctypes.POINTER(GUID), wintypes.LPCWSTR, wintypes.HWND, wintypes.DWORD]
    setupapi.SetupDiEnumDeviceInterfaces.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(GUID),
                                                     wintypes.DWORD, ctypes.POINTER(SP_DEVICE_INTERFACE_DATA)]
    setupapi.SetupDiGetDeviceInterfaceDetailW.argtypes = [ctypes.c_void_p, ctypes.POINTER(SP_DEVICE_INTERFACE_DATA),
                                                          ctypes.c_void_p, wintypes.DWORD,
                                                          ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
    setupapi.SetupDiDestroyDeviceInfoList.argtypes = [ctypes.c_void_p]
    k32.CreateFileW.restype = wintypes.HANDLE
    k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                                wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    hid.HidD_GetPreparsedData.argtypes = [wintypes.HANDLE, ctypes.POINTER(ctypes.c_void_p)]
    hid.HidD_FreePreparsedData.argtypes = [ctypes.c_void_p]
    hid.HidP_GetCaps.argtypes = [ctypes.c_void_p, ctypes.POINTER(HIDP_CAPS)]

    guid = GUID()
    hid.HidD_GetHidGuid(ctypes.byref(guid))
    h = setupapi.SetupDiGetClassDevsW(ctypes.byref(guid), None, None, 0x12)
    out = []
    i = 0
    while True:
        ifd = SP_DEVICE_INTERFACE_DATA()
        ifd.cbSize = ctypes.sizeof(ifd)
        if not setupapi.SetupDiEnumDeviceInterfaces(h, None, ctypes.byref(guid), i, ctypes.byref(ifd)):
            break
        i += 1
        need = wintypes.DWORD()
        setupapi.SetupDiGetDeviceInterfaceDetailW(h, ctypes.byref(ifd), None, 0, ctypes.byref(need), None)
        buf = ctypes.create_string_buffer(need.value)
        ctypes.cast(buf, ctypes.POINTER(wintypes.DWORD))[0] = 8 if ctypes.sizeof(ctypes.c_void_p) == 8 else 6
        if not setupapi.SetupDiGetDeviceInterfaceDetailW(h, ctypes.byref(ifd), buf, need, None, None):
            continue
        path = ctypes.wstring_at(ctypes.addressof(buf) + 4)
        p = path.lower()
        if not any(v in p for v in VIDS):
            continue
        if "vid_046d" in p and not any("pid_" + x in p for x in LOGI_PIDS):
            continue
        fh = k32.CreateFileW(path, 0, 3, None, 3, 0, None)   # len dotaz na caps
        if fh in (None, wintypes.HANDLE(-1).value):
            continue
        pp = ctypes.c_void_p()
        if hid.HidD_GetPreparsedData(fh, ctypes.byref(pp)):
            caps = HIDP_CAPS()
            hid.HidP_GetCaps(pp, ctypes.byref(caps))
            hid.HidD_FreePreparsedData(pp)
            if caps.UsagePage == 1 and caps.Usage == 8:
                out.append((path, caps.InputReportByteLength))
        k32.CloseHandle(fh)
    setupapi.SetupDiDestroyDeviceInfoList(h)
    return out


class SpaceMouse:
    def __init__(self, on_log=None):
        self.on_log = on_log or (lambda t: None)
        self.axes = [0] * 6          # tx ty tz rx ry rz
        self.buttons = 0
        self._handles = []
        self._stop = False

    def start(self):
        try:
            devs = _paths()
        except Exception as e:
            self.on_log("SpaceMouse: chyba hľadania – %s" % e)
            return False
        if not devs:
            self.on_log("SpaceMouse: nenájdená")
            return False
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        for path, rlen in devs:
            fh = k32.CreateFileW(path, 0x80000000, 3, None, 3, 0, None)   # GENERIC_READ, zdieľané
            if fh in (None, wintypes.HANDLE(-1).value):
                self.on_log("SpaceMouse: nedá sa otvoriť (chyba %d)" % ctypes.get_last_error())
                continue
            self._handles.append(fh)
            threading.Thread(target=self._loop, args=(fh, max(rlen, 16)), daemon=True).start()
        if self._handles:
            self.on_log("SpaceMouse: pripojená (%d rozhranie)" % len(self._handles))
        return bool(self._handles)

    def _loop(self, fh, rlen):
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.ReadFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD,
                                 ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
        buf = ctypes.create_string_buffer(rlen)
        n = wintypes.DWORD()
        while not self._stop:
            if not k32.ReadFile(fh, buf, rlen, ctypes.byref(n), None):
                break
            self._parse(bytes(buf.raw[:n.value]))

    def _parse(self, d):
        if len(d) < 2:
            return

        def i16(o):
            return int.from_bytes(d[o:o + 2], "little", signed=True)
        rid = d[0]
        if rid == 1 and len(d) >= 13:          # novšie modely: všetkých 6 osí naraz
            self.axes = [i16(1 + 2 * k) for k in range(6)]
        elif rid == 1 and len(d) >= 7:
            self.axes[0:3] = [i16(1), i16(3), i16(5)]
        elif rid == 2 and len(d) >= 7:
            self.axes[3:6] = [i16(1), i16(3), i16(5)]
        elif rid == 3:
            self.buttons = int.from_bytes(d[1:], "little")

    def stop(self):
        self._stop = True
        if sys.platform != "win32":
            return
        k32 = ctypes.WinDLL("kernel32")
        k32.CancelIoEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
        k32.CloseHandle.argtypes = [wintypes.HANDLE]
        for fh in self._handles:
            try:
                k32.CancelIoEx(fh, None)
                k32.CloseHandle(fh)
            except Exception:
                pass
        self._handles = []
