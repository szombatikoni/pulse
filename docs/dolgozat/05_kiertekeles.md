# Kiértékelés mesterséges adatokon és kipróbálás

Ez a fejezet azt írja le, hogyan vizsgáltam a kész rendszert. Hat mesterséges
forgatókönyvön vetettem össze az egyszerű küszöbfigyeléssel, megmértem a
futásidőt növekvő adatmennyiségnél, és öt fővel kipróbáltattam a felületet. A
teljes eredmények, az összes ábra és az újrafuttatás lépései a repóban
találhatók (`docs/kiertekeles`).

## Mit és miért vizsgálok

A 4.4. alfejezet tesztjei azt igazolják, hogy egy-egy szabály a leírt módon
működik. Azt viszont nem mutatják meg, hogy a szabályok együtt, egy beteg
hetekig tartó adatain milyen jelzéseket adnak az orvosnak, és ez miben más,
mint amit a legegyszerűbb megoldás adna. A kiértékelés ezért két kérdésre
keres választ. Az egyik, hogy miben tér el a szabálykiértékelés az egyszerű
küszöbfigyeléstől ugyanazokon az adatokon. A másik, hogy hogyan viselkedik a
rendszer futásideje, ha nő az adatmennyiség.

### Mesterséges beteg-forgatókönyvek

Egy forgatókönyv egy mesterséges beteg 30 napja, napi reggeli
vérnyomásméréssel, heti közérzet-kérdőívvel és a követési terv szerinti
határidőkkel. A háttér minden
forgatókönyvben ugyanaz (rögzített véletlenmaggal előállított, rendben lévő
értékek), és mindegyik egyetlen dologban tér el tőle.

| # | Forgatókönyv | Mi tér el a háttértől |
|---|------------------------|------------------------------------------------|
| 1 | stabil beteg | semmi |
| 2 | egyszeri kiugrás | a 10. napon egyetlen 152/94 Hgmm-es mérés |
| 3 | lassú romlás | a 12. naptól a szisztolés érték naponta kb. 2-vel nő, 180 alatt marad |
| 4 | adathiányos időszak | a 13. és a 19. nap között nincs mérés, egy kitöltés elmarad |
| 5 | romló kérdőív | a pontszám 2, 3, 4, 5, mind a rendben sávban, a mérések stabilak |
| 6 | utólag javított mérés | a 12. napon elírás (186/88), amelyet a beteg másnap javít |

A forgatókönyvek megszerkesztett bemutató esetek, nem statisztikai minta. Az
értékeket a szabályok paramétereihez igazítottam, ezért az eredmény a
paraméterekből következik. A kiértékelés tehát azt mutatja meg, hogy a
rendszer a tervezett módon viselkedik-e.

### Az összevetés módja

Az egyszerű küszöbfigyelés (alapvonal) minden mérésre külön jelzést ad,
amelynek szisztolés értéke 140, vagy diasztolés értéke 90 Hgmm felett van, és
minden kitöltésre, amelynek pontszáma eléri a figyelmeztető sáv alsó határát
(6 pont). Elmaradt adatra nem jelez, mert nincs mihez határt kötnie, és a
jelzéseket nem vonja össze.

A szabálykiértékelés oldalán a valódi alkalmazáskód fut szimulált idővel
(rögzítés, kitöltés, javítás, óránkénti háttérfolyamat, státuszszámítás), a
demóadatok hat szabályával. Ezek a súlyos küszöb (180 Hgmm szisztolés
felett), az időablak (legalább három 140/90 feletti mérés hét napon belül),
két kérdőívsáv-szabály, a romló kérdőívtrend három kitöltésen át, és a két
egymást követő elmulasztott vérnyomásmérés. Orvosi beavatkozás a forgatókönyvekben nincs, a
riasztások a 30. napig nyitva maradnak.

Forgatókönyvenként a jelzések számát, az első jelzés idejét és a napi
státuszt hasonlítom össze.

## Az összevetés eredményei

| # | Forgatókönyv | Jelzés (alapvonal) | Riasztás és ismételt aktiválódás (szabálykiértékelés) | Első jelzés (alapvonal) | Első riasztás (szabálykiértékelés) |
|---|--------------------|:-----:|:---------:|:----------:|:----------:|
| 1 | stabil beteg | 0 | 0 | nincs | nincs |
| 2 | egyszeri kiugrás | 1 | 0 | 10. nap | nincs |
| 3 | lassú romlás | 15 | 1 (+12) | 16. nap | 18. nap |
| 4 | adathiányos időszak | 0 | 1 (+3) | nincs | 17. nap |
| 5 | romló kérdőív | 0 | 1 (+1) | nincs | 21. nap |
| 6 | utólag javított mérés | 1 | 1 | 12. nap | 12. nap |

