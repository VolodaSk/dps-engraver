# DPS Engraver – doplnok do KiCadu (laser / CNC gravírovanie DPS)
# Copyright (C) 2026 Vladimír Zibura <vladimir.zibura@gmail.com>
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Tento program je slobodný softvér: môžete ho šíriť a/alebo upravovať podľa
# GNU General Public License verzie 3 alebo (podľa vašej voľby) neskoršej,
# ako ju vydala Free Software Foundation. Program je šírený BEZ AKEJKOĽVEK
# ZÁRUKY. Podrobnosti v súbore LICENSE.
"""Texty sprievodcu a náhľadu výsledku vo všetkých jazykoch: id → (sk, en, de, cs, pl, ru, hu)."""

W = {
    # --- sprievodca: názvy krokov ---
    "s1": ("Príprava", "Preparation", "Vorbereitung", "Příprava", "Przygotowanie", "Подготовка", "Előkészítés"),
    "s2": ("Pripojiť a Home", "Connect and Home", "Verbinden und Home", "Připojit a Home", "Połącz i Home", "Подключить и Home", "Csatlakozás és Home"),
    "s3": ("Nula X/Y", "Zero X/Y", "Null X/Y", "Nula X/Y", "Zero X/Y", "Ноль X/Y", "X/Y nulla"),
    "s4": ("Sonda Z", "Probe Z", "Sonde Z", "Sonda Z", "Sonda Z", "Щуп Z", "Z tapintás"),
    "s5": ("Autolevel strany F", "Autolevel side F", "Autolevel Seite F", "Autolevel strany F", "Autolevel strony F", "Автолевел стороны F", "Autolevel F oldal"),
    "s6": ("Frézovať stranu F", "Mill side F", "Seite F fräsen", "Frézovat stranu F", "Frezuj stronę F", "Фрезеровать сторону F", "F oldal marása"),
    "s7": ("Výmena za vrták", "Change to drill", "Wechsel zum Bohrer", "Výměna za vrták", "Wymiana na wiertło", "Замена на сверло", "Csere fúróra"),
    "s8": ("Sonda Z – vrták", "Probe Z – drill", "Sonde Z – Bohrer", "Sonda Z – vrták", "Sonda Z – wiertło", "Щуп Z – сверло", "Z tapintás – fúró"),
    "s9": ("Vŕtať referenčné diery", "Drill reference holes", "Referenzlöcher bohren", "Vrtat referenční díry", "Wierć otwory referencyjne", "Сверлить реперные отверстия", "Referenciafuratok fúrása"),
    "s10": ("Výmena späť a otočenie", "Change back and flip", "Zurückwechseln und wenden", "Výměna zpět a otočení", "Wymiana z powrotem i obrót", "Обратная замена и переворот", "Visszacsere és fordítás"),
    "s11": ("Strana B.Cu", "Side B.Cu", "Seite B.Cu", "Strana B.Cu", "Strona B.Cu", "Сторона B.Cu", "B.Cu oldal"),
    "s12": ("Sonda Z – strana B", "Probe Z – side B", "Sonde Z – Seite B", "Sonda Z – strana B", "Sonda Z – strona B", "Щуп Z – сторона B", "Z tapintás – B oldal"),
    "s13": ("Bod 1", "Point 1", "Punkt 1", "Bod 1", "Punkt 1", "Точка 1", "1. pont"),
    "s14": ("Bod 2", "Point 2", "Punkt 2", "Bod 2", "Punkt 2", "Точка 2", "2. pont"),
    "s15": ("Autolevel strany B", "Autolevel side B", "Autolevel Seite B", "Autolevel strany B", "Autolevel strony B", "Автолевел стороны B", "Autolevel B oldal"),
    "s16": ("Frézovať stranu B", "Mill side B", "Seite B fräsen", "Frézovat stranu B", "Frezuj stronę B", "Фрезеровать сторону B", "B oldal marása"),
    "s17": ("Hotovo", "Done", "Fertig", "Hotovo", "Gotowe", "Готово", "Kész"),
    # --- sprievodca: návody ---
    "t1": ("Upni do vretena V-frézu a upni polotovar (väčší ako doska, aspoň o 4 mm na každej strane). "
           "Pod kus daj obetnú podložku – referenčné diery sa budú vŕtať skrz.\n\n"
           "Tlačidlo prepne doplnok na CNC, stranu F.Cu a zapne referenčné diery.",
           "Clamp the V-bit in the spindle and fix the blank (larger than the board, at least 4 mm on each side). "
           "Put a spoilboard under it – the reference holes will be drilled through.\n\n"
           "The button switches the plugin to CNC, side F.Cu and turns on reference holes.",
           "V-Fräser in die Spindel und Rohling spannen (größer als die Platine, mind. 4 mm je Seite). "
           "Opferplatte darunter – die Referenzlöcher werden durchgebohrt.\n\n"
           "Die Taste schaltet auf CNC, Seite F.Cu und aktiviert die Referenzlöcher.",
           "Upni do vřetena V-frézu a upni polotovar (větší než deska, aspoň o 4 mm na každé straně). "
           "Pod kus dej obětní podložku – referenční díry se budou vrtat skrz.\n\n"
           "Tlačítko přepne doplněk na CNC, stranu F.Cu a zapne referenční díry.",
           "Zamocuj frez V we wrzecionie i półfabrykat (większy od płytki, min. 4 mm z każdej strony). "
           "Podłóż podkład – otwory referencyjne będą wiercone na wylot.\n\n"
           "Przycisk przełącza na CNC, stronę F.Cu i włącza otwory referencyjne.",
           "Зажми V-фрезу в шпинделе и закрепи заготовку (больше платы минимум на 4 мм с каждой стороны). "
           "Подложи жертвенную подложку – реперные отверстия сверлятся насквозь.\n\n"
           "Кнопка переключит на CNC, сторону F.Cu и включит реперные отверстия.",
           "Fogd be a V-marót az orsóba és rögzítsd a nyersdarabot (minden oldalon legalább 4 mm-rel nagyobb a lapnál). "
           "Tegyél alá áldozati lapot – a referenciafuratok átmennek.\n\n"
           "A gomb CNC-re, F.Cu oldalra vált és bekapcsolja a referenciafuratokat."),
    "t2": ("Pripoj sa k stroju a daj Home (nájde koncové spínače).",
           "Connect to the machine and run Home (finds the limit switches).",
           "Mit der Maschine verbinden und Home ausführen (findet die Endschalter).",
           "Připoj se ke stroji a dej Home (najde koncové spínače).",
           "Połącz się z maszyną i wykonaj Home (znajdzie krańcówki).",
           "Подключись к станку и выполни Home (найдёт концевики).",
           "Csatlakozz a géphez és futtasd a Home-ot (megkeresi a végálláskapcsolókat)."),
    "t3": ("Šípkami nabehni hrotom frézy nad miesto, kde má byť ĽAVÝ DOLNÝ roh dosky "
           "(referenčná diera bude ešte 3 mm vľavo dole – musí byť na kuse).\n\nPotom stlač tlačidlo.",
           "Use the arrows to move the bit tip over the spot for the LOWER LEFT board corner "
           "(the reference hole is another 3 mm lower left – it must be on the blank).\n\nThen press the button.",
           "Mit den Pfeilen die Fräserspitze über die LINKE UNTERE Platinenecke fahren "
           "(das Referenzloch liegt noch 3 mm links unten – muss auf dem Stück sein).\n\nDann die Taste drücken.",
           "Šipkami najeď hrotem frézy nad místo, kde má být LEVÝ DOLNÍ roh desky "
           "(referenční díra bude ještě 3 mm vlevo dole – musí být na kusu).\n\nPak stiskni tlačítko.",
           "Strzałkami najedź grotem frezu nad miejsce LEWEGO DOLNEGO rogu płytki "
           "(otwór referencyjny będzie jeszcze 3 mm w lewo w dół – musi być na kawałku).\n\nPotem naciśnij przycisk.",
           "Стрелками подведи кончик фрезы к месту ЛЕВОГО НИЖНЕГО угла платы "
           "(реперное отверстие будет ещё на 3 мм левее и ниже – должно быть на заготовке).\n\nЗатем нажми кнопку.",
           "A nyilakkal vidd a maró hegyét a lap BAL ALSÓ sarka fölé "
           "(a referenciafurat még 3 mm-rel balra lent lesz – a darabon kell lennie).\n\nAztán nyomd meg a gombot."),
    "t4": ("Pripni krokosvorku na frézu, druhý vodič na meď. Fréza musí byť nad meďou (max ~10 mm).\n\n"
           "Sonda zíde dolu, zmeria dvakrát a vyjde 5 mm hore.",
           "Clip the probe lead to the bit, the other wire to the copper. The bit must be above the copper (max ~10 mm).\n\n"
           "The probe goes down, measures twice and retracts 5 mm.",
           "Krokodilklemme an den Fräser, zweiten Draht ans Kupfer. Der Fräser muss über dem Kupfer sein (max. ~10 mm).\n\n"
           "Die Sonde fährt runter, misst zweimal und fährt 5 mm hoch.",
           "Připni krokosvorku na frézu, druhý vodič na měď. Fréza musí být nad mědí (max ~10 mm).\n\n"
           "Sonda sjede dolů, změří dvakrát a vyjede 5 mm nahoru.",
           "Przypnij krokodylek do frezu, drugi przewód do miedzi. Frez musi być nad miedzią (maks. ~10 mm).\n\n"
           "Sonda zjedzie w dół, zmierzy dwa razy i podniesie się o 5 mm.",
           "Прикрепи зажим к фрезе, второй провод к меди. Фреза должна быть над медью (макс. ~10 мм).\n\n"
           "Щуп опустится, измерит дважды и поднимется на 5 мм.",
           "Csíptesd a krokodilcsipeszt a maróra, a másik vezetéket a rézre. A maró a réz fölött legyen (max. ~10 mm).\n\n"
           "A tapintó lemegy, kétszer mér és 5 mm-t felemelkedik."),
    "t5": ("Sonda zmeria výšky medi v mriežke cez celú dosku. Krokosvorka ostáva pripnutá.",
           "The probe measures copper heights in a grid over the whole board. Keep the clip attached.",
           "Die Sonde misst die Kupferhöhen im Raster über die ganze Platine. Klemme bleibt dran.",
           "Sonda změří výšky mědi v mřížce přes celou desku. Krokosvorka zůstává připnutá.",
           "Sonda zmierzy wysokości miedzi w siatce na całej płytce. Krokodylek zostaje przypięty.",
           "Щуп измерит высоты меди сеткой по всей плате. Зажим остаётся.",
           "A tapintó rácsban méri a réz magasságát az egész lapon. A csipesz maradjon rajta."),
    "t6": ("ODOPNI krokosvorku. Fréza vyfrézuje izoláciu a naznačí diery vrátane dvoch referenčných "
           "(a ak je zapnutý výrez, vyfrézuje obrys do polovice hrúbky).\n\n"
           "Priebeh uvidíš v náhľade žltozelene. Počkaj, kým bude hotovo.",
           "UNCLIP the probe. The bit mills the isolation and marks the holes incl. the two reference holes "
           "(and, if the outline cut is on, mills the outline to half thickness).\n\n"
           "Progress shows yellow-green in the preview. Wait until it is done.",
           "Klemme ABNEHMEN. Der Fräser fräst die Isolation und markiert die Löcher inkl. der zwei Referenzlöcher "
           "(bei aktivem Ausschnitt auch die Kontur bis zur halben Dicke).\n\n"
           "Der Fortschritt erscheint gelbgrün in der Vorschau. Warten, bis fertig.",
           "ODEPNI krokosvorku. Fréza vyfrézuje izolaci a naznačí díry včetně dvou referenčních "
           "(a když je zapnutý výřez, vyfrézuje obrys do poloviny tloušťky).\n\n"
           "Průběh uvidíš v náhledu žlutozeleně. Počkej, až bude hotovo.",
           "ODEPNIJ krokodylek. Frez wyfrezuje izolację i zaznaczy otwory, w tym dwa referencyjne "
           "(a przy włączonym wycięciu – obrys do połowy grubości).\n\n"
           "Postęp zobaczysz w podglądzie na żółtozielono. Poczekaj do końca.",
           "ОТКЛЮЧИ зажим. Фреза выфрезерует изоляцию и наметит отверстия, включая два реперных "
           "(а при включённом вырезе – контур до половины толщины).\n\n"
           "Ход работы виден в превью жёлто-зелёным. Дождись окончания.",
           "VEDD LE a csipeszt. A maró kimarja a szigetelést és kijelöli a furatokat a két referenciafurattal együtt "
           "(bekapcsolt kivágásnál a körvonalat is a vastagság feléig).\n\n"
           "A haladás sárgászölden látszik az előnézetben. Várd meg a végét."),
    "t7": ("Tlačidlo vyjde nástrojom hore. Vymeň frézu za vrták (napr. Ø1 mm).\n\n"
           "Kusom NEHÝB a nestláčaj X0/Y0 – nula X/Y ostáva.",
           "The button raises the tool. Swap the bit for a drill (e.g. Ø1 mm).\n\n"
           "Do NOT move the blank and don't press X0/Y0 – the X/Y zero stays.",
           "Die Taste fährt das Werkzeug hoch. Fräser gegen Bohrer tauschen (z. B. Ø1 mm).\n\n"
           "Stück NICHT bewegen und nicht X0/Y0 drücken – die X/Y-Null bleibt.",
           "Tlačítko vyjede nástrojem nahoru. Vyměň frézu za vrták (např. Ø1 mm).\n\n"
           "Kusem NEHÝBEJ a nemačkej X0/Y0 – nula X/Y zůstává.",
           "Przycisk podniesie narzędzie. Wymień frez na wiertło (np. Ø1 mm).\n\n"
           "NIE ruszaj kawałkiem i nie naciskaj X0/Y0 – zero X/Y zostaje.",
           "Кнопка поднимет инструмент. Замени фрезу на сверло (например Ø1 мм).\n\n"
           "НЕ двигай заготовку и не нажимай X0/Y0 – ноль X/Y сохраняется.",
           "A gomb felemeli a szerszámot. Cseréld a marót fúróra (pl. Ø1 mm).\n\n"
           "NE mozdítsd a darabot és ne nyomd meg az X0/Y0-t – az X/Y nulla megmarad."),
    "t8": ("Vrták má inú dĺžku – zmeraj znova Z0. Krokosvorku pripni na vrták.",
           "The drill has a different length – measure Z0 again. Clip the probe to the drill.",
           "Der Bohrer hat eine andere Länge – Z0 neu messen. Klemme an den Bohrer.",
           "Vrták má jinou délku – změř znovu Z0. Krokosvorku připni na vrták.",
           "Wiertło ma inną długość – zmierz ponownie Z0. Krokodylek przypnij do wiertła.",
           "У сверла другая длина – измерь Z0 заново. Зажим на сверло.",
           "A fúró más hosszúságú – mérd újra a Z0-t. A csipeszt a fúróra tedd."),
    "t9": ("ODOPNI krokosvorku. Vrták prejde 2 referenčné diery skrz kus.",
           "UNCLIP the probe. The drill makes 2 reference holes through the blank.",
           "Klemme ABNEHMEN. Der Bohrer bohrt 2 Referenzlöcher durch das Stück.",
           "ODEPNI krokosvorku. Vrták projede 2 referenční díry skrz kus.",
           "ODEPNIJ krokodylek. Wiertło przewierci 2 otwory referencyjne na wylot.",
           "ОТКЛЮЧИ зажим. Сверло просверлит 2 реперных отверстия насквозь.",
           "VEDD LE a csipeszt. A fúró 2 referenciafuratot fúr át a darabon."),
    "t10": ("Tlačidlo vyjde hore. Vymeň vrták späť za V-frézu.\n\n"
            "Kus OTOČ ZĽAVA DOPRAVA (okolo zvislej osi) a upni ho – stačí približne na to isté miesto.",
            "The button raises the tool. Swap the drill back for the V-bit.\n\n"
            "FLIP the blank LEFT TO RIGHT (around the vertical axis) and clamp it – roughly the same place is enough.",
            "Die Taste fährt hoch. Bohrer zurück gegen den V-Fräser tauschen.\n\n"
            "Stück VON LINKS NACH RECHTS WENDEN (um die senkrechte Achse) und spannen – ungefähr an dieselbe Stelle.",
            "Tlačítko vyjede nahoru. Vyměň vrták zpět za V-frézu.\n\n"
            "Kus OTOČ ZLEVA DOPRAVA (kolem svislé osy) a upni ho – stačí přibližně na stejné místo.",
            "Przycisk podniesie narzędzie. Wymień wiertło z powrotem na frez V.\n\n"
            "OBRÓĆ kawałek Z LEWA NA PRAWO (wokół osi pionowej) i zamocuj – mniej więcej w tym samym miejscu.",
            "Кнопка поднимет инструмент. Верни V-фрезу вместо сверла.\n\n"
            "ПЕРЕВЕРНИ заготовку СЛЕВА НАПРАВО (вокруг вертикальной оси) и закрепи – примерно на том же месте.",
            "A gomb felemeli a szerszámot. Cseréld vissza a fúrót V-maróra.\n\n"
            "FORDÍTSD meg a darabot BALRÓL JOBBRA (függőleges tengely körül) és rögzítsd – nagyjából ugyanoda."),
    "t11": ("Doplnok prepne na spodnú stranu (zrkadlí ju).", "The plugin switches to the bottom side (mirrors it).",
            "Das Plugin schaltet auf die Unterseite (gespiegelt).", "Doplněk přepne na spodní stranu (zrcadlí ji).",
            "Wtyczka przełączy na spód (lustrzanie).", "Плагин переключится на нижнюю сторону (зеркально).",
            "A bővítmény az alsó oldalra vált (tükrözve)."),
    "t12": ("Nabehni frézou nad meď, pripni krokosvorku a zmeraj Z0.", "Move the bit over the copper, clip the probe and measure Z0.",
            "Fräser über das Kupfer fahren, Klemme anbringen und Z0 messen.", "Najeď frézou nad měď, připni krokosvorku a změř Z0.",
            "Najedź frezem nad miedź, przypnij krokodylek i zmierz Z0.", "Подведи фрезу к меди, прикрепи зажим и измерь Z0.",
            "Vidd a marót a réz fölé, csíptesd fel a csipeszt és mérd meg a Z0-t."),
    "t13": ("Šípkami (krok 0,1) nabehni hrotom PRESNE nad referenčnú dieru VPRAVO DOLE.\n\n"
            "Tip: zíď kúsok dolu, nech hrot vidíš tesne nad dierou.",
            "Use the arrows (step 0.1) to move the tip EXACTLY over the reference hole at the LOWER RIGHT.\n\n"
            "Tip: go down a bit so you see the tip just above the hole.",
            "Mit den Pfeilen (Schritt 0,1) die Spitze GENAU über das Referenzloch RECHTS UNTEN fahren.\n\n"
            "Tipp: etwas absenken, damit die Spitze knapp über dem Loch sichtbar ist.",
            "Šipkami (krok 0,1) najeď hrotem PŘESNĚ nad referenční díru VPRAVO DOLE.\n\n"
            "Tip: sjeď kousek dolů, ať hrot vidíš těsně nad dírou.",
            "Strzałkami (krok 0,1) najedź grotem DOKŁADNIE nad otwór referencyjny PRAWY DOLNY.\n\n"
            "Wskazówka: zjedź trochę w dół, by widzieć grot tuż nad otworem.",
            "Стрелками (шаг 0,1) подведи кончик ТОЧНО к реперному отверстию СПРАВА ВНИЗУ.\n\n"
            "Совет: опусти немного, чтобы видеть кончик прямо над отверстием.",
            "A nyilakkal (0,1 lépés) vidd a hegyet PONTOSAN a JOBB ALSÓ referenciafurat fölé.\n\n"
            "Tipp: menj kicsit lejjebb, hogy a hegyet közvetlenül a furat fölött lásd."),
    "t14": ("Nabehni hrotom PRESNE nad referenčnú dieru VĽAVO HORE.\n\n"
            "Po stlačení doplnok vypočíta natočenie a posun a v logu ukáže rozdiel vzdialenosti dier "
            "(do 0,1 mm je výborné).",
            "Move the tip EXACTLY over the reference hole at the UPPER LEFT.\n\n"
            "After pressing, the plugin calculates rotation and offset and logs the hole-distance difference "
            "(under 0.1 mm is excellent).",
            "Die Spitze GENAU über das Referenzloch LINKS OBEN fahren.\n\n"
            "Danach berechnet das Plugin Drehung und Versatz und zeigt im Log die Abweichung des Lochabstands "
            "(unter 0,1 mm ist ausgezeichnet).",
            "Najeď hrotem PŘESNĚ nad referenční díru VLEVO NAHOŘE.\n\n"
            "Po stisku doplněk spočítá natočení a posun a v logu ukáže rozdíl vzdálenosti děr "
            "(do 0,1 mm je výborné).",
            "Najedź grotem DOKŁADNIE nad otwór referencyjny LEWY GÓRNY.\n\n"
            "Po naciśnięciu wtyczka obliczy obrót i przesunięcie i pokaże w logu różnicę odległości otworów "
            "(do 0,1 mm jest świetnie).",
            "Подведи кончик ТОЧНО к реперному отверстию СЛЕВА ВВЕРХУ.\n\n"
            "После нажатия плагин вычислит поворот и смещение и покажет в логе разницу расстояния отверстий "
            "(до 0,1 мм – отлично).",
            "Vidd a hegyet PONTOSAN a BAL FELSŐ referenciafurat fölé.\n\n"
            "A gomb után a bővítmény kiszámolja az elforgatást és eltolást, és a naplóban mutatja a furattávolság eltérését "
            "(0,1 mm alatt kiváló)."),
    "t15": ("Strana B má iné výšky – zmeraj ich znova (krokosvorka na fréze).",
            "Side B has different heights – measure again (clip on the bit).",
            "Seite B hat andere Höhen – neu messen (Klemme am Fräser).",
            "Strana B má jiné výšky – změř je znovu (krokosvorka na fréze).",
            "Strona B ma inne wysokości – zmierz ponownie (krokodylek na frezie).",
            "У стороны B другие высоты – измерь заново (зажим на фрезе).",
            "A B oldal magassága más – mérd újra (csipesz a marón)."),
    "t16": ("ODOPNI krokosvorku. Fréza vyfrézuje stranu B natočenú podľa dier "
            "(a ak je zapnutý výrez, druhú polovicu obrysu – doska potom drží len za môstiky).",
            "UNCLIP the probe. The bit mills side B rotated to the holes "
            "(and, if the outline cut is on, the second half of the outline – the board then hangs only on the tabs).",
            "Klemme ABNEHMEN. Der Fräser fräst Seite B nach den Löchern ausgerichtet "
            "(bei aktivem Ausschnitt auch die zweite Konturhälfte – die Platine hängt dann nur an den Stegen).",
            "ODEPNI krokosvorku. Fréza vyfrézuje stranu B natočenou podle děr "
            "(a když je zapnutý výřez, druhou polovinu obrysu – deska pak drží jen za můstky).",
            "ODEPNIJ krokodylek. Frez wyfrezuje stronę B obróconą wg otworów "
            "(a przy włączonym wycięciu drugą połowę obrysu – płytka trzyma się wtedy tylko na mostkach).",
            "ОТКЛЮЧИ зажим. Фреза выфрезерует сторону B с поворотом по отверстиям "
            "(а при включённом вырезе – вторую половину контура, плата держится только на перемычках).",
            "VEDD LE a csipeszt. A maró kimarja a B oldalt a furatokhoz igazítva "
            "(bekapcsolt kivágásnál a körvonal másik felét is – a lap ezután csak a hidakon lóg)."),
    "t17": ("Doska je hotová. Diery pre súčiastky vyvŕtaj podľa dôlikov. Pri zapnutom výreze dosku vylom z môstikov "
            "a začisti, inak obrys vyrež.",
            "The board is done. Drill the component holes at the dimples. With the outline cut on, break the board out of the tabs "
            "and clean up; otherwise cut the outline.",
            "Die Platine ist fertig. Bauteillöcher an den Körnungen bohren. Mit Ausschnitt die Platine aus den Stegen brechen "
            "und entgraten, sonst die Kontur ausschneiden.",
            "Deska je hotová. Díry pro součástky vyvrtej podle důlků. Se zapnutým výřezem desku vylom z můstků "
            "a začisti, jinak obrys vyřízni.",
            "Płytka gotowa. Otwory pod elementy wywierć wg dołków. Przy włączonym wycięciu wyłam płytkę z mostków "
            "i oczyść, inaczej wytnij obrys.",
            "Плата готова. Отверстия под детали сверли по лункам. С вырезом выломай плату из перемычек "
            "и зачисти, иначе вырежи контур.",
            "A lap kész. Az alkatrészfuratokat a pontoknál fúrd ki. Bekapcsolt kivágásnál törd ki a lapot a hidakból "
            "és sorjázd, különben vágd ki a körvonalat."),
    # --- sprievodca: tlačidlá a ostatné ---
    "b_set": ("Nastaviť", "Set up", "Einstellen", "Nastavit", "Ustaw", "Настроить", "Beállítás"),
    "b_home": ("Pripojiť + Home", "Connect + Home", "Verbinden + Home", "Připojit + Home", "Połącz + Home", "Подключить + Home", "Csatlakozás + Home"),
    "b_xy": ("X0 Y0 = tu", "X0 Y0 = here", "X0 Y0 = hier", "X0 Y0 = tady", "X0 Y0 = tutaj", "X0 Y0 = здесь", "X0 Y0 = itt"),
    "b_probe": ("Sonda Z", "Probe Z", "Sonde Z", "Sonda Z", "Sonda Z", "Щуп Z", "Z tapintás"),
    "b_al": ("Autolevel", "Autolevel", "Autolevel", "Autolevel", "Autolevel", "Автолевел", "Autolevel"),
    "b_start": ("▶ Štart", "▶ Start", "▶ Start", "▶ Start", "▶ Start", "▶ Старт", "▶ Start"),
    "b_up": ("Z hore", "Z up", "Z hoch", "Z nahoru", "Z w górę", "Z вверх", "Z fel"),
    "b_reg": ("Vŕtať ref. diery", "Drill ref. holes", "Ref.-Löcher bohren", "Vrtat ref. díry", "Wierć otw. ref.", "Сверлить реперы", "Ref. furatok fúrása"),
    "b_b": ("Prepnúť na B.Cu", "Switch to B.Cu", "Auf B.Cu umschalten", "Přepnout na B.Cu", "Przełącz na B.Cu", "Переключить на B.Cu", "Váltás B.Cu-ra"),
    "b_p1": ("Bod 1 = tu", "Point 1 = here", "Punkt 1 = hier", "Bod 1 = tady", "Punkt 1 = tutaj", "Точка 1 = здесь", "1. pont = itt"),
    "b_p2": ("Bod 2 = tu", "Point 2 = here", "Punkt 2 = hier", "Bod 2 = tady", "Punkt 2 = tutaj", "Точка 2 = здесь", "2. pont = itt"),
    "w_title": ("Sprievodca – obojstranná DPS na CNC", "Wizard – double-sided PCB on CNC", "Assistent – doppelseitige Platine auf CNC",
                "Průvodce – oboustranná DPS na CNC", "Kreator – dwustronna PCB na CNC", "Мастер – двусторонняя плата на CNC",
                "Varázsló – kétoldalas NYÁK CNC-n"),
    "w_back": ("‹ Späť", "‹ Back", "‹ Zurück", "‹ Zpět", "‹ Wstecz", "‹ Назад", "‹ Vissza"),
    "w_next": ("Ďalší ›", "Next ›", "Weiter ›", "Další ›", "Dalej ›", "Далее ›", "Tovább ›"),
    "l_setup": ("Sprievodca: CNC, strana F.Cu, referenčné diery zapnuté.", "Wizard: CNC, side F.Cu, reference holes on.",
                "Assistent: CNC, Seite F.Cu, Referenzlöcher an.", "Průvodce: CNC, strana F.Cu, referenční díry zapnuté.",
                "Kreator: CNC, strona F.Cu, otwory referencyjne włączone.", "Мастер: CNC, сторона F.Cu, реперы включены.",
                "Varázsló: CNC, F.Cu oldal, referenciafuratok be."),
    "l_b": ("Sprievodca: strana B.Cu.", "Wizard: side B.Cu.", "Assistent: Seite B.Cu.", "Průvodce: strana B.Cu.",
            "Kreator: strona B.Cu.", "Мастер: сторона B.Cu.", "Varázsló: B.Cu oldal."),
    "l_up": ("Sprievodca: nástroj hore – vymeň ho.", "Wizard: tool up – change it.", "Assistent: Werkzeug oben – wechseln.",
             "Průvodce: nástroj nahoře – vyměň ho.", "Kreator: narzędzie w górze – wymień je.", "Мастер: инструмент вверху – замени его.",
             "Varázsló: szerszám fent – cseréld ki."),
    "l_step": ("Sprievodca: krok %d – %s", "Wizard: step %d – %s", "Assistent: Schritt %d – %s", "Průvodce: krok %d – %s",
               "Kreator: krok %d – %s", "Мастер: шаг %d – %s", "Varázsló: %d. lépés – %s"),
    "l_err": ("Sprievodca: chyba – %s", "Wizard: error – %s", "Assistent: Fehler – %s", "Průvodce: chyba – %s",
              "Kreator: błąd – %s", "Мастер: ошибка – %s", "Varázsló: hiba – %s"),
    # --- náhľad výsledku ---
    "r_title": ("Náhľad výsledku", "Result preview", "Ergebnisvorschau", "Náhled výsledku", "Podgląd wyniku", "Просмотр результата", "Eredmény előnézet"),
    "r_th": ("Odhad času: %d h %02d min %02d s", "Estimated time: %d h %02d min %02d s", "Geschätzte Zeit: %d h %02d min %02d s",
             "Odhad času: %d h %02d min %02d s", "Szacowany czas: %d h %02d min %02d s", "Оценка времени: %d ч %02d мин %02d с",
             "Becsült idő: %d ó %02d perc %02d mp"),
    "r_tm": ("Odhad času: %d min %02d s", "Estimated time: %d min %02d s", "Geschätzte Zeit: %d min %02d s",
             "Odhad času: %d min %02d s", "Szacowany czas: %d min %02d s", "Оценка времени: %d мин %02d с", "Becsült idő: %d perc %02d mp"),
    "r_len": ("   |   rez %.0f mm, presuny %.0f mm, %d riadkov G-kódu", "   |   cut %.0f mm, travel %.0f mm, %d G-code lines",
              "   |   Schnitt %.0f mm, Leerfahrt %.0f mm, %d G-Code-Zeilen", "   |   řez %.0f mm, přejezdy %.0f mm, %d řádků G-kódu",
              "   |   cięcie %.0f mm, przejazdy %.0f mm, %d linii G-kodu", "   |   рез %.0f мм, переезды %.0f мм, %d строк G-кода",
              "   |   vágás %.0f mm, üresjárat %.0f mm, %d G-kód sor"),
    "r_cnc": ("Meď = oranžová, vyfrézované / vypálené = podklad FR4. Koliesko = zoom, ťahanie = posun, dvojklik = celé.",
              "Copper = orange, milled / burned = FR4 base. Wheel = zoom, drag = pan, double-click = fit.",
              "Kupfer = orange, gefräst / gebrannt = FR4-Basis. Rad = Zoom, Ziehen = Verschieben, Doppelklick = alles.",
              "Měď = oranžová, vyfrézováno / vypáleno = podklad FR4. Kolečko = zoom, tažení = posun, dvojklik = celé.",
              "Miedź = pomarańczowa, frezowane / wypalone = podłoże FR4. Kółko = zoom, przeciąganie = przesuw, dwuklik = całość.",
              "Медь = оранжевая, выфрезеровано / выжжено = основа FR4. Колесо = зум, перетаскивание = сдвиг, двойной клик = всё.",
              "Réz = narancs, kimart / kiégetett = FR4 alap. Görgő = zoom, húzás = mozgatás, dupla katt = egész."),
    "r_las": ("Meď = oranžová, vypálené (po leptaní bez medi) = podklad FR4. Koliesko = zoom, ťahanie = posun, dvojklik = celé.",
              "Copper = orange, burned (no copper after etching) = FR4 base. Wheel = zoom, drag = pan, double-click = fit.",
              "Kupfer = orange, gebrannt (nach dem Ätzen ohne Kupfer) = FR4-Basis. Rad = Zoom, Ziehen = Verschieben, Doppelklick = alles.",
              "Měď = oranžová, vypáleno (po leptání bez mědi) = podklad FR4. Kolečko = zoom, tažení = posun, dvojklik = celé.",
              "Miedź = pomarańczowa, wypalone (po trawieniu bez miedzi) = podłoże FR4. Kółko = zoom, przeciąganie = przesuw, dwuklik = całość.",
              "Медь = оранжевая, выжжено (после травления без меди) = основа FR4. Колесо = зум, перетаскивание = сдвиг, двойной клик = всё.",
              "Réz = narancs, kiégetett (maratás után réz nélkül) = FR4 alap. Görgő = zoom, húzás = mozgatás, dupla katt = egész."),
    "r_cut": ("  Výrez obrysu: tmavá = do polovice hrúbky, hnedá = môstiky.", "  Outline cut: dark = half thickness, brown = tabs.",
              "  Konturausschnitt: dunkel = halbe Dicke, braun = Stege.", "  Výřez obrysu: tmavá = do poloviny tloušťky, hnědá = můstky.",
              "  Wycięcie obrysu: ciemne = połowa grubości, brązowe = mostki.", "  Вырез контура: тёмное = половина толщины, коричневое = перемычки.",
              "  Körvonal kivágás: sötét = fél vastagság, barna = hidak."),
    't1b': ('Upni polotovar (väčší než doska, aspoň o 4 mm na každej strane) na obetnú podložku – diery sa budú vŕtať skrz.\n\nTlačidlo prepne doplnok na CNC, stranu F.Cu a zapne referenčné diery.', 'Clamp the blank (larger than the board, at least 4 mm on each side) on a spoilboard – holes will be drilled through.\n\nThe button switches the plugin to CNC, side F.Cu and turns on reference holes.', 'Rohling (größer als die Platine, mind. 4 mm je Seite) auf eine Opferplatte spannen – die Löcher werden durchgebohrt.\n\nDie Taste schaltet das Plugin auf CNC, Seite F.Cu und Referenzlöcher ein.', 'Upni polotovar (větší než deska, aspoň o 4 mm na každé straně) na obětní podložku – díry se budou vrtat skrz.\n\nTlačítko přepne doplněk na CNC, stranu F.Cu a zapne referenční díry.', 'Zamocuj półfabrykat (większy niż płytka, min. 4 mm z każdej strony) na podkładzie – otwory będą wiercone na wylot.\n\nPrzycisk przełącza wtyczkę na CNC, stronę F.Cu i włącza otwory referencyjne.', 'Закрепи заготовку (больше платы, минимум на 4 мм с каждой стороны) на жертвенной подложке – отверстия сверлятся насквозь.\n\nКнопка переключит плагин на CNC, сторону F.Cu и включит реперные отверстия.', 'Fogd be a nyersdarabot (nagyobb, mint a lap, minden oldalon legalább 4 mm) egy áldozati alátétre – a furatok átmennek.\n\nA gomb CNC-re, F.Cu oldalra kapcsol és bekapcsolja a referenciafuratokat.'),
    't3b': ('Šípkami najeď hrotom nástroja nad miesto, kde bude ĽAVÁ DOLNÁ referenčná diera. Doska bude od nej o odstup vpravo hore – celá aj s druhou dierou musí byť na kuse.\n\nPotom stlač tlačidlo.', 'Jog the tool tip over the spot for the LOWER LEFT reference hole. The board will be up-right of it by the gap – all of it including the second hole must be on the blank.\n\nThen press the button.', 'Mit den Pfeilen die Werkzeugspitze über die Stelle des LINKEN UNTEREN Referenzlochs fahren. Die Platine liegt um den Abstand rechts oberhalb – alles samt zweitem Loch muss auf dem Rohling sein.\n\nDann die Taste drücken.', 'Šipkami najeď hrotem nástroje nad místo, kde bude LEVÁ DOLNÍ referenční díra. Deska bude od ní o odstup vpravo nahoře – celá i s druhou dírou musí být na kusu.\n\nPak stiskni tlačítko.', 'Strzałkami najedź końcówką narzędzia nad miejsce LEWEGO DOLNEGO otworu referencyjnego. Płytka będzie od niego o odstęp w prawo w górę – cała razem z drugim otworem musi być na półfabrykacie.\n\nPotem naciśnij przycisk.', 'Стрелками подведи кончик инструмента к месту ЛЕВОГО НИЖНЕГО реперного отверстия. Плата будет правее и выше на отступ – вся вместе со вторым отверстием должна быть на заготовке.\n\nЗатем нажми кнопку.', 'Nyilakkal vidd a szerszám hegyét a BAL ALSÓ referenciafurat helye fölé. A lap ettől a távolsággal jobbra fent lesz – a második furattal együtt teljesen a darabon kell lennie.\n\nAztán nyomd meg a gombot.'),
    's_tdr': ('Nasadiť vrták', 'Mount the drill', 'Bohrer einsetzen', 'Nasadit vrták', 'Załóż wiertło', 'Установить сверло', 'Fúró behelyezése'),
    't_tdr': ('Tlačidlo vyjde nástrojom hore. Upni do vretena vrták (napr. Ø1 mm) – najprv sa vŕtajú referenčné diery a potom diery pre súčiastky.', 'The button lifts the tool. Clamp a drill in the spindle (e.g. Ø1 mm) – the reference holes are drilled first, then the component holes.', 'Die Taste fährt das Werkzeug hoch. Einen Bohrer einspannen (z. B. Ø1 mm) – zuerst werden die Referenzlöcher gebohrt, dann die Bauteillöcher.', 'Tlačítko vyjede nástrojem nahoru. Upni do vřetena vrták (např. Ø1 mm) – nejdřív se vrtají referenční díry a pak díry pro součástky.', 'Przycisk podnosi narzędzie. Zamocuj wiertło (np. Ø1 mm) – najpierw wiercone są otwory referencyjne, potem otwory pod elementy.', 'Кнопка поднимет инструмент. Зажми в шпинделе сверло (напр. Ø1 мм) – сначала сверлятся реперные отверстия, затем отверстия под детали.', 'A gomb felemeli a szerszámot. Fogj be egy fúrót (pl. Ø1 mm) – előbb a referenciafuratok, aztán az alkatrészfuratok készülnek.'),
    't_tdr_g': ('Vŕtanie po priemeroch: prvý vrták Ø %.1f mm (ním sa vŕtajú aj referenčné diery).', 'Drilling by diameter: first drill Ø %.1f mm (it also drills the reference holes).', 'Bohren nach Durchmesser: erster Bohrer Ø %.1f mm (damit werden auch die Referenzlöcher gebohrt).', 'Vrtání po průměrech: první vrták Ø %.1f mm (jím se vrtají i referenční díry).', 'Wiercenie wg średnic: pierwsze wiertło Ø %.1f mm (nim wierci się też otwory referencyjne).', 'Сверление по диаметрам: первое сверло Ø %.1f мм (им же сверлятся реперные отверстия).', 'Fúrás átmérő szerint: első fúró Ø %.1f mm (ezzel készülnek a referenciafuratok is).'),
    't4b': ('Pripni krokosvorku na nástroj, druhý vodič na meď. Nástroj musí byť nad meďou (max ~10 mm), nie nad dierou.\n\nSonda zíde dole, zmeria dvakrát a vyjde 5 mm hore.', 'Attach the clip to the tool, the second wire to the copper. The tool must be above copper (max ~10 mm), not above a hole.\n\nThe probe moves down, measures twice and lifts 5 mm.', 'Klemme an das Werkzeug, zweiter Draht an das Kupfer. Das Werkzeug muss über Kupfer sein (max. ~10 mm), nicht über einem Loch.\n\nDie Sonde fährt runter, misst zweimal und hebt 5 mm an.', 'Připni krokosvorku na nástroj, druhý vodič na měď. Nástroj musí být nad mědí (max ~10 mm), ne nad dírou.\n\nSonda sjede dolů, změří dvakrát a vyjede 5 mm nahoru.', 'Przypnij krokodylek do narzędzia, drugi przewód do miedzi. Narzędzie nad miedzią (maks. ~10 mm), nie nad otworem.\n\nSonda zjedzie w dół, zmierzy dwa razy i podniesie się o 5 mm.', 'Прикрепи зажим к инструменту, второй провод к меди. Инструмент над медью (макс. ~10 мм), не над отверстием.\n\nЩуп опустится, измерит дважды и поднимется на 5 мм.', 'Csipeszt a szerszámra, a másik vezetéket a rézre. A szerszám réz felett legyen (max. ~10 mm), ne furat felett.\n\nA szonda lemegy, kétszer mér és 5 mm-t emelkedik.'),
    's_hol': ('Vŕtať diery', 'Drill holes', 'Löcher bohren', 'Vrtat díry', 'Wierć otwory', 'Сверлить отверстия', 'Furatok fúrása'),
    'b_hol': ('Vŕtať diery', 'Drill holes', 'Löcher bohren', 'Vrtat díry', 'Wierć otwory', 'Сверлить', 'Fúrás'),
    't_hol': ('ODPOJ krokosvorku. Vrták prevŕta diery pre súčiastky skrz dosku (hĺbka „Vŕtanie dier – hĺbka“).', 'REMOVE the clip. The drill drills the component holes through the board (depth "Hole drilling – depth").', 'Klemme ENTFERNEN. Der Bohrer bohrt die Bauteillöcher durch die Platine (Tiefe „Bohren – Tiefe“).', 'ODEPNI krokosvorku. Vrták provrtá díry pro součástky skrz desku (hloubka „Vrtání děr – hloubka“).', 'ODEPNIJ krokodylek. Wiertło przewierci otwory pod elementy na wylot (głębokość „Wiercenie – głębokość”).', 'СНИМИ зажим. Сверло просверлит отверстия под детали насквозь (глубина «Сверление – глубина»).', 'VEDD LE a csipeszt. A fúró átfúrja az alkatrészfuratokat (mélység: „Fúrás – mélység”).'),
    's_hdia': ('Vŕtať diery Ø %.1f', 'Drill holes Ø %.1f', 'Löcher Ø %.1f bohren', 'Vrtat díry Ø %.1f', 'Wierć otwory Ø %.1f', 'Сверлить Ø %.1f', 'Furatok Ø %.1f'),
    's_dch': ('Výmena vrtáka Ø %.1f', 'Drill change Ø %.1f', 'Bohrerwechsel Ø %.1f', 'Výměna vrtáku Ø %.1f', 'Wymiana wiertła Ø %.1f', 'Смена сверла Ø %.1f', 'Fúrócsere Ø %.1f'),
    't_dch': ('Tlačidlo vyjde nahor. Vymeň vrták za Ø %.1f mm. Kusom NEHÝB.', 'The button lifts the tool. Change the drill to Ø %.1f mm. Do NOT move the blank.', 'Die Taste fährt hoch. Bohrer gegen Ø %.1f mm tauschen. Rohling NICHT bewegen.', 'Tlačítko vyjede nahoru. Vyměň vrták za Ø %.1f mm. Kusem NEHÝBEJ.', 'Przycisk podnosi narzędzie. Wymień wiertło na Ø %.1f mm. NIE ruszaj półfabrykatu.', 'Кнопка поднимет инструмент. Смени сверло на Ø %.1f мм. Заготовку НЕ двигай.', 'A gomb felemel. Cseréld a fúrót Ø %.1f mm-esre. A darabot NE mozdítsd.'),
    's_pdr': ('Sonda Z – vrták Ø %.1f', 'Probe Z – drill Ø %.1f', 'Sonde Z – Bohrer Ø %.1f', 'Sonda Z – vrták Ø %.1f', 'Sonda Z – wiertło Ø %.1f', 'Щуп Z – сверло Ø %.1f', 'Z tapintás – fúró Ø %.1f'),
    't_pdr': ('Nový vrták má inú dĺžku – zmeraj Z0 (krokosvorka na vrták, nad meďou, nie nad dierou).', 'The new drill has a different length – measure Z0 (clip on the drill, above copper, not above a hole).', 'Der neue Bohrer ist anders lang – Z0 messen (Klemme am Bohrer, über Kupfer, nicht über einem Loch).', 'Nový vrták má jinou délku – změř Z0 (krokosvorka na vrták, nad mědí, ne nad dírou).', 'Nowe wiertło ma inną długość – zmierz Z0 (krokodylek na wiertło, nad miedzią, nie nad otworem).', 'У нового сверла другая длина – измерь Z0 (зажим на сверло, над медью, не над отверстием).', 'Az új fúró más hosszú – mérd meg a Z0-t (csipesz a fúrón, réz felett, ne furat felett).'),
    's_tml': ('Výmena za frézu', 'Change to the cutter', 'Wechsel zum Fräser', 'Výměna za frézu', 'Wymiana na frez', 'Замена на фрезу', 'Csere marófejre'),
    't_tml': ('Tlačidlo vyjde nástrojom hore. Vymeň vrták za V-frézu.\n\nKusom NEHÝB a nestláčaj X0/Y0 – nula X/Y ostáva.', 'The button lifts the tool. Change the drill to the V-cutter.\n\nDo NOT move the blank and do not press X0/Y0 – the X/Y zero stays.', 'Die Taste fährt das Werkzeug hoch. Bohrer gegen V-Fräser tauschen.\n\nRohling NICHT bewegen und X0/Y0 nicht drücken – Nullpunkt X/Y bleibt.', 'Tlačítko vyjede nástrojem nahoru. Vyměň vrták za V-frézu.\n\nKusem NEHÝBEJ a nemačkej X0/Y0 – nula X/Y zůstává.', 'Przycisk podnosi narzędzie. Wymień wiertło na frez V.\n\nNIE ruszaj półfabrykatu i nie naciskaj X0/Y0 – zero X/Y zostaje.', 'Кнопка поднимет инструмент. Смени сверло на V-фрезу.\n\nЗаготовку НЕ двигай и не нажимай X0/Y0 – ноль X/Y остаётся.', 'A gomb felemeli a szerszámot. Cseréld a fúrót V-marófejre.\n\nA darabot NE mozdítsd és ne nyomd az X0/Y0-t – az X/Y nulla marad.'),
    's_pml': ('Sonda Z – fréza', 'Probe Z – cutter', 'Sonde Z – Fräser', 'Sonda Z – fréza', 'Sonda Z – frez', 'Щуп Z – фреза', 'Z tapintás – marófej'),
    't_pml': ('Fréza má inú dĺžku – zmeraj Z0 (krokosvorka na frézu, nad meďou, nie nad dierou).\n\nAutolevel sa NEopakuje: mapa výšok ostáva a prepočíta sa podľa tohto merania.', 'The cutter has a different length – measure Z0 (clip on the cutter, above copper, not above a hole).\n\nAutolevel is NOT repeated: the height map stays and is recalculated from this measurement.', 'Der Fräser ist anders lang – Z0 messen (Klemme am Fräser, über Kupfer, nicht über einem Loch).\n\nAutolevel wird NICHT wiederholt: die Höhenkarte bleibt und wird nach dieser Messung umgerechnet.', 'Fréza má jinou délku – změř Z0 (krokosvorka na frézu, nad mědí, ne nad dírou).\n\nAutolevel se NEopakuje: mapa výšek zůstává a přepočítá se podle tohoto měření.', 'Frez ma inną długość – zmierz Z0 (krokodylek na frez, nad miedzią, nie nad otworem).\n\nAutolevel NIE jest powtarzany: mapa wysokości zostaje i jest przeliczana wg tego pomiaru.', 'У фрезы другая длина – измерь Z0 (зажим на фрезу, над медью, не над отверстием).\n\nАвтолевел НЕ повторяется: карта высот остаётся и пересчитывается по этому измерению.', 'A marófej más hosszú – mérd meg a Z0-t (csipesz a marófejen, réz felett, ne furat felett).\n\nAz autolevel NEM ismétlődik: a magassági térkép marad, és e mérés szerint újraszámolódik.'),
    't6b': ('ODPOJ krokosvorku. Fréza vyfrézuje izoláciu strany F (a keď je zapnutý výrez, obrys do polovice hrúbky).\n\nPriebeh uvidíš v náhľade žltozeleno. Počkaj, kým bude hotovo.', 'REMOVE the clip. The cutter mills the isolation of side F (and with the cut-out on, the outline to half the thickness).\n\nProgress is shown yellow-green in the preview. Wait until it is done.', 'Klemme ENTFERNEN. Der Fräser fräst die Isolation der Seite F (und mit Ausschnitt die Kontur bis zur halben Dicke).\n\nFortschritt gelbgrün in der Vorschau. Warten bis fertig.', 'ODEPNI krokosvorku. Fréza vyfrézuje izolaci strany F (a když je zapnutý výřez, obrys do poloviny tloušťky).\n\nPrůběh uvidíš v náhledu žlutozeleně. Počkej, až bude hotovo.', 'ODEPNIJ krokodylek. Frez wyfrezuje izolację strony F (a przy włączonym wycięciu obrys do połowy grubości).\n\nPostęp widać w podglądzie na żółto-zielono. Poczekaj do końca.', 'СНИМИ зажим. Фреза выфрезерует изоляцию стороны F (а при включённом вырезе – контур до половины толщины).\n\nПрогресс виден в предпросмотре жёлто-зелёным. Дождись окончания.', 'VEDD LE a csipeszt. A marófej kimarja az F oldal szigetelését (kivágással a körvonalat fél vastagságig).\n\nA haladás sárgászölden látszik. Várd meg a végét.'),
    's_flp': ('Otočiť na B.Cu', 'Flip to B.Cu', 'Auf B.Cu wenden', 'Otočit na B.Cu', 'Obróć na B.Cu', 'Перевернуть на B.Cu', 'Fordítás B.Cu-ra'),
    'b_flp': ('Z hore + B.Cu', 'Z up + B.Cu', 'Z hoch + B.Cu', 'Z nahoru + B.Cu', 'Z w górę + B.Cu', 'Z вверх + B.Cu', 'Z fel + B.Cu'),
    't_flp': ('Tlačidlo vyjde nahor a prepne doplnok na spodnú stranu (zrkadlí ju).\n\nPotom kus OTOČ ZĽAVA DOPRAVA (okolo zvislej osi) a upni ho – stačí približne na rovnaké miesto.', 'The button lifts the tool and switches the plugin to the bottom side (mirrored).\n\nThen FLIP the blank LEFT TO RIGHT (around the vertical axis) and clamp it – roughly the same place is enough.', 'Die Taste fährt hoch und schaltet auf die Unterseite (gespiegelt).\n\nDann den Rohling VON LINKS NACH RECHTS WENDEN (um die senkrechte Achse) und spannen – ungefähr an dieselbe Stelle.', 'Tlačítko vyjede nahoru a přepne doplněk na spodní stranu (zrcadlí ji).\n\nPak kus OTOČ ZLEVA DOPRAVA (kolem svislé osy) a upni ho – stačí přibližně na stejné místo.', 'Przycisk podnosi narzędzie i przełącza na stronę dolną (lustrzaną).\n\nPotem OBRÓĆ półfabrykat Z LEWEJ NA PRAWĄ (wokół osi pionowej) i zamocuj – w przybliżeniu w tym samym miejscu.', 'Кнопка поднимет инструмент и переключит на нижнюю сторону (зеркально).\n\nЗатем ПЕРЕВЕРНИ заготовку СЛЕВА НАПРАВО (вокруг вертикальной оси) и закрепи – примерно на то же место.', 'A gomb felemel és az alsó oldalra kapcsol (tükrözve).\n\nAztán FORDÍTSD a darabot BALRÓL JOBBRA (függőleges tengely körül) és fogd be – nagyjából ugyanoda.'),
    't12b': ('Najeď frézou nad meď (nie nad dieru), pripni krokosvorku a zmeraj Z0.', 'Move the cutter above copper (not above a hole), attach the clip and measure Z0.', 'Fräser über Kupfer fahren (nicht über ein Loch), Klemme anbringen und Z0 messen.', 'Najeď frézou nad měď (ne nad díru), připni krokosvorku a změř Z0.', 'Najedź frezem nad miedź (nie nad otwór), przypnij krokodylek i zmierz Z0.', 'Подведи фрезу к меди (не над отверстием), прикрепи зажим и измерь Z0.', 'Vidd a marófejet réz fölé (ne furat fölé), csatold a csipeszt és mérd meg a Z0-t.'),
    't15b': ('Strana B má iné výšky – zmeraj ich znova (krokosvorka na fréze). Body, ktoré by padli do vyvŕtaných dier, sa posunú vedľa.', 'Side B has different heights – measure them again (clip on the cutter). Points that would fall into drilled holes are moved aside.', 'Seite B hat andere Höhen – neu messen (Klemme am Fräser). Punkte, die in gebohrte Löcher fallen würden, werden daneben verschoben.', 'Strana B má jiné výšky – změř je znovu (krokosvorka na fréze). Body, které by padly do vyvrtaných děr, se posunou vedle.', 'Strona B ma inne wysokości – zmierz je ponownie (krokodylek na frezie). Punkty trafiające w wywiercone otwory zostaną przesunięte obok.', 'У стороны B другие высоты – измерь заново (зажим на фрезе). Точки, попадающие в просверленные отверстия, сдвигаются в сторону.', 'A B oldal magasságai mások – mérd újra (csipesz a marófejen). A fúrt furatokba eső pontok mellé tolódnak.'),
    't17b': ('Doska je hotová. So zapnutým výrezom ju vylom z môstikov a začisti, inak obrys vyrež.', 'The board is done. With the cut-out on, break it out of the tabs and clean up, otherwise cut the outline.', 'Die Platine ist fertig. Mit Ausschnitt aus den Stegen brechen und entgraten, sonst die Kontur ausschneiden.', 'Deska je hotová. Se zapnutým výřezem ji vylom z můstků a začisti, jinak obrys vyřízni.', 'Płytka gotowa. Przy włączonym wycięciu wyłam ją z mostków i oczyść, w przeciwnym razie wytnij obrys.', 'Плата готова. При включённом вырезе выломай её из перемычек и зачисти, иначе вырежи контур.', 'A lap kész. Kivágással törd ki a hidakból és sorjázd, különben vágd ki a körvonalat.'),
    'pl_title': ('Plán operácií – obojstranná DPS', 'Operation plan – double-sided PCB', 'Arbeitsplan – doppelseitige Platine', 'Plán operací – oboustranná DPS', 'Plan operacji – płytka dwustronna', 'План операций – двусторонняя плата', 'Műveleti terv – kétoldalas NYÁK'),
    'pl_help': ('Zaškrtnuté kroky sprievodca ukáže v tomto poradí.\nPoradie meníš šípkami vpravo.', 'The wizard shows the checked steps in this order.\nChange the order with the arrows on the right.', 'Der Assistent zeigt die angehakten Schritte in dieser Reihenfolge.\nReihenfolge mit den Pfeilen rechts ändern.', 'Zaškrtnuté kroky průvodce ukáže v tomto pořadí.\nPořadí měníš šipkami vpravo.', 'Kreator pokaże zaznaczone kroki w tej kolejności.\nKolejność zmieniasz strzałkami po prawej.', 'Мастер покажет отмеченные шаги в этом порядке.\nПорядок меняется стрелками справа.', 'A varázsló a bejelölt lépéseket ebben a sorrendben mutatja.\nA sorrendet a jobb oldali nyilakkal változtatod.'),
    'pl_default': ('Východzí plán', 'Default plan', 'Standardplan', 'Výchozí plán', 'Plan domyślny', 'План по умолчанию', 'Alapterv'),
    'pl_reset': ('Plán operácií: východzí.', 'Operation plan: default.', 'Arbeitsplan: Standard.', 'Plán operací: výchozí.', 'Plan operacji: domyślny.', 'План операций: по умолчанию.', 'Műveleti terv: alap.'),
    'pl_saved': ('Plán operácií uložený.', 'Operation plan saved.', 'Arbeitsplan gespeichert.', 'Plán operací uložen.', 'Plan operacji zapisany.', 'План операций сохранён.', 'Műveleti terv mentve.'),
    "b_sim": ("3D kontrola", "3D check", "3D-Prüfung", "3D kontrola", "Kontrola 3D", "3D-проверка", "3D ellenőrzés"),
    "r_close": ("Zavrieť", "Close", "Schließen", "Zavřít", "Zamknij", "Закрыть", "Bezárás"),
}

ORDER = ("sk", "en", "de", "cs", "pl", "ru", "hu")


def L(key):
    """Text podľa id v aktuálnom jazyku doplnku."""
    from . import i18n
    t = W.get(key)
    if not t:
        return key
    lang = i18n.LANG if i18n.LANG in ORDER else "sk"
    return t[ORDER.index(lang)]
