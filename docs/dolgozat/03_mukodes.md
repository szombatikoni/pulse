# Működési szabályok, szabványos illesztés, jogosultság

Ez a fejezet dátumozott példákon mutatja be a működési szabályokat, vagyis azt,
hogyan áll elő a beteg státusza, hogyan kezeli a rendszer az ismétlődő teendőket és
az elmaradást, mi történik szabálymódosításkor és adatjavításkor, és hogyan
pontoz a kérdőív. A példák mesterséges adatokkal készültek, a tesztekkel való
összevetésüket a 4.4. alfejezet írja le. Utána egy klinikai irányelven
alapuló szabály integrációs próbája, a követési terv szabványos leképezése és
a jogosultságkezelés következik.

## A beteg státusza

A beteg státusza számított érték, nem tárolt mező. Ha tárolnám, az idő
múlásával elavulna. Egy beteg, akitől egy hete nem jött adat, magától nem
váltana Adathiányra, mert az idő múlása nem esemény, ami frissítené. Ezért a
rendszer minden lekérdezéskor a nyitott riasztásokból, az alkalmak
teljesítéséből, a legutóbbi adat frissességéből és a lezárás utáni megerősítő
adatból számolja ki. Több feltétel egyidejű fennállásakor a táblázatban
feljebb álló érvényes, a felület a többi okot is kiírja. A státusz
előállításának menetét a @abra:statusz mutatja.

| Státusz | Mikor |
|-----------|-------------------------------------------------|
| Súlyos | súlyos nyitott riasztás van |
| Figyelem | közepes nyitott riasztás van |
| Adathiány | egy előírás legutóbbi lejárt alkalma elmaradt, és nem pótolták, vagy nincs friss adat |
| Kezelve | az orvos lezárta a riasztást, de azóta nem érkezett rendben lévő adat |
| Rendben | friss, rendben lévő adat van, és a fentiek egyike sem áll fenn |

A legfontosabb elv, hogy sem a lezárás, sem az adat hiánya nem ad kedvező
státuszt (egy ismert kivételt az F. melléklet ír le). Egy frissen felvett beteg, akinek még nincs mérése, Adathiány
státuszú, nem Rendben. Előírás nélkül akkor friss az adat, ha a legutóbbi
mérés vagy kitöltés legfeljebb 7 napos. Ugyanez érvényes addig, amíg az
előírás első alkalma le nem zárult.

**Példa: lezárás, majd megerősítő mérés**

| Időpont | Esemény | Státusz |
|----------|---------------------------------------------|-------|
| szept. 16. | 7 napon belül a harmadik 140 Hgmm feletti szisztolés érték → közepes riasztás | Figyelem |
| szept. 21. 10:02 | Az orvos lezárja: „Telefonon egyeztettem, gyógyszer módosítva." | Kezelve |
| szept. 22. 07:40 | Mérés: 128/82 Hgmm, a szabály szerint rendben | Rendben |

Ha a lezárás után elmarad a mérés, a következő alkalom határideje után a
státusz Adathiány lesz. Ha a lezárás után újra magas érték jön, és a 7 napos
ablakban még ott vannak a korábbi magas mérések, a feltétel azonnal újra
teljesül, és új riasztás nyílik. A lezárás a riasztást zárja le, a korábbi
méréseket nem törli.