![A napi státusz a hat forgatókönyvben, szabálykiértékeléssel (Motor) és egyszerű küszöbfigyeléssel (Alapvonal)](docs/kiertekeles/abrak/statusz_osszes.png){#abra:statusz_osszes width=75%}

Az eltérések oka forgatókönyvenként a következő.

- **Egyszeri kiugrás.** Az alapvonal jelez. A szabálykiértékelés nem, mert a
  hétnapos ablakban egyetlen határsértő mérés van (három kellene), és az érték
  nem haladja meg a 180-at.
- **Lassú romlás.** Az alapvonal a 16. naptól mind a 15 határsértő mérésre
  külön jelzést ad. A szabálykiértékelés a harmadik határsértő mérésnél, a 18.
  napon nyit egy riasztást, 48 órával később, mint az alapvonal első jelzése.
  A további 12 mérés ebbe a riasztásba kerül ismételt aktiválódásként, új
  értesítés nélkül.
- **Adathiányos időszak.** Az alapvonal semmit nem jelez. A szabálykiértékelés
  státusza már a 13. nap végén Adathiány, a riasztás pedig a 17. napon nyílik,
  86 órával az első elmaradt mérés határideje után. A késés a beállításból
  adódik, mert az alkalom a 48 órás pótlási idő végén zárul elmulasztottra, és
  a szabály két egymást követő elmulasztást kér.
- **Romló kérdőív.** A pontszámok a határ alatt maradnak, ezért az alapvonal
  nem jelez. A szabálykiértékelés a harmadik, egymás után romló kitöltésnél, a
  21. napon riaszt.
- **Utólag javított mérés.** Mindkét módszer azonnal jelez az elírásra. A
  javítás után a riasztás története rögzíti, hogy a kiváltó adat módosult, és
  a riasztás felülvizsgálandó jelölést kap, de nyitva marad, amíg az orvos le
  nem zárja.

Minden riasztás és minden ismételt aktiválódás tárolja a szabály verzióját és
a kiváltó adatokat. A lassú romlás riasztásánál például ez a 2. szabály első
verziója és a 16., 17. és 18. napi mérés (141, 141 és 143 Hgmm szisztolés).

### Mit mutatnak a számok

- A szabálykiértékelés két forgatókönyvben ad kevesebb riasztást, mint az
  alapvonal (2., 3.), kettőben ugyanannyit (1., 6.), kettőben többet (4., 5.).
  Az utóbbi kettőben olyan helyzetet ismer fel, amelyre az alapvonal a
  meghatározása szerint nem tud jelezni. A különbség lényege tehát nem a
  kevesebb jelzés, hanem az, hogy egy tartós eltérés egy riasztásban,
  magyarázattal együtt jut az orvos elé, és az adathiány is láthatóvá válik.
- Ennek ára a késés. Az ismétlődő eltérésre a szabálykiértékelés két nappal
  később jelez. Ez egyetlen forgatókönyvön látszik (3.), és a szabály
  paramétereiből adódik.
- Kedvezőtlen eredmény, hogy orvosi lezárás nélkül a státusz beragad. A 4.
  forgatókönyvben a mérések a 20. naptól újra érkeznek, a státusz mégis
  Figyelem marad. A 6.-ban a javított elírás után is Súlyos a 30. napig. Ez a
  tervezett működés (a riasztást csak orvos zárhatja le), de azt jelenti, hogy
  a lista csak akkor marad használható, ha az orvos kezeli a jelzéseket.
- A két kérdőívsáv-szabály egyik forgatókönyvben sem jelzett, ezeket ez az
  összevetés nem vizsgálja.

## Teljesítménymérés

A második mérés azt vizsgálja, hogyan nő a futásidő az adatmennyiséggel. Az
adatot két irányban növeltem nagyságrendi lépcsőkben. Az egyik az egy
orvoshoz tartozó betegek száma (10, 100, 1000), a másik az egy beteghez
tartozó mérések száma (100 és 100 000 között).

A mérés egy gépen futott (Windows 11, 16 logikai magos processzor), az
adatbázis (PostgreSQL 17) ugyanazon a gépen, Docker-konténerben. A kérések
hálózat nélkül, folyamaton belül mentek, egyszerre egy. Minden értéket három
bemelegítő hívás után 30 ismétlésből számoltam. A számok a 2026. december 10-i kódállapotra és erre a gépre vonatkoznak. Más környezetben az abszolút
értékek mások, a növekedés jellege a lényeges.

**Betegek száma.** A táblázat a medián válaszidőt mutatja ezredmásodpercben
(zárójelben a 95. percentilist), olyan betegkörön, amelyben mind az öt
státusz előfordul.

| Végpont | 10 beteg | 100 beteg | 1000 beteg |
|----------------------|:----------:|:------------:|:-------------:|
| orvosi beteglista | 38,8 (41,2) | 98,3 (122,1) | 952,6 (995,3) |
| riasztáslista | 15,0 (15,4) | 23,7 (49,8) | 127,7 (145,1) |

A mérés első futása hibát tárt fel. A beteglista betegenként, a riasztáslista
riasztásonként külön lekérdezéseket indított. 1000 betegnél a beteglista
23 172 SQL-utasítást adott ki, és a válasz 18,4 másodpercig tartott. A
lekérdezések összevonása után ugyanez 238 utasítás és 1,0 másodperc. A
riasztáslistánál 1841 utasításból 14 lett, 1,6 másodpercből 0,12. A javított
kódnál az idő már nem az utasítások számával, hanem a betöltött sorok
számával nő.

A háttérfolyamat legrosszabb esete, amikor egy futásban 1000 betegnél 2000
alkalmat zár elmulasztottra és 1000 új riasztást nyit, 12,2 másodpercig tart.
Ez nem felhasználói kérés, és óránként egyszer fut.

**Mérések száma egy betegnél.** Egy mérés rögzítése és kiértékelése (24 és 41 ezredmásodperc között) gyakorlatilag nem függ attól, hány mérése van a
betegnek. Az adatlap fejléce 100 000 mérésnél lassul. A legutóbbi adat
időpontját kereső lekérdezés ilyenkor a beteg minden mérését beolvassa, mert a mérések
tábláján csak a beteg azonosítójára van index, a beteg és a mérési idő
együttesére nincs (26,4 helyett 54,6 ezredmásodperc). Óránkénti mérésnél
100 000 mérés több mint tíz évnyi adat, a demó nagyságrendjében ez nem érzékelhető. A részletes táblázat és a
válaszidők grafikonja az F. mellékletben található.

Összességében az egyenkénti kérések 1000 betegig nagyjából egy másodpercen
belül maradnak. Azt, hogy a szinkron adatbázis-hozzáférés (2.5.3. szakasz)
sok egyidejű felhasználónál is elegendő-e, ez a mérés nem dönti el, mert
párhuzamos terhelést nem vizsgáltam.

## Felhasználói kipróbálás

A 4.4. alfejezetben leírt tesztek fejlesztői tesztek. Azt igazolják, hogy a
rendszer a leírt szabályok szerint működik, azt nem, hogy egy orvos vagy egy beteg el tud-e
igazodni rajta. Ezért 2026. december 2-án öt fővel felhasználói kipróbálást
végeztem a nyilvános demórendszeren, kizárólag mesterséges adatokkal.

### Résztvevők és feladatok

A résztvevőket a környezetemből kértem fel, egyikük sem orvos. Mind az öten
a 18–30 éves korcsoportba tartoznak, és laptopon vagy asztali gépen
dolgoztak. Négyen sokat, egy fő átlagosan használ számítógépet. Mindenki
saját betegfiókot kapott, az orvosi nézethez pedig egy közös fiókot,
amelyet egyszerre csak egy résztvevő használt. A nevüket nem rögzítettem, a
dolgozatban résztvevőkód szerepel (R1–R5), és mindannyian hozzájárultak a
válaszaik névtelen felhasználásához.

A feladatokat és a visszajelző lapot a kipróbálás előtt rögzítettem. Három
feladat volt.

1. A mai teendő megtalálása belépés után (mi a dolga, és meddig).
2. Egy vérnyomásmérés rögzítése (152/94).
3. Orvosi nézetben a legsürgetőbb beteg kiválasztása, a jelzés okának
   megnevezése és a jelzés kezelése.

Csak akkor segítettem, ha a résztvevő elakadt. A feladatok után mindenki
hat állítást értékelt egytől ötig, és szövegesen leírta, mi volt nehéz, és
mit változtatna először.

### Eredmények

Mind az öt résztvevő mindhárom feladatot teljesítette. A tizenöt
feladatmegoldásból tizenkettő önállóan sikerült, három kis segítséggel.

| Feladat | Egyedül | Kis segítséggel | Nem sikerült |
|-----------------------------|:-------:|:---------------:|:------------:|
| 1. a mai teendő | 3 | 2 | 0 |
| 2. mérés rögzítése | 5 | 0 | 0 |
| 3. orvosi nézet | 4 | 1 | 0 |

A feladatok után értékelt hat állítás átlaga 3,8 és 4,8 között van (egytől
ötig terjedő skálán, a teljes táblázat az F. mellékletben van). Öt résztvevőnél
az átlag csak tájékoztató adat. Az viszont látszik, hogy a legjobb értékelést
a mérés rögzítése kapta (4,8), a leggyengébbet pedig éppen az, amire a
rendszer épül. Hárman csak közepesre értékelték, mennyire értették, miért
jelzett a rendszer (3,8). Ezt a szöveges válaszok is megerősítik.

### Észrevételek és javítások

A szöveges válaszokból és a saját megfigyeléseimből ezek a pontok rajzolódtak
ki.

- **A jelzés oka nem volt elég szembetűnő.** Egy résztvevő szerint nem
  látszott azonnal, mi a gond a betegnél, egy másik nem tudta megkülönböztetni
  az adatlapon látott információk súlyát, egy harmadik pedig nem értette a
  beteglistán a „+1” jelölést.
- **A szisztolés és a diasztolés szó nem mindenkinek érthető** (három
  résztvevő jelezte), és egy résztvevő a megszokott 152/94 alakban akarta
  beírni az értéket.
- **A kijelentkezést nehéz volt megtalálni.** A harmadik feladatnál emiatt
  kellett segítenem.
- **A mai teendő.** Ketten nem tudták rögtön, hova kell kattintani.
- **A sötét megjelenés.** Hárman világos változatot kértek, egy résztvevő a
  betűméretet is kicsinek találta.

A kipróbálás után ezeket javítottam.

- Az adatlap tetején, a státusz alatt megjelennek a jelzés okai, a
  beteglistán pedig a „+N” jelölésre mutatva felsorolás látszik az elmaradt
  teendőkről.
- A vérnyomás mezőinek felirata „Szisztolés (felső érték)” és „Diasztolés
  (alsó érték)”, és a 152/94 alakban beírt vagy beillesztett értéket az
  űrlap a két mezőre bontja.
- A kijelentkezés ikonnal és felirattal, jól láthatóan jelenik meg.
- A teendő teljes kártyája kattintható, és ha a napi teendők elkészültek,
  ezt külön üzenet jelzi.
- A CQL-motor neve mellett rövid magyarázat olvasható, és a grafikon
  egyetlen mérésnél is értelmezhető.
- A felület kapcsolóval világos megjelenésre váltható, az alapértelmezés a
  sötét maradt.

A javított változat a nyilvános demón fut. Azt, hogy a javítások valóban
segítenek-e, újabb kipróbálás mutatná meg, erre már nem került sor.

### A kipróbálás korlátai

Az öt résztvevő fiatal, gyakorlott számítógép-használó, és egyikük sem
krónikus beteg vagy orvos, vagyis nem a rendszer valódi célcsoportja.
Telefonon senki nem próbálta ki a felületet, idősebb résztvevő nem volt. Az
eredmény ezért arról szól, hogy egy gyakorlott felhasználó első használatra
elboldogul-e a felülettel, arról nem, hogy a betegek és az orvosok a
mindennapi munkában hogyan használnák.

## Korlátok

A PULSE demonstrációs rendszer, kizárólag mesterséges adatokkal működik, nem
orvostechnikai eszköz, és az orvosi döntést nem pótolja. A kiértékelés
ezért a szoftver viselkedéséről szól, arról, hogy a rendszer a tervezett
módon jelez-e. Arról, hogy a jelzések klinikailag hasznosak-e, nem mond
semmit, ehhez valódi betegadatokon végzett klinikai vizsgálat kellene. A
forgatókönyveket én írom, így azt is én döntöm el, mely helyzetek kerülnek
bele. A mérésekre vonatkozó szabályok a küszöb alatt maradó, lassú romlásra
nem jeleznek, és az összevetés eredménye a választott határoktól függ. A
teljesítménymérés az adatmennyiség hatását mutatja, valódi, sok egyidejű
felhasználós terhelést nem modellez.
