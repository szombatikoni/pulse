# A rendszer terve

## Szereplők és használati esetek

A rendszernek három emberi szereplője van, a beteg, az orvos és az admin,
valamint egy rendszerszereplő, az időzítő (@abra:usecase). Minden használati
eset bejelentkezést feltételez, ezért a bejelentkezés külön nem szerepel az
ábrán.

![A PULSE használati esetei](images/use_case.png){#abra:usecase}

**A beteg** méréseket rögzít (a vérnyomásnál a szisztolés és a diasztolés
érték egy mérés), és javíthatja a hibásan rögzített mérést. Látja a korábbi
méréseit és az esedékes teendőit (előírt mérések és kérdőívek,
határidővel), kitölti a neki kirendelt kérdőíveket, és értesítést kap a
teendőiről. **Az orvos** a hozzá rendelt betegeket priorizált listán látja,
minden beteg mellett egy státusszal és egy mondatos indoklással. A beteg
adatlapján a riasztásokat magyarázattal, a méréseket és a kitöltéseket
grafikonon is látja. Betegenként szabályokat állít be, kérdőíveket szerkeszt,
követési tervet állít össze, kezeli a riasztásokat (megtekintés, felelőshöz
rendelés, lezárás indoklással), és megjegyzést írhat a beteghez. **Az admin**
a felhasználókat, az orvos–beteg összerendeléseket és a
méréstípus-törzsadatokat kezeli. **Az időzítő** a háttérfolyamatot jelképezi.
Felhasználói kérés nélkül, rendszeres időközönként ellenőrzi a határidőket,
így az elmaradt adatot is felismeri.

A **szabálykiértékelés** önálló használati eset, amelyet több másik magában
foglal («include»), a mérés rögzítése és javítása, a kérdőív kitöltése és a
határidők ellenőrzése. Így minden új vagy megváltozott adatot ugyanaz a
szabálymotor értékel ki, ugyanazokkal a szabályokkal.

## A felület oldalai

A felület oldalait és a köztük lévő átmeneteket szerepkörönként a
@abra:pageflow mutatja.

![A felület oldalai és átmenetei szerepkörönként](images/dolgozat_pageflow.png){#abra:pageflow}

## Követelmények

A követelményeket a munka elején rögzítettem, és a témavezetői visszajelzés
alapján pontosítottam. A funkcionális követelmények F1–F20, a nem
funkcionálisak NF1–NF9 azonosítót kaptak, ezekre a tesztek és a
dokumentáció is hivatkozik. A 2026. december 10-i állapot szerint a 20
funkcionális követelményből 18 bemutatható (elejétől végéig működik, és teszt
ellenőrzi), 2 részben kész. A betegoldali grafikont (F5) teszt nem
ellenőrzi, és a betegnek szóló e-mail-értesítés (F8) nem készült el. A 9 nem
funkcionálisból 8 bemutatható. Részben kész a kétnyelvűség, mert a felületen
nincs nyelvváltó. A
követelmények teljes szövegét, állapotát és bizonyítékait az A. melléklet
tartalmazza.

## Ami nem része a vállalásnak

A rendszer a krónikus betegek otthoni adatainak követésére és az orvosi
figyelem irányítására összpontosít. Tudatosan kimaradt a gyógyszerelés
nyilvántartása, az időpontfoglalás, a kétirányú üzenetküldés orvos és beteg
között (csak egyirányú orvosi visszajelzés van a riasztás lezárásakor), a
mérőeszközök automatikus csatlakoztatása (a beteg kézzel rögzít), a
diagnózis felállítása (a rendszer a kezelés követését segíti), az éles
használat valódi betegadatokkal és a külön mobilalkalmazás (a felület webes).

## Felhasznált technológiák

A csomagok verzióit a `backend/uv.lock` és a `package-lock.json` fájlok
zárolják, a futtatókörnyezetek főverzióját a Dockerfile-ok és a
`docker-compose.yml` adják meg (pontos javítóverzióval csak a
CQL-szolgáltatás Node-ja rögzített). A zárolt verziókat a G. melléklet
sorolja fel.

### Felület

A React és a TypeScript már a feladatkiírásban szerepelt. Angularral és
Reacttel is dolgoztam korábban (Vue-val nem). Az Angular is alkalmas lett
volna, de a Reactet szabadabbnak éreztem, és sok kész könyvtár érhető el
hozzá. A TypeScript szigorú módban (`strict`) fut. A fordítást a Vite végzi.
A `build` parancs előbb típusellenőrzést futtat, ezért típushibás kód nem
fordul le, a CI-ban sem. A navigációt a React Router végzi.

A felület szövegei az i18next fordítási fájljaiban vannak, magyarul és
angolul. Az angol fordítás típusa a magyaréból származik, így ha egy kulcs az
egyikből hiányzik, a fordítás hibát jelez. Az alapnyelv a magyar, nyelvváltó
még nincs a felületen. A grafikonok nem külső könyvtárral, hanem saját
SVG-rajzzal készültek (lásd a 2.5.3. szakasz döntéstábláját), az ikonokat a Phosphor
csomag adja, a két betűtípust (Source Serif 4 és Instrument Sans) pedig
npm-csomagként telepítettem, így a böngésző nem külső betűszolgáltatásból
tölti le őket.

### Backend

A backend Python 3.12-ben készült. A Pythont azért választottam, mert könnyen
olvasható, folyamatosan fejlődő nyelv, sok könyvtár érhető el hozzá, és az
AI-asszisztált fejlesztés is jól támogatja. A bemenetet a Pydantic
ellenőrzi (a hibás kérés 422-es választ kap, mielőtt az üzleti logikához
érne), a beállításokat a pydantic-settings olvassa be környezeti
változókból.

Az adatbázist az SQLAlchemy 2 ORM-en keresztül, a psycopg 3 meghajtóval érem
el. A séma változásait Alembic-migrációk rögzítik. Az Alembic az SQLAlchemy
készítőitől származik, és a modellek
alapján migrációtervezetet tud generálni, amelyet átnézés után veszek fel a
repóba. A tokenek kezelésére a PyJWT, a jelszavak hashelésére a pwdlib
csomagot használom Argon2 algoritmussal (részletesen a 3.7.1. szakasz).

### Döntések és elvetett alternatívák

| Döntés | Elvetett alternatíva | Indoklás |
|--------------|---------------|-------------------------------|
| FastAPI | Django, Flask | Típusjelölésekből validál és OpenAPI-leírást készít. A Django sok olyat hoz, ami itt nem kell (sablonok, admin), a Flaskhoz sok kiegészítő kellene. |
| Szinkron SQLAlchemy | Aszinkron SQLAlchemy | A FastAPI a szinkron végpontokat szálkészletben futtatja, ami ekkora rendszerhez elég. A szinkron kód egyszerűbb és könnyebben tesztelhető. Ezt az 5.3. alfejezet teljesítménymérése vizsgálja. |
| PostgreSQL | Dokumentum-adatbázis | Az adatok erősen kapcsolódnak, és tranzakció kell. Részletesen lásd a 2.7.2. szakaszt. |
| JWT a kérés fejlécében | Szerveroldali munkamenet, sütiben | Szabványos és állapotmentes. A letiltás mégis azonnal hat, mert a felhasználót minden kérésnél az adatbázisból töltöm be (3.7.1. szakasz). |
| Statikus build nginx-szel | Fejlesztői szerver a konténerben | Éles környezetben is így futna. Egyetlen cím, nincs CORS. |
| Háttérfolyamat külön konténerben | Időzítő a webszerver folyamatában | Független a webszerver újraindításától és példányszámától. |
| uv | pip és `requirements.txt` | A lockfájl minden csomag pontos verzióját rögzíti, így a telepítés bárhol ugyanaz. |
| Mantine | MUI | A megjelenés (sarkok, színek, betűk) egy helyen állítható, a sötét és a világos téma beépített. A grafikonok végül saját SVG-rajzok lettek, a Mantine Recharts-alapú grafikonjai helyett. |

## Architektúra

A PULSE háromrétegű webalkalmazás. A böngészőben futó felület REST-interfészen
keresztül éri el a backendet, és az adatbázishoz kizárólag a backend fér hozzá.
Minden komponens külön Docker-konténerben fut, a teljes rendszert egyetlen
`docker compose up` parancs indítja el, vagyis a felületet, a backendet, az
adatbázist, a háttérfolyamatot, a külön konténerben futó CQL-szolgáltatást és
a fejlesztői levelezőt (Mailpit). Az architektúrát a @abra:architektura
mutatja. A nyilvános demókörnyezet ugyanezt a rendszert futtatja egy
HTTPS-előtét mögött.

![A PULSE architektúrája](images/dolgozat_architektura_m3.png){#abra:architektura}

### A komponensek

A @abra:komponens a konténereken belüli fő modulokat és a köztük lévő
függéseket mutatja, a kód importjai szerint.

![A PULSE komponensei](images/dolgozat_komponens.png){#abra:komponens}

**Felület.** A Vite által fordított React-alkalmazás egyoldalas (SPA), a
komponenseket a Mantine adja. A szerverről érkező adatokat a React Query
kezeli. Gyorsítótáraz, és kezeli a betöltési és a hibaállapotot, így ezt nem
kell oldalanként kézzel megírni. Telepített formában a felület statikus
fájlokból áll, ezeket egy nginx-webszerver szolgálja ki. Az nginx a `/api/`
kezdetű kéréseket továbbítja a backendnek, így a böngésző egyetlen címmel
beszél, és nincs szükség CORS-beállításra. Minden ismeretlen útvonalra az
`index.html`-t adja vissza, és az útvonalat a böngészőben a React Router oldja
fel. Fejlesztés közben ugyanezt a Vite fejlesztői szervere végzi.

**Backend.** A FastAPI-alkalmazás három rétegre tagolódik. A **végpontok**
(`app/api`) átveszik a kérést, Pydantic-sémákkal ellenőrzik a bemenetet, és
függőségként vizsgálják a bejelentkezést és a szerepkört. A
**szolgáltatásokban** (`app/services`) van az üzleti logika (mérésrögzítés,
kérdőívkitöltés, szabálykiértékelés, státuszszámítás,
hozzáférés-ellenőrzés). A **modellek** (`app/models`) az adatbázistáblák
SQLAlchemy 2-osztályai. A végpont nem ír közvetlenül az adatbázisba, hanem
szolgáltatást hív. Ugyanezt a szolgáltatást hívják a tesztek, a
demóadat-betöltő és a háttérfolyamat is, így a mesterséges demóadatok is a
valódi rögzítési és kiértékelési úton kerülnek be. A FastAPI a végpontokból
automatikusan OpenAPI-leírást és Swagger-felületet készít (`/api/docs`).

**Adatbázis.** PostgreSQL 17. A backend induláskor lefuttatja a hiányzó
migrációkat. A tesztek külön adatbázison (`pulse_test`), valódi
PostgreSQL-lel futnak, mert több védelem az adatbázisban van
(CHECK-megszorítások, triggerek, részleges egyedi index), és ezeket egy
memóriabeli helyettesítő nem ellenőrizné.

### A szabálykiértékelés helye

A szabálymotor nem külön szolgáltatás, hanem a backend elkülönített modulja.
Bemenete egy új mérés vagy kitöltés, egy javított adat vagy egy elmulasztott
alkalom, kimenete egy riasztás vagy egy riasztási esemény. A kiértékelés
ugyanabban a tranzakcióban fut, mint a rögzítés. A mérés és az általa
kiváltott riasztás együtt mentődik, vagy egyik sem. Külön szolgáltatásnál a
kettő közé üzenetküldés kerülne, és a konzisztenciát külön kellene
biztosítani, ami ekkora rendszernél csak bonyolítaná a működést.

### Háttérfolyamat és értesítés

Az elmaradt adatot a rendszernek akkor is fel kell ismernie, ha semmilyen
kérés nem érkezik. Ezt egy külön konténerben futó háttérfolyamat végzi,
ugyanazzal a backend-kóddal. Beállítható időközönként (alapértelmezés
szerint óránként) létrehozza a soron következő alkalmakat, és
elmulasztottnak jelöli a lejártakat. Az ellenőrzés egyetlen függvény, amely
ismételt futtatásra sem hoz létre dupla alkalmat vagy riasztást. Ugyanezt
hívják a tesztek szimulált idővel és a bemutatón egy kézi indítás. Az eredetileg tervezett 15 perces
ütem helyett azért lett óránkénti, mert a határidők napi léptékűek. A
helyességet nem az ütem adja, hanem az, hogy az ellenőrzés ismételhető, és
kézzel bármikor elindítható.

Új riasztásnál a beteghez rendelt orvosok e-mail-értesítést kapnak, a
riasztástól elválasztva. A riasztással egy tranzakcióban csak egy várakozó
kézbesítési sor jön létre (`NotificationDelivery`). A levelet a háttérfolyamat
küldi el, sikertelen küldésnél egy, majd öt perc múlva újra próbálkozik, a
harmadik sikertelen kísérlet után a sor sikertelenként marad meg. Ha a levél
nem megy ki, a riasztás attól még megvan. A levél betegadatot nem tartalmaz,
csak a súlyosságot, az időpontot és a Riasztások oldal címét. Ismételt
aktiválódás nem küld újabb levelet. A leveleket egy Mailpit-postafiók fogja
el, valódi címre semmi nem megy ki. A betegnek szóló e-mail nem készült el,
a beteg a teendői között kap értesítést.

### Időkezelés

Az adatbázis minden időpontot UTC-ben tárol. A „helyi nap", például hogy egy
kirendelés mettől érvényes, egy rendszerszintű időzóna (`Europe/Budapest`)
szerint számítódik, így az óraátállítás sem csúsztatja el a napokat. A
mérésenkénti időzóna erre ráépíthető, de egy magyar rendszernél nincs rá
szükség.

## Adatmodell

Az adatbázis 23 táblából áll. Az adatmodellt két ábra mutatja. A
@abra:adatmodell1 a felhasználókat, az összerendelést, a méréseket, a
szabályokat, a riasztásokat, az értesítéseket és a megjegyzéseket, a @abra:adatmodell2 a
kérdőíveket, a követési tervet, az alkalmakat és a kitöltéseket. A két részt
összekötő táblák mindkét ábrán szerepelnek.

![Az adatmodell első része (felhasználók, mérések, szabályok, riasztások)](images/dolgozat_adatmodell_1.png){#abra:adatmodell1}

### Felhasználók, profilok és összerendelés

Minden felhasználó egy `User` sor (e-mail-cím, jelszóhash, szerepkör), a
szerepkörhöz tartozó adatok külön profilban vannak (`PatientProfile`,
`DoctorProfile`), a letiltások időszakai külön táblában
(`UserDisabledPeriod`). Az orvos és a beteg kapcsolata (`DoctorPatient`)
időbeli érvényességgel rendelkezik, a hozzáférés ezen múlik (lásd a 3.7.3.
szakaszt). A betegprofil szándékosan szűk (név, születési dátum). Egy éles
rendszerben további adatok is kellenének (TAJ-szám, elérhetőség), de
mesterséges adatoknál ezek nem kellenek, és utólag egy-egy oszloppal
felvehetők.

### Többértékű mérés

A vérnyomás két értékből áll, ezért a méréstípus komponensekre bomlik
(`MeasurementComponent`), és egy mérés (`Measurement`) komponensenként egy
értéksort (`MeasurementValue`) kap. A pulzusnak egyetlen komponense van. A
komponens tárolja a mértékegységet (UCUM-kóddal) és a rögzíthető
tartományt, amely csak a nyilvánvaló elírást szűri ki (például 1400 Hgmm),
az orvosi határokat a szabályok adják. Az első tervben referenciatartománynak
hívtam, de az orvosi nyelvben ez az egészséges értékek sávja. A méréstípus és a
komponensek LOINC-kódot is kapnak, így a FHIR-kiadásban a mérés jelentése
egyértelmű.

A mérés két időpontot tárol, a mérés idejét (`measured_at`) és a rögzítését
(`recorded_at`). Mérést legfeljebb két napra visszamenőleg lehet
rögzíteni. A mérés ideje dönti el, melyik alkalomhoz tartozik, a rögzítésé
pedig azt, hogy időben vagy késve érkezett (lásd a 3.2. alfejezetet). A
javítás nem írja felül az eredeti mérést, az új mérés a `corrected_from`
mezővel hivatkozik rá. A kétnapos határ csak az új mérésre vonatkozik, a már
rögzített mérés értéke időkorlát nélkül javítható.

**Relációs tárolás vagy dokumentum-adatbázis.** A mérés értékei egyetlen
JSON-objektumban (`{"systolic": 152, "diastolic": 95}`) is elférnének, akár
dokumentum-adatbázisban, akár a PostgreSQL JSONB-oszlopában. A normalizált
táblát három okból választottam. A szabálykiértékelés komponensenként vizsgál
küszöböt, és ehhez a komponens külön sor, saját azonosítóval és egységgel.
Új többértékű méréstípus sémamódosítás nélkül, csak törzsadattal
felvehető. Az adatbázis maga ellenőrzi, hogy egy mérésben minden
komponens legfeljebb egyszer szerepeljen. Az adatok többi része is erősen
kapcsolódik (orvos, beteg, mérés, szabály, verzió, riasztás), és több helyen
tranzakció kell. Ahol viszont a szerkezet típusonként eltér, és a tartalom
egyben értelmes, JSONB-t használok. Ilyen a szabályverzió paraméterlistája, a
kérdőív kiértékelési sávjai és a válasz → pont tábla.

### Verziózott szabályok és kérdőívek

A szabály (`Rule`) és a kérdőívsablon (`QuestionnaireTemplate`) csak az
identitást hordozza (melyik betegre vonatkozik, ki hozta létre). A tartalom
verziókban él (`RuleVersion`, illetve `QuestionnaireVersion` a kérdéseivel).
Egy verzió létrejötte után nem módosul, minden változtatás új verziót hoz
létre. Az adatbázisban egy trigger minden módosító és törlő műveletet
elutasít ezeken a táblákon. Erre azért van szükség, mert a riasztás és a
kitöltés jelentése a keletkezéskori verziótól függ. Egy riasztás azt mondja,
„a 2. verzió szerint 140 Hgmm felett riaszt, és ez a mérés átlépte", egy
kitöltés azt, hogy „az 1. verzió pontozása szerint 6 pont, figyelmeztető
sáv". Ha a verziót utólag át lehetne írni, a régi riasztások és kitöltések
jelentése is megváltozna. A kérdőív pontozási táblája is a verzióban
tárolódik, a pontszámot kitöltéskor a rendszer ebből olvassa ki, így egy
későbbi kódmódosítás sem írja át a régi pontokat. A pontszámok egészek, így a
sávhatároknál nincs lebegőpontos kerekítési hiba.

### Riasztás és eseménytörténet

A riasztás (`Alert`) tárolja, melyik szabály melyik verziója nyitotta meg, és
mely adatok váltották ki. Minden további történés (ismételt aktiválódás,
megtekintés, felelőshöz rendelés, lezárás, szabálymódosítás, kiváltó adat
javítása) egy eseménysor (`AlertEvent`). Minden esemény a saját
alkalmazott verzióját és kiváltó adatait tárolja, így minden lépésnél
kiolvasható, melyik verzió milyen adat alapján mit állapított meg. Az
eseménytábla csak bővíthető, ezt szintén trigger biztosítja. A
deduplikációt (3.3. alfejezet) egy részleges egyedi index az adatbázisban is
garantálja. Egy beteg–szabály párra legfeljebb egy nem lezárt riasztás lehet.

### Előírás és alkalom

![Az adatmodell második része (kérdőívek, követési terv, kitöltések)](images/dolgozat_adatmodell_2.png){#abra:adatmodell2}

A követési terv eleme az előírás (`Assignment`). Megadja, mit (mérés vagy
kérdőív), milyen gyakran, milyen határidővel, mettől meddig. Az egyes alkalmak külön
sorok (`AssignmentOccurrence`), saját határidővel, státusszal (esedékes,
teljesítve, késve teljesítve, elmulasztva) és a teljesítő méréssel vagy
kitöltéssel. Az alkalmak menet közben jönnek létre (a háttérfolyamat
futásakor, vagy ha előbb érkezik adat, a mentéskor), nem előre, a teljes
időszakra. Így az előírás módosításakor vagy visszavonásakor nincs előre
legyártott sorozat, csak a még nyitott alkalom törlődik. Egy egyedi
megszorítás (előírás + határidő) garantálja, hogy a háttérfolyamat ismételt
futása sem hoz létre dupla alkalmat. Az alkalom a kérdőívverziót is rögzíti.
A beteg azt a verziót tölti ki, amelyik az alkalom létrejöttekor érvényes
volt.

### Azonosítók

Minden tábla elsődleges kulcsa UUID, nem sorszám. Az elsődleges védelem a
szerveroldali jogosultság-ellenőrzés, az UUID ehhez egy további réteg, mert nem
található ki végigpróbálgatással, és nem árulja el, hány rekord van. Ára a
nagyobb tárigény és a kevésbé tömör index, ami a vállalt adatmennyiségnél nem
érdemi hátrány.