![A beteg státuszának előállítása](images/statusz_elallitas.png){#abra:statusz width=60%}

## Esedékesség és elmaradás

Az orvos előírást állít be, például *vérnyomásmérés naponta, 10:00-ig,
10 napig.* Minden alkalomhoz egy időszak tartozik, napi előírásnál a naptári
nap, heti vagy N napos előírásnál a teljes időköz. A határidő az időszak
utolsó napján, a beállított időpontban van.

- **Melyik alkalomé a mérés?** Amelyiknek az időszakába a mérés időpontja
  esik, a beteg nem választ alkalmat.
- **Időben vagy késve?** A határidő előtti rögzítés teljesíti az alkalmat, a
  későbbi késve teljesíti. A döntés a rögzítés tárolt időpontjának és a
  határidőnek az összevetéséből születik, így nem függ attól, hogy a
  háttérfolyamat mikor futott utoljára. A háttérfolyamatra csak akkor van
  szükség, ha semmi nem érkezik. Ő jelöli elmulasztottnak az alkalmat, és ő
  indítja az elmaradt adatra vonatkozó szabályt.
- **Meddig pótolható?** Mérést legfeljebb két napra visszamenőleg lehet
  rögzíteni, a mérés időpontjától számítva. Egy elmulasztott alkalom így
  addig pótolható, amíg az időszakába eső mérés még rögzíthető, utána
  végleges. A kétnapos határ csak az új mérés visszadátumozására vonatkozik.
  A már rögzített mérés értéke időkorlát nélkül javítható, a javítás a mérés
  időpontját nem változtatja meg.

Egy alkalom életciklusát a @abra:alkalom mutatja.

![Egy alkalom életciklusa](images/dolgozat_folyamat_kirendeles.png){#abra:alkalom}

| Időpont | Esemény | Alkalom |
|---------|-----------------------------------|---------------|
| szept. 22. 00:00 | A háttérfolyamat létrehozza a 22-i alkalmat (határidő 10:00) | #1 esedékes |
| szept. 22. 07:40 | Mérés érkezik (m1) | #1 teljesítve |
| szept. 23. 10:15 | A 23-i alkalomra határidőig nem jött mérés | #2 elmulasztva → Adathiány |
| szept. 24. 08:10 | A beteg rögzíti: „tegnap 19:00-kor mértem" (m2) | #2 késve teljesítve |
| szept. 24. 08:12 | A beteg rögzíti a mai mérést (m3, 07:30) | #3 teljesítve |

Az első elmulasztás a státuszt azonnal Adathiányra állítja. Riasztás csak
az „elmaradt adatküldés" szabályban beállított számú (alapértelmezés szerint
két egymást követő) elmulasztás után keletkezik. Mérésnél az alkalom a
pótlási idő végéig, az időszak vége után 48 óráig még teljesíthető, ezért a
szabály csak ezután számolja elmulasztottnak. A riasztás így később
keletkezik, mint ahogy a határidő lejár, a státusz viszont ettől függetlenül
már a határidőnél Adathiány.

**Kérdőívnél nincs pótlás.** A kérdőív a kitöltés pillanatának állapotáról
szól, ezért nem dátumozható vissza. A kitöltés mindig az aktuális alkalomhoz
számít, az elmaradt korábbi alkalom elmulasztva marad. A kérdések időszaka
ezért a kirendelés gyakoriságához igazodik. Heti kérdőív az elmúlt hétre
kérdez, napi az aznapra. A demókérdőív első verziója heti kirendelés mellett
még az előző éjszakára és az aznapra kérdezett, a második verzióban a
kérdések az elmúlt hétre szólnak, a pontozás és a sávok változatlanok. Ez
egyben a verzióváltást is bemutatja.

## Riasztás, deduplikáció és szabálymódosítás

A riasztás életútja egy egyszerű állapotgép (keletkezett → megtekintett →
felelőshöz rendelt → lezárt). Lépés kihagyható, visszaút nincs. Lezárni
bármelyik nyitott állapotból, de csak indoklással lehet, és minden váltás
eseményként rögzül (ki, mikor, mit).

A riasztás életútját a @abra:riasztas mutatja.

![A riasztás életútja](images/folyamat_riasztas.png){#abra:riasztas}

A riasztásokat a rendszer beteg és szabály szerint vonja össze. Nyitott
riasztás mellett ugyanarra a szabályra érkező újabb kiváltó adat nem nyit új
riasztást, hanem „ismételt aktiválódás" eseményt ad. A súlyosság ilyenkor
emelkedhet, de nem csökkenhet. A demóadatokban Szabó Jánosnál ez látszik. A
harmadik 140/90 Hgmm feletti mérés megnyitja az időablakos szabály riasztását,
a negyedik ugyanahhoz kapcsolódik, így egy riasztás tartozik hozzá, egy ismételt
aktiválódással.

Szabálymódosításkor ugyanaz a nyitott riasztás folytatódik, az új adatot
viszont már az új verzió értékeli. Minden esemény tárolja az alkalmazott
verziót és a kiváltó adatokat. Az F. melléklet dátumozott példája ezt
lépésenként mutatja. Az orvos szigorít a szabályon, egy újabb mérés már az új
verzió szerint aktiválja újra a riasztást, majd a beteg kijavít egy kiváltó
mérést. A javított mérés nem írja felül az eredetit, és a korábbi esemény
továbbra is az eredetire hivatkozik. Automatikus lezárás azért nincs, mert a
javítást a beteg végzi, és a rendszer nem tudja ellenőrizni. Egy riasztás nem
tűnhet el egy betegoldali módosítás miatt.

**Kérdőív-verzióváltás.** A beteg azt a verziót tölti ki, amelyik az alkalom
létrejöttekor érvényes volt. A kiértékelési sávok a
verzió részei, így az új verzió a saját pontozásával együtt a saját sávjait
hozza. A romló trendet a rendszer csak azonos verziójú kitöltések között
vizsgálja, verzióváltás után a vizsgálat újraindul.

## Kérdőív-pontozás

A pontozás egységes, több pont rosszabb állapotot jelent. Skálás kérdésnél a
kérdőív készítője megadja, melyik vég a jobb állapot, és a rendszer ebből
úgy számolja a pontokat, hogy a jobb vég mindig 0 pont.

- Ha a kisebb érték a jobb, pont = válasz − a skála minimuma.
- Ha a nagyobb érték a jobb, pont = a skála maximuma − válasz.

A kész válasz → pont tábla a kérdőívverzióban tárolódik. A kiértékelési
sávoknak hézag és átfedés nélkül le kell fedniük a 0-tól a legnagyobb
elérhető pontszámig tartó tartományt, így minden kitöltés pontosan egy sávba
esik. Ezt a rendszer a verzió létrehozásakor ellenőrzi.

A demókérdőív sávjai 0–5 rendben, 6–10 figyelmeztető, 11–13 kritikus. Egy
számpéldát (6 pont, figyelmeztető sáv) az F. melléklet mutat, ez a tesztek
között is szerepel. A kérdőívszabály a sávra
riaszt. A demóadatokban a figyelmeztető vagy kritikus sáv közepes, a
kritikus sáv súlyos riasztást ad. A vérnyomásnál a demó 7 napon belül három
140/90 Hgmm feletti mérés után közepes, 180 Hgmm szisztolés felett azonnal
súlyos riasztást ad. Ezek bemutató
értékek, nem klinikai ajánlások, a valódi határokat az orvos betegenként
állítja be.

**Mit lát a beteg?** A kitöltés után csak nyugtát kap, a pontszámot, a sávot
és a riasztást nem. Egy orvosi értelmezés nélküli „Súlyos" vagy „kritikus"
felirat megijesztheti, vagy épp hamis megnyugvást adhat. A riasztás az
orvosnak szól, aki eldönti, mi a teendő. Ha a beteg látná, melyik válasz
mennyi pontot ér, az a válaszait is befolyásolhatná. Az értelmezést az orvos
közli, a riasztás lezárásakor rövid visszajelzést küldhet, amelyet a beteg a
teendői között lát.

## Integrációs próba: ajánláson alapuló szabály szabványos adatokon

A témavezetőm javaslatára a szabálykiértékelést egy publikált klinikai
irányelvhez kötöttem. A vérnyomásátlag számításának módja az irányelvből jön,
az adat FHIR R4 formában kerül a kiértékeléshez, a számítást pedig egy nyílt
forráskódú CQL-motor végzi. Az alap a brit NICE NG136 irányelve a
felnőttkori magas vérnyomásról [@nice-ng136]. A kezelés követésénél az otthon
mért átlagot kell a célhoz mérni (80 év alatt 135/85 Hgmm alatt, 80 éves
kortól 145/85 Hgmm alatt). Az első mérési napot az irányelv a diagnózisnál
hagyja el, a próba a követésnél is.

A mérések FHIR R4 Observation formában, LOINC- és UCUM-kóddal kerülnek a
motor elé. A szabály CQL-ben (Clinical Quality Language) készült [@cql-spec],
ebből egy fordító előre ELM-et (a CQL gépi formáját) készít, ezt a
cql-execution motor futtatja [@cql-execution], a FHIR-adatot a cql-exec-fhir
adapter adja át neki [@cql-exec-fhir]. A motor JavaScript-könyvtár, Node.js-en
fut. Beépítésre három út jött szóba. Az első a kiértékelésenként külön
Node-folyamat, a második egy Java-alapú motor (JDK 17-es futtatókörnyezettel),
a harmadik egy külön szolgáltatás, amelyet a backend HTTP-n hív. Az első, önálló próba (a repó `integration/`
mappájában, Dockerrel futtatható) még egyszer lefutó parancsokkal dolgozott.
A beépítésnél a témavezető javaslatát elfogadva a harmadik utat választottam.
A szolgáltatás induláskor egyszer tölti be az ELM-et, így a kérésenkénti
indítás költsége elmarad. A HTTP-felületet a Node beépített `http` modulja
adja, a backend a Python standard könyvtárával hívja, új függőség nélkül.

Egy végpont a beteg utolsó hét lezárt napjának vérnyomásméréseit
értékelteti ki, és az eredményt saját, törtekkel végzett számítással veti
össze. Ha a motor nem érhető el, csak ez a végpont ad hibát. Az eredményt az
orvosi adatlap tájékoztató panelje mutatja, nem tárolódik, és nem hat a
státuszra és a riasztásokra. A rendszer saját adatmodellje marad az
elsődleges, de a beteg adatai egy végponton FHIR R4 formában is kiadhatók
(Observation LOINC- és UCUM-kóddal, Questionnaire, QuestionnaireResponse).

### Eredmény és ellenőrzés

Az önálló próba egy mesterséges, 68 éves beteg négy napnyi méréséből
számol. Az alapbeállítással az első nap (okt. 5.) négy mérése kiesik, marad
12 mérés három napról. Az átlag 135 / 84,4 Hgmm, a cél 135/85 alatt. A
szisztolés átlag nincs a határ *alatt*, ezért a cél nem teljesül. A próba
ebből egy mondatos magyarázatot is ad.

> Átlag 135,0/84,4 Hgmm, 12 mérésből (2026-10-06 – 2026-10-08, 3 nap); a
> 2026-10-05-i 4 mérés első napként kiesett; célérték: 135/85 Hgmm alatt
> (68 éves; mindkét átlagnak a határ alatt kell lennie): a cél NEM teljesül.

Az eredményt egy, a CQL-t és a motort nem használó, pontos törtekkel számoló
szkript ellenőrzi, hét beállításban, mindegyikben egyezik. A próba három
hibát tárt fel. A CQL-lekérdezés alapértelmezésben kiszűri az ismétlődő
értékeket, így két azonos mérés egynek számított volna. A motor egy meg nem
adott paraméterre hamis eredményt adott. UTC-ben kiadott méréseknél egy
éjfél utáni mérés az előző napra csúszna. Az átvett ajánlásokat, a próba
felépítését, a hét beállítást, a feltárt hibákat, a nyitott döntéseket és a
korlátokat a D. melléklet részletezi.

## A követési terv illesztése szabványos protokoll-leíráshoz

A próba egyetlen szabályt kötött az irányelvhez. Azt is megvizsgáltam, hogyan
illeszkedne a PULSE követési terve és a szabályai egy szabványos
protokoll-leíráshoz, a FHIR R4 PlanDefinition [@fhir-r4-plandefinition],
Library [@fhir-r4-library] és CarePlan [@fhir-r4-careplan] erőforrásához,
ugyanazon a NICE NG136 szerinti protokollon. Ez leképezési terv, nem
megvalósítás, a rendszer ezeket az erőforrásokat nem adja ki és nem fogadja
be. A legfontosabb megállapítás, hogy a PULSE-ban nincs protokollszintű
követési sablon. A szabály és az előírás is egy beteghez tartozik, a
CQL-könyvtár pedig fájlként él a CQL-szolgáltatás mellett. A beteg- és az
eredményszinten viszont szinte mindennek van megfelelője, többnyire
részleges. A legfontosabb megfeleltetéseket az alábbi táblázat foglalja
össze. A három szint és az öt beilleszthetőségi kérdés leírását, a két modell
eltéréseit és a lehetséges megvalósítási irányokat az E. melléklet
tartalmazza, a teljes, 38 soros táblázat és egy példa a repó
`integration/FHIR_lekepezes.md` fájljában van.

| Szint | FHIR R4 elem | PULSE-megfelelő | Illeszkedés |
|------------|----------------------------|----------------------------|--------------|
| protokoll | PlanDefinition azonosítása, forrása és logikája (url, version, relatedArtifact, library) | nincs tárolva, a szabályverziók és a CQL-könyvtár között nincs hivatkozás | nincs |
| protokoll | Library.parameter | a CQL-könyvtár 11 paramétere | részleges, az alapérték elvész |
| protokoll | Library.dataRequirement | a CQL lekérése és a méréstípus LOINC-kódja | teljes |
| beteg | CarePlan.instantiatesCanonical (melyik protokollból jön a terv) | nincs | nincs |
| beteg | CarePlan tevékenységének időzítése (Timing) | az előírás gyakorisága, kezdete, vége és javasolt időpontja | részleges, a határidő és a pótlási idő nem írható le |
| beteg | ServiceRequest előírásonként | előírás | részleges |
| beteg | Task alkalmanként | alkalom | részleges, saját konvenció |
| eredmény | Observation, QuestionnaireResponse | mérés, kitöltés (a kiadás ma is megvan) | teljes |
| eredmény | Observation.basedOn, QuestionnaireResponse.basedOn | az alkalmat teljesítő mérés vagy kitöltés | részleges |
| eredmény | DetectedIssue, Task, Provenance, Flag | riasztás és a beteg státusza | részleges, nincs egyetlen megfelelő |

## Biztonság és jogosultságkezelés

A PULSE egészségügyi jellegű adatok kezelésére készült (a demóban kizárólag
mesterséges adatokkal), ezért a jogosultságot végig a szerveren ellenőrzöm. A
felület elrejthet gombokat, de ez csak kényelmi funkció, minden döntés a
backendben születik, az adatbázis aktuális állapotából.

### Hitelesítés

A felhasználó e-mail-címmel és jelszóval lép be (`POST /api/auth/login`). Az
e-mail-címet a rendszer kisbetűsítve tárolja és keresi. A jelszó nem kerül az
adatbázisba, csak az Argon2-hash-e (argon2id, a pwdlib ajánlott
beállításával), amely magában hordozza a véletlen sót és a paramétereket
(`backend/app/core/security.py`).

Sikertelen belépésnél mindig ugyanaz a 401-es válasz jön, akár ismeretlen az
e-mail-cím, akár rossz a jelszó, letiltott fióknál is. Egy kivétel van. Ha a
jelszó helyes, de a fiók le van tiltva, a válasz 403 (`account_disabled`
kóddal), hogy a felület megmondhassa az okot. Ezt csak a jelszó ismerője
tudhatja meg (`backend/app/api/auth.py`). Ismeretlen címnél is lefut egy
jelszó-ellenőrzés egy próbahash-sel, így a válaszidőből sem derül ki, létezik-e
a fiók. Új fiók legalább 10 karakteres jelszóval hozható létre. Belépéskor
csak a felső határt (255 karakter) vizsgálom, hogy a belépés ne árulja el a
szabályt, és egy későbbi szabályváltozás ne zárja ki a régi fiókokat.

Sikeres belépés után a szerver HS256-tal aláírt JWT-t ad, amely csak a
felhasználó azonosítóját, a kiállítás idejét és a lejáratot tartalmazza. A
tartalma olvasható (kódolt, nem titkosított), a hamisítás ellen az aláírás
véd. Az érvényesség 60 perc, környezeti változóval állítható. Megújító tokent
eredetileg terveztem, de elhagytam. Ekkora rendszerhez a 60 perces token és
az újrabelépés elég, a megújító token pedig új, külön védendő felületet
nyitott volna.

A felület a tokent a böngésző munkamenet-tárolójában (`sessionStorage`)
tartja, és az `Authorization: Bearer` fejlécben küldi, a lap bezárásakor
törlődik. Ha egy tokennel küldött kérésre 401 jön, a felület újrabelépő
ablakot nyit ugyanarra a fiókra, a félig kitöltött űrlap megmarad. Ezt a
tárolást azért választottam, mert egyszerűbb, és nem kell hozzá
CSRF-védelem. Az ára, hogy egy XSS-hiba esetén egy támadó szkript
kiolvashatná a tokent. A `httpOnly` süti ez ellen véd, cserébe
CSRF-védelmet igényel. Mesterséges adatokkal ezt vállalhatónak tartottam,
éles rendszerben `httpOnly` sütit használnék.

A szerepkört szándékosan nem teszem a tokenbe. A szerver minden kérésnél az
adatbázisból tölti be a felhasználót, és ha a fiók nem aktív, 401-et ad. Így
az admin által elvégzett letiltás azonnal hat, nem a token lejártakor, ami
ellensúlyozza, hogy a JWT lejárat előtt nem vonható vissza.

### Szerepkörök és az ellenőrzés helye

Három szerepkör van (beteg, orvos és admin). Az ellenőrzés két szinten
történik, mindkettő a backendben. Az első a FastAPI függőségrendszere
(`backend/app/api/deps.py`). A `get_current_user` ellenőrzi a token aláírását
és lejáratát, betölti a felhasználót, és megnézi, hogy aktív-e, különben 401
a válasz. A `require_roles` függőség-gyár erre épül, és a megadott
szerepkörön kívül mindenkinek 403-at ad. Ebből három rövid típus készül
(`PatientUser`, `DoctorUser`, `AdminUser`), így a végpont paramétereiből
látszik, ki hívhatja. Bejelentkezés nélkül csak a belépés, az
állapot-ellenőrzés (`/api/health`) és az API-leírás érhető el.

A második szint a betegadat. Erre egyetlen közös függvény van
(`can_access_patient`, `backend/app/services/access.py`), amelyet a végpontok
az `ensure_patient_access` segédfüggvényen keresztül hívnak. A beteg csak a
saját adataihoz fér hozzá, az orvos csak olyan beteghez, akivel a kérés
pillanatában érvényes összerendelése van, az admin betegadatot egyáltalán
nem ér el. Az admin végpontjai a felhasználókat (létrehozás, módosítás,
letiltás, újraengedélyezés), az orvos–beteg összerendeléseket (létrehozás,
megszüntetés), a méréstípusok rögzíthető tartományát és a háttérfolyamat
ellenőrzésének kézi indítását kezelik.

### Szerveroldali szűrés

A @abra:biztonsag egy kérés útját mutatja a böngészőtől a tokenellenőrzésen és
a szerepkör-ellenőrzésen át a beteghez szűrt lekérdezésig (a
szerepkör-ellenőrzés kimarad azoknál a végpontoknál, amelyeket bármely
bejelentkezett szerepkör hívhat), valamint azt, hogy mely szolgáltatások
érhetők el a gépről. A portok csak a saját gépről érhetők el (`127.0.0.1`).
A CQL-szolgáltatás és a háttérfolyamat nem nyit portot a gép felé (a
`docker-compose.yml` egyikhez sem rendel `ports` bejegyzést), a Mailpitnek
csak a webes felülete érhető el. A backend a compose belső hálózatán, a
`http://cql:8080` címen éri el a motort, így kiértékelést csak a backenden át,
a beteg hozzárendelt orvosa kérhet. A titkok (adatbázis-jelszó, a tokenek
aláírókulcsa) környezeti változóból jönnek, a fájlban lévő alapértékek csak
helyi fejlesztésre valók.

![A biztonsági architektúra: a kérés útja és a hálózati határok](images/dolgozat_biztonsag.png){#abra:biztonsag}

Az orvos és a beteg összerendelése (`DoctorPatient`) időbeli érvényességgel
rendelkezik, van kezdete, és a vége lehet üres (nyitott) vagy egy időpont.
Mivel minden kérés újra lekérdezi, az összerendelés lezárása után a szerver
már a következő kérést elutasítja, egy új összerendelés pedig azonnal
megnyitja az adatokat. A jövőre időzített még nem ad hozzáférést. Az
adatbázis két megszorítással védi a táblát. A záró időpont nem lehet a kezdő
előtt, és ugyanarra a párra az érvényességi időszakok nem fedhetik át
egymást. A lezárt sorok megmaradnak, így a korábbi összerendelések
visszakereshetők. A listák ugyanezen az elven szűrnek. Az orvos beteglistája
és a Riasztások oldal csak az éppen hozzá rendelt betegeket, illetve azok
riasztásait kérdezi le, az idegen beteg meg sem jelenik.

Ha valaki idegen erőforrást kér, a szerver a következőképpen válaszol.

| Helyzet | Válasz |
|----------------------------------------------|-------|
| nincs token, lejárt vagy hibás token, letiltott fiók | 401 |
| rossz szerepkör (pl. beteg egy orvosi végponton) | 403 |
| idegen beteg, vagy nem létező betegazonosító | 403 |
| nem létező vagy idegen riasztás, szabály, illetve mérés javítása | 403 |
| a jogosult beteghez nem tartozó előírás | 404 |
| nem létező kérdőívsablon (a szerkesztőben) | 404 |

A betegadatot érintő erőforrásoknál a nem létező azonosítóra is 403 jön, így
a válaszból nem derül ki, hogy az azonosító létezik-e. Az előírásnál a 404 a
beteghez való jogosultság ellenőrzése után jön. A kérdőívsablon nem
betegadat, bármely orvos szerkesztheti.

### A bemenet ellenőrzése és a tesztek

Minden kérés törzsét Pydantic-séma ellenőrzi, mielőtt a szolgáltatáshoz érne.
A hibás bemenetre 422 a válasz, amely a beküldött értéket nem írja vissza. A
séma korlátozza a mezők hosszát és a listák méretét, a mérés idejét csak
időzónával fogadja el. A mért értéket a szolgáltatás a méréstípus tárolt
tartományához méri, és a tartományon kívüli értéket okkóddal utasítja el.

A végpontoknál 49 tesztfüggvény ellenőrzi, hogy idegen orvos, idegen beteg
és admin 403-at kap (F. melléklet). Két független tesztkészlet a
követelményekből készült (6.3. alfejezet). A böngészős tesztben egy orvos
egy idegen beteg adatlapjának címét nyitja meg, és 403-at kap.
