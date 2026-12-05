# Megvalósítás, üzemeltetés és tesztelés

## Fontosabb kódrészletek

A backendben hat helyen érdemes megnézni, hogyan válnak a működési szabályok
kóddá. Ezek a riasztás nyitása és deduplikációja, az időablakos szabály és a
javított mérések kezelése, a legutóbbi lezárt alkalom a státuszhoz, az
alkalmak ismételhető nyitása, az új kérdőívverzió mentése zárolással és a
jogosultsági szűrés. Ezeket a magyarázatukkal a C. melléklet tartalmazza.

## A felület

Az orvos kezdőoldala a hozzá rendelt betegek priorizált listája
(@abra:kep_beteglista). A felső kártyák státuszonként számolnak, és szűrőként
is működnek. A sorok csoportokban állnak (Döntésre vár, Figyelendő, Rendben).
Minden sorban a státusz, az ok, a teendők állapota és az utolsó adat ideje
látszik. A demóadatban négy státusz fordul elő, Kezelve státuszú beteg nincs.

![Az orvos beteglistája a státuszokkal](images/kepernyo_06_orvos_beteglista.png){#abra:kep_beteglista}

Egy riasztás kinyitott eseménytörténetét a @abra:kep_riasztas mutatja. A
riasztás három határsértő mérés után keletkezett. A negyedik mérés nem nyitott
újat, hanem ismételt aktiválódásként kapcsolódott hozzá, mert ugyanarra a
szabályra már volt nyitott riasztás. A megtekintés az orvos nevével rögzült.

![Egy riasztás részletei a magyarázattal és az eseménytörténettel](images/kepernyo_10_riasztas_reszletek.png){#abra:kep_riasztas}

A Szabályok fülön (@abra:kep_szabaly) a beteg szabályai a négy típus szerint
csoportosítva állnak, mindegyiknél a súlyosság és az érvényes verzió. A képen
a küszöbszabály szerkesztője látszik mentés előtt. A felső határ 180 helyett
175, az előnézet kiemeli a változott értéket, a gomb pedig jelzi, hogy a
mentés 2. verzióként történik. Alul a szabály verziói állnak. A felület
további képernyőképei a B. mellékletben találhatók.

![A szabályok és a küszöbszabály szerkesztése](images/kepernyo_11_szabalyszerkeszto.png){#abra:kep_szabaly}

## DevOps

### Konténerek és indítás

Minden komponens Docker-konténerben fut, és a Docker Compose egyetlen
paranccsal indítja a teljes rendszert, így a kipróbáláshoz nem kell Pythont,
Node.js-t vagy PostgreSQL-t telepíteni. A `docker-compose.yml` hat
szolgáltatást ír le, az adatbázist, a backendet, a háttérfolyamatot, a
CQL-szolgáltatást, a fejlesztői levelezőt (Mailpit) és a felületet. A backend
és a háttérfolyamat ugyanabból az image-ből épül, csak más paranccsal indul.
Az adatbázis tartalma elnevezett kötetben marad meg újraindítás után is. A
felület image-e kétlépcsős, az első a kódot fordítja le, a második már csak a
statikus fájlokat és az nginxet tartalmazza. A szolgáltatások image-ét,
indítóparancsát, indulási feltételét és az image-ek felépítését a G.
melléklet mutatja.

Az `api` konténer induláskor előbb lefuttatja a hiányzó migrációkat
(`alembic upgrade head`), és csak utána indítja a webszervert, így az
állapotellenőrzése csak naprakész sémánál sikeres. A háttérfolyamat erre vár,
tehát nem futhat régi sémán. Az `api` szándékosan nem függ a `cql`
szolgáltatástól. Ha a CQL-motor nem fut, a rendszer elindul, a riasztás
működik, és csak a NICE-kiértékelés végpontja ad hibát. Az adatbázis első
indulásakor egy induló szkript a tesztek adatbázisát (`pulse_test`) is
létrehozza.

### Demóadatok

A mesterséges demóadatokat külön parancs tölti be (`python -m seed` az `api`
konténerben), nem az indulás. A betöltő ismételten is futtatható, és a valódi
rögzítési úton dolgozik (lásd a 2.6.1. szakaszt). A mérések időpontjai a
betöltés idejéhez igazodnak. Mivel a betegeknél legkésőbb a betöltés utáni
napon 10:00-kor lejár egy határidő, és a Rendben beteg Adathiány státuszba
kerül (lásd a 3.2. alfejezetet), bemutató előtt az adatbázist törlöm, és újra
betöltöm az adatokat.

### Folyamatos integráció

Az ellenőrzéseket a GitHub Actions futtatja. Ez volt a legkézenfekvőbb. A
munkahelyemen Azure DevOpsot használok, de itt a nyilvános GitHub-repó adott
volt, és a GitHub Actions ehhez külön szolgáltatás nélkül használható. A CI
minden, a `develop` vagy a `main` ágra küldött változtatásnál, és minden, a
`main` ágra nyitott pull requestnél lefut, négy feladatból (job) áll.

| Feladat | Mit ellenőriz |
|------------|------------------------------------------------------------|
| Backend | ruff (hibák és formázás), a migrációk lefutnak egy PostgreSQL 17 adatbázison, és egyeznek a modellekkel (`alembic check`), a pytest legalább 70%-os lefedettséggel |
| Frontend | ESLint, Prettier, majd típusellenőrzés és fordítás |
| CQL-szolgáltatás | a szolgáltatás saját tesztjei (`node --test`) |
| Docker | a teljes rendszer felépítése és indítása, a demóadatok betöltése, a NICE-kiértékelés a valódi CQL-motorral, a böngészős tesztek Playwrighttal, végül annak ellenőrzése, hogy az új riasztásról szóló levél megérkezett a Mailpitbe, betegadat nélkül |

Az első három párhuzamosan fut, a Docker-feladat csak a backend és a frontend
sikere után indul. Hiba esetén a Playwright képernyőképei és nyomkövetése hét
napig letölthető, a konténerek naplója pedig a futás kimenetébe kerül. A
telepítés lépéseit és a tesztek futtatásának parancsait a G. melléklet
tartalmazza.

### Ágmodell és demókörnyezet

A napi munka a `develop` ágon folyik. A `main` ág csak pull requesttel kap
változást, egy-egy lezárt munkaszakasz végén, ilyenkor a commit címkét kap
(például `m2`). A nyilvános demókörnyezetbe a `main` ág változása csak
sikeres CI után települ, hiba esetén a szerver visszaáll az előző
változatra. A jelszavak és az aláírókulcs nincsenek a repóban.

## Tesztelés

A tesztek igazolják, hogy a működési szabályok (a 3. fejezet példái) a
kódban is úgy teljesülnek, ahogy leírtam őket, és megakadályozzák, hogy egy
későbbi módosítás csendben elrontson egy működő részt. Ezért nagy részük
nem egy függvényt vizsgál elszigetelten, hanem egy szabályt vagy egy
folyamatot, valódi adatbázison.

### Tesztszintek és eszközök

**Backend (pytest).** A tesztek valódi PostgreSQL-adatbázison (`pulse_test`)
futnak, nem memóriabeli helyettesítőn (lásd a 2.6.1. szakaszt), a
lefedettséget a pytest-cov méri. A futás elején a valódi Alembic-migrációk
hozzák naprakész állapotba az adatbázist, így a migrációk is tesztelve
vannak. Minden teszt egy külső tranzakcióban fut, amelyet a végén
visszagörgetek, így a tesztek nem hagynak nyomot, és nem zavarják egymást. A
tesztek a szolgáltatásréteget közvetlenül, vagy a FastAPI tesztkliensén át a
végpontokat hívják, a hitelesítéssel és a jogosultság-ellenőrzéssel együtt.
Az idő a tesztekben paraméter, a határidő-ellenőrzést végző függvény ugyanaz,
mint a háttérfolyamatban, csak szimulált időponttal hívom meg.

**CQL-szolgáltatás (`node --test`).** A Node beépített tesztfuttatója, új
függőség nélkül. A tesztek az integrációs próba hét beállítását (D. melléklet)
futtatják le a szolgáltatáson, és a korábban rögzített kimenettel vetik
össze, emellett a hibás bemenetekre adott válaszokat és a február 29-i
születésnap kezelését vizsgálják.

**Böngészős folyamattesztek (Playwright).** Az `e2e/` mappa tesztjei egy
elindított, frissen feltöltött demórendszeren, Chromiumban járják végig a
felhasználói folyamatokat, magyar nyelvi és budapesti időzóna-beállítással,
az nginxen és az API-n át egészen az adatbázisig. A lépések egymásra épülnek
(a beteg rögzít, utána az orvos látja), ezért egyszerre csak egy teszt fut.
Alternatívaként a Cypresst néztem meg. Mások tapasztalatai alapján a
Playwright mellett döntöttem, mert több böngészőmotort kezel, gyorsabban
futtatja a teszteket, és kevesebb kiegészítő kell hozzá. A verziója pontosan
rögzített (1.64.1), hogy helyben és a CI-ban azonos legyen.

**Láncpróba.** A pytest a CQL-szolgáltatást hamis klienssel helyettesíti. A
teljes láncot (adatbázis, FHIR-csomag, valódi CQL-motor, összevetés a saját
számítással) egy külön szkript próbálja ki a futó rendszeren, egy
demóbetegen, kézzel számolt elvárással. Ez egyetlen ellenőrzés, a CI
Docker-feladata futtatja.

A kódstílust a backendben a ruff ellenőrzi és formázza (egyetlen eszközként
váltja ki a korábban szokásos flake8, isort és black hármast), a felületen az
ESLint és a Prettier.

### A tesztek száma és a lefedettség

A backendben 848 tesztfüggvény van, a paraméterezett tesztek miatt a pytest
futáskor 1170 esetet hajt végre. A CI legutóbbi futásán (2026. november 27.)
ebből 1169 sikeres volt, 1 pedig várt bukás (lásd lent). Ugyanekkor a
Playwright mind a 31 tesztje és a CQL-szolgáltatás mind a 38 tesztje sikeres
volt. A területenkénti számokat az F. melléklet táblázata mutatja.

A backend utasítás-lefedettsége ugyanezen a futáson 99% volt, a 4213
utasításból 40 nem futott le. A CI az `app` csomagot a demóadat-betöltővel
együtt méri, és 70% alatt elbukik. A lefedettséget alsó korlátnak tekintem.
Megmutatja, melyik kódrészhez nem nyúl teszt, azt viszont nem, hogy a tesztek
a helyes viselkedést várják-e el. Erre
szolgálnak a kiemelt esetek és a független tesztkészletek (6.3. alfejezet).

### Kiemelt esetek

**Jogosultság.** A hozzáférés-ellenőrzést szolgáltatás- és végpontszinten is
tesztelem (3.7.4. szakasz), az összerendelés megszüntetésének, létrejöttének
és jövőbeli kezdetének azonnali hatásával együtt.

**Szabályhatárok és időablak-szélek.** A küszöbszabálynál a 140 Hgmm-es határ
maga még nem eltérés, a 141 már igen. A vérnyomás két értéke külön is
kiválthatja a riasztást, de ha mindkettő átlépi a határt, akkor is csak egy
riasztás keletkezik. Az időablakos szabály pontosan az N-edik eltérésnél
jelez. A pontosan 7 nappal korábbi mérés még beleszámít az ablakba, az egy
másodperccel korábbi már nem, és csak a szabály saját méréstípusa számít.

**Deduplikáció, javított mérés, verzióváltás.** Nyitott riasztás mellett a második
kiváltó adat ismételt aktiválódást ad, nem új riasztást, és a súlyosság nem
csökkenhet. A kitöltés az alkalomhoz rögzített kérdőívverzióval értékelődik,
és a romló trend vizsgálata verzióváltás után újraindul. Az F. melléklet szabálymódosítási példáját (szigorítás, ismételt
aktiválódás, a kiváltó mérés javítása) egy teszt lépésről lépésre
végigjárja. Az eredeti mérés megmarad, a korábbi esemény rá hivatkozik, a
riasztás nem záródik le magától, és a régi verzió szerinti jelentése nem
változik.

**Időzítés.** A határidő-ellenőrzés kétszeri futtatása ugyanazt az állapotot
adja, nem keletkezik dupla alkalom vagy riasztás. Külön tesztek vizsgálják a
helyi éjfél szerinti napfordulót, a késve teljesítést és a pótlási idő
végét.

**E-mail hibaág.** Sikertelen küldésnél a kézbesítés egy, majd öt perc múlva
újra próbálkozik, a harmadik sikertelen kísérlet után a sor sikertelen marad,
a riasztás pedig megvan. Két egyszerre futó kézbesítő kör ugyanazt a levelet
nem küldi el kétszer.

### A dátumozott példák tesztjei

A 3. fejezet dátumozott példáit és állításait tételenként vetettem össze a
tesztekkel. A 43 tételből 24-et már meglévő teszt ellenőrzött, 13-hoz új
teszt készült vagy a meglévő egészült ki, 3 tételnél a kód eltért a leírttól
(ebből kettőt a kód javításával megszüntettem, egy maradt), 3 pedig akkor nem
volt tesztelhető. Ez utóbbiak közül a demókérdőív új verziója azóta
elkészült, és a demóadat tesztje ellenőrzi. Teszt nélkül egy elvi állítás és
a nyitott döntések listája maradt. A megmaradt eltérést `xfail(strict=True)`
jelöli. A teszt a dolgozat szerinti elvárást rögzíti, és ha a kód vagy a
szöveg változik, a teszt jelez. A három eltérés leírását, valamint a mai
állapotban is fennálló hibák és korlátok listáját az F. melléklet
tartalmazza.
