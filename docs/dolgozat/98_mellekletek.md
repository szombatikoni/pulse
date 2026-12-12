# A. melléklet: A követelmények részletes állapota {-}

A táblázatok utolsó két oszlopa a 2026. december 10-i állapotot mutatja.
**Bemutatható**, ha elejétől végéig működik, és teszt ellenőrzi. **Részben**, ha
egy része kész, a cella megnevezi a hiányzó részt. **Terv**, ha még nem készült el. A
bizonyítékok a backend tesztfájljai (`backend/tests/`) és a böngészős
folyamattesztek (`e2e/`, hat fájlban 34 teszt). A táblázatok sorszámai a fő
fájlra (`m2_folyamatok.spec.ts`) hivatkoznak, amely a felületen 18 lépésben
viszi végig a folyamatokat. A NICE-panelt (5 teszt), a kérdőívszerkesztőt
(3 teszt), a megjegyzést és a küszöbvonalat (3 teszt), az admin felületet (2 teszt) és a témaváltót (3 teszt) külön fájl ellenőrzi. Az első hat lépés a mérés és a kérdőív
alapfolyamata, vagyis az
orvosi lista (1.), a riasztás magyarázata (2.), idegen beteg adatlapja (3.),
mérés rögzítése (4.), kérdőív kitöltése (5.) és a jelzés az orvosnál (6.). A
többi a követési terv (7–10.), a szabályok (11–12.), a Riasztások oldal
sorainak tördelése keskenyebb ablakban (13.), a riasztáskezelés (14–16.) és a
mérésjavítás (17–18.).

**Funkcionális követelmények**

**Hitelesítés és hozzáférés**

| Az. | Követelmény | Állapot | Mi bizonyítja, mi hiányzik |
|-------|----------------------------|-------------|------------------------------|
| F1 | E-mail és jelszó alapú bejelentkezés (JWT), három szerepkör (beteg, orvos, admin). | bemutatható | `test_auth_api.py`, `test_security.py`. A böngészős teszt minden lépése belépéssel indul |
| F2 | Minden végpont szerveroldalon szűr, a beteg csak a saját adatait, az orvos csak a hozzá rendelt betegekét, az admin az adminisztratív erőforrásokat éri el. | bemutatható | `test_access.py`, `test_patient_api.py`, `test_questionnaire_api.py` (idegen beteg, admin, bejelentkezés nélkül), böngészős teszt 3. |
| F3 | Az orvos–beteg összerendelés időbeli érvényességű, megszűnésekor a hozzáférés azonnal megszűnik, létrejöttekor megnyílik. | bemutatható | `test_access.py`, `test_patient_api.py` (a megszüntetés és a létrehozás azonnal hat). Az összerendelés felületét az F20 adja |

**Beteg**

| Az. | Követelmény | Állapot | Mi bizonyítja, mi hiányzik |
|-------|----------------------------|-------------|------------------------------|
| F4 | Mérés rögzítése a törzsadatban szereplő típusokhoz, többértékű méréssel. | bemutatható | `test_measurements.py`, `test_patient_api.py` (teljes folyamat a rögzítéstől az orvosi nézetig), böngészős teszt 4. |
| F5 | A korábbi mérések listában és grafikonon, típusonként, időszakszűréssel. | részben | a lista napokra bontva és a típus szerinti szűrés kész (`test_measurements.py`, böngészős teszt 4.). A grafikon 14, 30 vagy 90 napos időszakkal az Előzményeim oldalon elkészült, de teszt még nem ellenőrzi |
| F6 | Az esedékes teendők listája határidővel, a kirendelt kérdőívek kitöltése. | bemutatható | a kitöltés és a határidős teendőlista (mi esedékes, mi kész, mi maradt el) a tárolt alkalmakból (`test_tasks.py`, `test_occurrences.py`, böngészős teszt 4. és 5.) |
| F7 | Hibás mérés javítása újrakiértékeléssel, időkorlát nélkül. Új mérés rögzítése legfeljebb két napra visszamenőleg. A felület felajánlja a pótolható alkalmat. | bemutatható | a kétnapos határ és a pótolható alkalom felajánlása (`test_measurements.py`, `test_tasks.py`, böngészős teszt 4.), a javítás újrakiértékeléssel (`test_measurement_correction.py`, böngészős teszt 17. és 18.) |
| F8 | Értesítés az esedékes teendőkről (felületen és e-mailben). | részben | a felületen a beteg a teendői között látja az előírás változásait és az orvos visszajelzését (`test_plan_changes.py`, `test_alert_lifecycle.py`, böngészős teszt 8., 10. és 16.). A betegnek szóló e-mail nem készült el |

**Orvos**

| Az. | Követelmény | Állapot | Mi bizonyítja, mi hiányzik |
|-------|----------------------------|-------------|------------------------------|
| F9 | Priorizált beteglista öt státusszal (Súlyos, Figyelem, Adathiány, Kezelve, Rendben), egy mondatos indoklással. Sem a lezárás, sem az adathiány nem ad Rendben státuszt (egy ismert kivétel: F. melléklet). | bemutatható | öt státusz indoklással, státusz szerinti szűréssel, név szerinti kereséssel és a teendők állapotával (`test_status.py`, `test_tasks.py`, `test_alert_lifecycle.py`, böngészős teszt 1., 6. és 15.) |
| F10 | A beteg adatlapja: grafikonok küszöbvonalakkal, mérések, kitöltések, riasztások magyarázattal, megjegyzések. | bemutatható | a riasztások magyarázattal és idővonallal, a teendők teljesítése, a mérések (a riasztást kiváltók jelölve), a kitöltések és a grafikonok a szabályok határvonalaival kész (böngészős teszt 2. és 6.), a megjegyzés (`test_notes_api.py`), a grafikon küszöbvonala és a megjegyzés a felületen (böngészős teszt `m3_a8_megjegyzes.spec.ts`) |
| F11 | Négy, betegenként paraméterezhető szabálytípus (egyszeri küszöbátlépés, időablakos ismétlődés, kérdőív-pontszám határa vagy romló trendje, elmaradt adatküldés). | bemutatható | mind a négy típus és a beállító felület (`test_rules.py`, `test_rule_types.py`, `test_questionnaires.py`, `test_rules_api.py`, böngészős teszt 11. és 12.) |
| F12 | Minden szabálymódosítás új, megváltoztathatatlan verziót hoz létre, a riasztás a keletkezéskori verzióra hivatkozik. | bemutatható | az adatbázisban triggerrel védve (`test_rules.py`), a módosítás a felületről új verziót hoz létre (`test_rules_api.py`, böngészős teszt 11.) |
| F13 | Kérdőívszerkesztő (skálás, egy- és többválasztós kérdések, pontozás, kiértékelési sávok), egységes pontozási irány, minden módosítás új verzió. | bemutatható | a pontozás, a sávok és a verziózás (`test_questionnaires.py`), a szerkesztő új kérdőívvel és új verzióval (`test_questionnaire_editor_api.py`, böngészős teszt `m3_a5_kerdoivszerkeszto.spec.ts`) |
| F14 | Követési terv: mit, milyen gyakran, milyen határidőre, mettől meddig. Az alkalmak külön rögzülnek, a határidőket háttérfolyamat ellenőrzi. | bemutatható | az előírás, a tárolt alkalmak és a háttérfolyamat (`test_tasks.py`, `test_occurrences.py`, `test_worker.py`), az orvosi felület új előírással, módosítással és visszavonással (`test_plans_api.py`, `test_plan_changes.py`, böngészős teszt 7–10.) |
| F15 | Riasztáskezelés: megtekintés, felelőshöz rendelés, lezárás kötelező indoklással. Minden váltás eseményként rögzül, lezáráskor rövid, a betegnek szóló visszajelzés küldhető. | bemutatható | `test_alert_lifecycle.py`, `test_alerts_api.py`, böngészős teszt 14–16. |
| F16 | Megjegyzés a beteghez. | bemutatható | csak a hozzárendelt orvosok látják, nem szerkeszthető (`test_notes_api.py`, böngészős teszt `m3_a8_megjegyzes.spec.ts`) |

**Riasztások**

| Az. | Követelmény | Állapot | Mi bizonyítja, mi hiányzik |
|-------|----------------------------|-------------|------------------------------|
| F17 | Minden riasztás és esemény tárolja az alkalmazott szabályverziót és a kiváltó adatokat, ebből olvasható magyarázat készül. Szabálymódosítás után ugyanaz a riasztás folytatódik. Javított kiváltó adatnál a riasztás megjelölődik, és az orvos zárja le. | bemutatható | a verzió, a kiváltó adat és a magyarázat (`test_rules.py`, böngészős teszt 2.), a módosítás eseménye (`test_rules_api.py`, böngészős teszt 11.) és a javításé (`test_measurement_correction.py`, böngészős teszt 18.) |
| F18 | Deduplikáció: nyitott riasztás mellett az új kiváltó adat „ismételt aktiválódás" esemény, a súlyosság emelkedhet. | bemutatható | `test_rules.py`, `test_questionnaires.py` (ismételt aktiválódás, a súlyosság nem csökken, adatbázisszinten is csak egy nyitott riasztás), böngészős teszt 2. |
| F19 | A riasztás adatbázis-tranzakcióban jön létre, az e-mail ettől elkülönítve, újrapróbálkozással megy ki. | bemutatható | a riasztás és a várakozó kézbesítési sor a méréssel vagy a kitöltéssel egy tranzakcióban jön létre. A háttérfolyamat küldi, újrapróbálkozással (`test_deliveries.py`). A CI a levél megérkezését a Mailpitben is ellenőrzi |

**Admin**

| Az. | Követelmény | Állapot | Mi bizonyítja, mi hiányzik |
|-------|----------------------------|-------------|------------------------------|
| F20 | Felhasználók, orvos–beteg összerendelések és méréstípusok kezelése. | bemutatható | felhasználó létrehozása, letiltása és újraengedélyezése, összerendelés létrehozása és megszüntetése, a méréstípusok rögzíthető tartománya. Új méréstípus nem vehető fel (`test_admin_users_api.py`, `test_admin_api.py`, `test_disabled_patient.py`, böngészős teszt `m3_a1_admin.spec.ts`) |

**Nem funkcionális követelmények**

| Az. | Követelmény | Állapot | Mi bizonyítja, mi hiányzik |
|-------|----------------------------|-------------|------------------------------|
| NF1 | Biztonság: JWT-alapú hitelesítés, hashelt jelszó, szerveroldali jogosultság, célzott tesztekkel. | bemutatható | Argon2-hash, `test_security.py`, `test_auth_api.py`, `test_access.py`, valamint a követelményekből függetlenül írt tesztek (`independent_*`) |
| NF2 | Auditálhatóság: a verziók megváltoztathatatlanok, a riasztásokhoz teljes eseménytörténet tartozik. | bemutatható | a verziók és az események adatbázis-triggerrel védettek (`test_rules.py`, `test_questionnaires.py`), a riasztás-életút minden váltása esemény (`test_alert_lifecycle.py`) |
| NF3 | Tesztelés: pytest, legalább 70% lefedettség, kiemelt határesetekkel. | bemutatható | 881 backend-tesztfüggvény (futáskor 1212 eset). A CI 70% alatti lefedettségnél hibát jelez, a böngészős folyamatteszt is a CI-ban fut |
| NF4 | Teljesítmény: a kiértékelés és a fő végpontok ideje mérve, növekvő adatmennyiségnél. | bemutatható | a mérés eredményei az 5.3. alfejezetben és az F. mellékletben. Azt, hogy a listák lekérdezéseinek száma nem nő a betegszámmal, teszt ellenőrzi (`test_patient_list_queries.py`, `test_alert_list_queries.py`) |
| NF5 | Telepíthetőség: Docker, GitHub Actions CI/CD, nyilvános demókörnyezet. | bemutatható | Docker és CI kész (a CI a böngészős tesztet a Dockerben indított rendszeren futtatja). A `main` ág változása sikeres CI után automatikusan települ a nyilvános demókörnyezetbe, hiba esetén visszaáll az előző változatra (`deploy.yml`) |
| NF6 | Dokumentáltság: OpenAPI/Swagger, fejlesztői dokumentáció a repóban. | bemutatható | Swagger (`/api/docs`), a README indítási leírása |
| NF7 | Nemzetköziesítés: magyar és angol felület. | részben | a felület szövegei kétnyelvűek, nyelvváltó nincs a felületen |
| NF8 | Korlátok: demonstrációs rendszer, kizárólag mesterséges adattal, nem orvostechnikai eszköz. | bemutatható | a belépőoldalon és a README-ben kiírva, a demóadat mesterséges |
| NF9 | Szabványos adatcsere és kiértékelés: a mérések és a kérdőívek FHIR R4 formában is kiadhatók (Observation LOINC- és UCUM-kóddal, Questionnaire, QuestionnaireResponse). Egy klinikai ajánláson alapuló szabály CQL-ben, meglévő motorral kiértékelhető. | bemutatható | a LOINC- és UCUM-kódok a törzsadatban (`test_measurements.py`). A CQL-próba kész, független kézi számítással ellenőrizve (lásd a 3.5. alfejezetet). A FHIR-kiadás kész (`test_fhir.py`). A CQL-motor külön konténerben fut, a backend egy végpontja hívja, és az eredményét saját számítással veti össze (`test_nice.py`, `test_nice_api.py`, `test_cql_client.py`). Az eredményt az orvosi adatlap tájékoztató panelje mutatja, nem tárolódik, és nem hat a státuszra (böngészős teszt `k2_nice.spec.ts`) |

# B. melléklet: Képernyőképek {-}

A képek a futó alkalmazásról készültek, frissen betöltött, mesterséges
demóadatokkal. Először a beteg, utána az orvos, végül az adminisztrátor
felületét mutatom be, a melléklet végén a Tidepool egy képernyőképe áll.

A belépőoldalon (@abra:kep_belepes) e-mail-címmel és jelszóval lehet
belépni. A bemutató fiókok közül egyre kattintva a felület kitölti az
e-mail-címet. Az oldal alján a demonstrációs jellegre figyelmeztető szöveg áll.

![A belépőoldal](images/kepernyo_01_belepes.png){#abra:kep_belepes}

A beteg belépés után a mai teendőit látja (@abra:kep_teendok), előírásonként
egy kártyát a gyakorisággal, a határidővel és az állapottal (esedékes, kész).
Az elmaradt, de még pótolható mérést a kártya külön jelzi, a Pótlás gombbal
rögzíthető. A felső sáv a napi teendők teljesítését mutatja.

![A beteg kezdőoldala az esedékes teendőkkel](images/kepernyo_02_beteg_teendok.png){#abra:kep_teendok}

Előírás nélküli mérésnél a beteg előbb a méréstípust választja ki
(@abra:kep_meres). A vérnyomás két értéke egy mérésben rögzül. A képen
elgépelt szisztolés érték látszik. A szerver elutasítja, a hibaüzenet a mező
alatt jelenik meg, a beírt érték pedig megmarad, hogy javítható legyen. A
mérés ideje alapból az aktuális időpont, a Másik időpont gombbal korábbi is
megadható.

![Vérnyomásmérés rögzítése, a tartományon kívüli érték hibaüzenetével](images/kepernyo_03_meres_rogzites.png){#abra:kep_meres}

Az Előzményeim oldalon (@abra:kep_elozmenyek) a beteg a legutóbbi értékeit
és a méréseit grafikonon látja 14, 30 vagy 90 napra, és táblázatnézetre is
válthat. A vérnyomás két vonal, a felső a szisztolés, az alsó a diasztolés
érték. A grafikon értékelés nélkül mutatja a méréseket,
ahogy az oldal felirata is jelzi.

![A beteg előzményei a vérnyomás grafikonjával](images/kepernyo_04_beteg_elozmenyek.png){#abra:kep_elozmenyek}

A kirendelt kérdőív saját oldalon nyílik meg (@abra:kep_kerdoiv). A skálás
kérdéseknél a skála két végének felirata segít, az egyválasztós kérdés
lehetőségei gombként jelennek meg. A Beküldés gomb akkor aktív, ha minden
kérdésre van válasz. A pontszámot és a sávot a beteg nem látja.

![Kérdőív kitöltése a beküldés előtt](images/kepernyo_05_kerdoiv_kitoltes.png){#abra:kep_kerdoiv}

A beteg adatlapjának Áttekintés fülén felül a nyitott riasztások állnak
(@abra:kep_adatlap). A riasztás kártyája megmutatja, melyik szabály melyik
verziója jelzett, mi volt a feltétel, és mely mérések váltották ki. Alatta az
életút lépései látszanak, innen lehet a riasztást felelőshöz rendelni vagy
lezárni. Jobb oldalon a teendők teljesítése és a követési terv áll, ahol új
előírás vehető fel, a meglévő pedig módosítható vagy visszavonható.

![A beteg adatlapja, Áttekintés fül](images/kepernyo_07_adatlap_attekintes.png){#abra:kep_adatlap}

Ugyanezen a fülön lejjebb a NICE-panel és a mérések grafikonjai következnek
(@abra:kep_nice). A panel a Kiértékelés gombra kiszámolja az otthoni
vérnyomásátlagot a CQL-motorral és a saját számítással is, és kiírja, hogy a
kettő egyezik-e. Az eredmény nem tárolódik, a státuszt és a riasztásokat nem
változtatja. A grafikonon a szabályok határai szaggatott vonalként, a
riasztást kiváltó mérések bekarikázva jelennek meg.

![A NICE-panel kiértékelés után és a vérnyomás grafikonja a határvonalakkal](images/kepernyo_08_adatlap_nice_grafikon.png){#abra:kep_nice width=85%}

A Riasztások oldal (@abra:kep_riasztasok) az orvos összes betegének nyitott
riasztásait mutatja egy listában, elöl a súlyosabbal, állapot szerint
szűrhetően. A sor a beteget, a szabályt és a verzióját, a kiváltó értéket, az
állapotot, a keletkezés idejét és a felelőst tartalmazza. A sorra kattintva a
beteg adatlapja nyílik meg.

![A Riasztások oldal](images/kepernyo_09_riasztasok.png){#abra:kep_riasztasok}

A Kérdőívek menüpontból nyíló szerkesztőben (@abra:kep_kerdoivszerk) az orvos
a kérdések típusát (skála, egy válasz, több válasz), szövegét és pontozását
állítja be. Skálás kérdésnél meg kell adni, melyik vég jelenti a jobb
állapotot, a pontokat a felület ebből számolja. Jobb oldalon a három rögzített
sáv két határa állítható, alatta a verziók listája áll. Változtatás nélkül a
mentés nem lehetséges.

![A kérdőívszerkesztő a Közérzet kérdőívvel](images/kepernyo_12_kerdoivszerkeszto.png){#abra:kep_kerdoivszerk}

Az adminisztrátor egyetlen oldalt lát, három füllel (@abra:kep_admin). A
Felhasználók fülön fiókot hoz létre, szerkeszt és tilt le, az Összerendelések
fülön az orvosokat és a betegeket rendeli egymáshoz, a Méréstípusok fülön a
rögzíthető tartományokat állítja be. Mérést, kitöltést és riasztást ez a felület nem mutat.

![Az adminisztrátor Felhasználók füle](images/kepernyo_13_admin_felhasznalok.png){#abra:kep_admin}

A Tidepool webes felületén (saját kipróbálás, lásd az 1.2.2. szakaszt) a
céltartományt a beteg a profiljában állítja be (@abra:tidepool). Az alsó és a
felső határt ő adja meg, a mintagrafikon pedig szemlélteti, hogyan jelenik meg
a sáv.

![A Tidepool céltartomány-beállítása a beteg profiljában (saját kipróbálás, 2026. október 15.)](docs/files/kepek/tidepool/tidepool_celtartomany_abra.png){#abra:tidepool}

# C. melléklet: Fontosabb kódrészletek {-}

Ez a melléklet hat helyet mutat be a backendből, ahol a működési szabályok
kóddá válnak. A szabályok tartalmát a 3. fejezet írja le, itt csak azt
mutatom meg, hogyan valósulnak meg, és mire kellett közben figyelni. A
részletek szó szerint a kódból származnak. Ahol rövidítettem, a kihagyott
részt `# …` jelzi. Így maradt ki a legtöbb dokumentációs szöveg (docstring)
és néhány mechanikus mezőfelsorolás. Több részlet csak a függvény törzsét
vagy annak egy ágát mutatja, a fejléc és a docstring nélkül, ezeknél a
behúzást egységesen csökkentettem.

**Riasztás nyitása és deduplikáció**

A szabálymotor minden szabálytípusnál ugyanazon a függvényen keresztül nyit
riasztást (`backend/app/services/rules.py`, `_raise_alert`). Ez dönti el, hogy
új riasztás keletkezik, vagy a meglévő nyitott riasztás kap „ismételt
aktiválódás" eseményt. A szabályt a 3.3. alfejezet
írja le. Alább a függvény törzse.

```python
alert = open_alert(db, patient_id, rule.id, for_update=True)
if alert is None:
    alert = Alert(
        # …
    )
    db.add(alert)
    db.flush()
    event_type = AlertEventType.CREATED
    # …
    queue_alert_email(db, alert, now)
else:
    if SEVERITY_RANK[version.severity] > SEVERITY_RANK[alert.severity]:
        alert.severity = version.severity
    event_type = AlertEventType.RE_TRIGGERED
db.add(
    AlertEvent(
        alert_id=alert.id,
        event_type=event_type,
        rule_version_id=version.id,
        trigger_data_ids=trigger_ids,
        created_at=now,
    )
)
return alert
```

Új riasztásnál a `queue_alert_email` ugyanebben a tranzakcióban állítja
sorba az orvosoknak szóló levelet (lásd a 2.6.3. szakaszt). Az esemény
mindkét ágon tárolja az alkalmazott szabályverziót és a kiváltó
adatok azonosítóit, a felület ebből írja ki a magyarázatot. A súlyosság csak
felfelé változik. Ha az orvos egy időszakra olyan szabályt állított be,
amely súlyosan jelzett, akkor azt az állapotot súlyosnak ítélte, és ez akkor
is így marad, ha később enyhébb szabályt vesz fel. Ha egy új szabályverzió
visszavehetné egy nyitott riasztás súlyosságát, az utólag átírná a régi
jelzés jelentését, ezt kritikus hibának tartanám.

Az `open_alert` a beteg és a szabály nem lezárt riasztását keresi, és
`for_update=True` mellett sorzárral (`SELECT … FOR UPDATE`) olvassa. Ha egy
orvos közben épp lezárja a riasztást, a kiértékelés megvárja a lezárást. A
PostgreSQL ekkor a friss soron újraellenőrzi a feltételt, a lezárt riasztás
kiesik, és új riasztás nyílik, nem a lezártba kerül esemény. A
deduplikációt az adatbázis is őrzi, egy részleges egyedi index
(`uq_alerts_open_per_rule`) szerint egy beteg és szabály párosra legfeljebb
egy nem lezárt riasztás lehet. Ismert korlát, hogy ha két rögzítés egyszerre
váltaná ki ugyanazt a még nem létező riasztást, a nem létező sort a zár nem
védi, a második az indexbe ütközik, és a mérése is visszagördül. A javítás (a
beteg szabályainak zárolása a kiértékelés elején) még nem készült el.

**Az időablakos szabály és a javított mérések**

Az új mérés mentésekor az `evaluate_measurement` előbb a küszöbszabályokat,
majd az időablakos szabályokat értékeli ki. Ez utóbbi ága a következő
(`backend/app/services/rules.py`).

```python
for rule, version in _active_rules(db, measurement.patient_id, RuleType.WINDOW):
    params = WindowParams.model_validate(version.params)
    # Csak határsértő új mérés értékel: egy rendben lévő mérés nem nyithat
    # (lezárás után újra) riasztást a még ablakban lévő korábbi értékekből
    # …
    if not threshold_violations(params, measurement):
        continue
    violating = window_violations(db, params, measurement)
    if len(violating) >= params.count:
        trigger_ids = [str(m.id) for m in violating]
        touched.append(
            _raise_alert(db, rule, version, measurement.patient_id, trigger_ids, now)
        )
```

A korai `continue` a lezárás utáni viselkedés miatt kell. Ha az orvos lezárt
egy riasztást, egy rendben lévő mérés ne nyissa újra csak azért, mert az
ablakban még ott vannak a régi magas értékek. Az ablakot a
`window_violations` számolja. A beteg azonos típusú méréseit veszi az új mérés
idejéig, `window_days` nappal visszamenőleg, mindkét szélét beleértve. A
riasztás kiváltói az ablak összes határsértő mérése, nem csak az utolsó. A
kód dokumentációja egy ismert korlátot is rögzít. A visszadátumozott mérés
csak a saját időpontjáig látja az ablakot, a nála később mért értékeket nem.

A javított mérés új sor, amely az eredetire hivatkozik
(`corrected_from`), az eredeti pedig megmarad. Hogy melyik mérés érvényes, azt
egyetlen közös feltétel dönti el (`backend/app/models/measurement.py`).

```python
def not_superseded() -> ColumnElement[bool]:
    # …
    correction = aliased(Measurement)
    return ~exists().where(correction.corrected_from == Measurement.id)
```

Érvényes az a mérés, amelyre nem hivatkozik javítás, így a javítási láncból
mindig csak az utolsó elem marad. Ezt a feltételt használja az időablak, a
frissesség, a Kezelve státusz megerősítő adatának vizsgálata, a FHIR-kiadás
és a NICE-kiértékelés.
Az előzménylista és a régi riasztásesemények magyarázata szándékosan nem
használja, mert ott az eredeti értéknek is látszania kell.

**A legutóbbi lezárt alkalom a státuszhoz**

A státusz számított érték (lásd a 3.1.
alfejezetet). Az Adathiányhoz a rendszernek előírásonként a legutóbbi lezárt
alkalmat kell ismernie (`backend/app/services/status.py`,
`latest_closed_occurrences_by_patient`, itt egy betegre egyszerűsítve, a
letiltott időszakot kizáró feltétel nélkül).

```python
today = now.astimezone(settings.tz).date()
latest = db.scalars(
    select(AssignmentOccurrence)
    .join(Assignment, AssignmentOccurrence.assignment_id == Assignment.id)
    .outerjoin(Assignment.template)
    .where(
        Assignment.patient_id == patient_id,
        *valid_on(today),
        or_(
            Assignment.target_kind == AssignmentTarget.MEASUREMENT,
            QuestionnaireTemplate.is_active.is_(True),
        ),
        or_(
            AssignmentOccurrence.status != OccurrenceStatus.DUE,
            AssignmentOccurrence.due_at < now,
        ),
    )
    # PostgreSQL DISTINCT ON: előírásonként a legkésőbbi határidejű sor.
    .ext(distinct_on(AssignmentOccurrence.assignment_id))
    .order_by(AssignmentOccurrence.assignment_id, AssignmentOccurrence.due_at.desc())
).all()
return sorted(latest, key=lambda o: (o.due_at, o.id))
```

„Lezárt" itt nemcsak a teljesített és az elmulasztott alkalom, hanem az is,
amelyik még esedékes, de a határideje lejárt. Ezért vált a státusz már a
határidőnél Adathiányra, akkor is, ha a mérés még pótolható. Az inaktív
kérdőívre szóló előírás kimarad, mert arra a háttérfolyamat nem nyit
alkalmat, így a beteg sem teljesíthetné. A `DISTINCT ON` egy lekérdezésben
adja vissza előírásonként a legkésőbbi sort. A PostgreSQL adott volt, a
rendszer máshol is a saját lehetőségeire épít, ezért itt is a rövidebb,
PostgreSQL-specifikus megoldást választottam. Adatbázisváltás esetén ezt a
lekérdezést szabványos ablakfüggvényre kellene átírni.

Ha a legutóbbi lejárt időszaknak még nincs tárolt sora (például mert a
háttérfolyamat még nem járt ott), a `lapsed_without_row` függvény pótolja. Az
alkalom ilyenkor nem teljesülhetett, mert a teljesítés mindig sort hoz létre.
Így a státusz nem függ attól, hogy a háttérfolyamat mikor futott, és maga sem
ír semmit.

**Alkalmak nyitása ismételhetően**

A háttérfolyamat óránként nyitja a soron következő alkalmakat (lásd a 2.6.3.
szakaszt), de a beteg mérése is megnyithatja a saját időszakának
alkalmát, ha az még nincs meg. A kettő ugyanazt az alkalmat egyszerre is
létrehozhatná. A beszúrás ezért így néz ki
(`backend/app/services/occurrences.py`, `_insert`).

```python
def _insert(
    db: Session, assignment: Assignment, period: Period, version_id: uuid.UUID | None
) -> bool:
    # …
    inserted = db.scalar(
        insert(AssignmentOccurrence)
        .values(
            id=uuid.uuid4(),
            assignment_id=assignment.id,
            period_start=period.start,
            due_at=period.due_at,
            status=OccurrenceStatus.DUE,
            questionnaire_version_id=version_id,
        )
        .on_conflict_do_nothing(index_elements=["assignment_id", "due_at"])
        .returning(AssignmentOccurrence.id)
    )
    return inserted is not None
```

Az `(assignment_id, due_at)` páros egyedi. Sima beszúrásnál a második fél
ütközési hibát kapna, és vele a teljes mentés, a mérés is elveszne. Így a
dupla csendben kimarad, és mindkét fél ugyanazt a sort olvassa vissza. Az
ismételhetőséget tehát egy adatbázis-megkötés garantálja, nem a kód
óvatossága. Hogy a sor most jött-e létre, a `RETURNING` mondja meg. Az
SQLAlchemy ennél a hívásnál a módosított sorok számára 0-t adott, ezért arra
nem lehetett építeni. Kérdőívnél a `version_id` az alkalom létrejöttekor
aktuális kérdőívverzió, a beteg ezt tölti ki, akkor is, ha közben új verzió
készült.

**Új kérdőívverzió mentése zárolással**

A kérdőív módosítása mindig új verziót hoz létre, a régit az adatbázis
triggere védi a módosítás és a törlés ellen
(`backend/app/services/questionnaires.py`, `add_version`).

```python
db.execute(
    select(QuestionnaireTemplate.id)
    .where(QuestionnaireTemplate.id == template.id)
    .with_for_update()
)
last = current_version(db, template.id, required=False)
last_no = last.version_no if last else 0
if base_version_no is not None and base_version_no != last_no:
    raise QuestionnaireError("stale_version", conflict=True, current_version_no=last_no)
version = QuestionnaireVersion(
    template_id=template.id,
    version_no=last_no + 1,
    # …
)
db.add(version)
db.flush()
return version
```

Két védelem van itt. A sablon sorának zárolása a verziószám olvasása előtt
történik, így két egyidejű mentés egymás után fut, és a második már az első
verzióját látja, a `(template_id, version_no)` egyediség nem sérülhet. A
`base_version_no` az a verzió, amelyből a szerkesztés indult. Ha közben valaki
más mentett, a mentés 409-es ütközés lesz, és az orvos nem írja felül tudtán
kívül a kollégája módosítását. A felület ekkor felajánlja a friss változat
betöltését. A szabályverziók mentése (`add_rule_version`) ugyanígy zárol. A
kihagyott rész a kérdéseket és a sávokat másolja a verzióba. A skálás
kérdések válasz → pont táblája ekkor készül el, a 3.4. alfejezetben
leírt képlettel.

**Jogosultsági szűrés**

Az egy betegre szóló kéréseknél a hozzáférés egy függvényen dől el
(`backend/app/services/access.py`, `can_access_patient`).

```python
def can_access_patient(db: Session, user: User, patient_id: uuid.UUID) -> bool:
    # …
    if not user.is_active:
        return False
    if user.role is UserRole.PATIENT:
        return user.patient_profile is not None and user.patient_profile.id == patient_id
    if user.role is UserRole.DOCTOR:
        return user.doctor_profile is not None and active_assignment_exists(
            db, user.doctor_profile.id, patient_id
        )
    return False
```

A beteg csak a sajátját éri el, az orvos csak azt a beteget, akivel éppen
érvényes összerendelése van, az admin pedig egyetlen beteg adatát sem. Az
utolsó `return False` miatt minden, ami nincs kifejezetten megengedve,
tiltott. Az összerendelés érvényességét az `active_assignment_exists`
minden hívásnál az adatbázisból kérdezi le (`valid_from` legfeljebb most,
`valid_to` üres vagy későbbi), ezért egy összerendelés megszüntetése vagy
létrejötte azonnal hat, nem csak a következő bejelentkezéskor. A végpontok a
`backend/app/api/deps.py` `ensure_patient_access` függvényén át hívják, a
kódban tíz végpontfájl 23 helyén, a riasztásműveleteknél a
riasztás betegére. Ez nem létező betegre is 403-at ad, így a válaszból nem
derül ki, létezik-e az azonosító. A hozzá tartozó teszteket a 4.4.
alfejezet mutatja be.

# D. melléklet: A NICE NG136 integrációs próba részletei {-}

**Az átvett ajánlás**

Az alap a brit NICE NG136 irányelve a felnőttkori magas vérnyomásról
[@nice-ng136]. Az ajánlások szövegét nem idézem, az alábbi táblázat saját
összefoglalóm arról, mit mondanak, és mit kezdek velük.

| Ajánlás | Saját összefoglaló | A PULSE-ban |
|-------|-----------------------------|-----------------------------|
| 1.2.7 | Otthoni méréssel a diagnózis megerősítésekor alkalmanként két mérés kell, legalább egy perc különbséggel, ülve, naponta kétszer (lehetőleg reggel és este), legalább 4, ideálisan 7 napig. Az első nap méréseit el kell hagyni, a többi átlaga számít. | Az első nap kizárása és az átlagolás megvalósítva (az előbbi paraméter). A legalább 4 nap egy paraméter (alapértéke 3 értékelhető nap az első nap után). A napi két alkalom, a két leolvasás, az egy perc és az ülő helyzet nincs ellenőrizve. |
| 1.2.8 | A diagnózishoz a rendelői mérés is kell, az otthoni átlag mellett. | A PULSE-ban nincs rendelői mérés, ezért a rendszer **nem diagnosztizál**. |
| 1.4.22 | A kezelés követésénél a szokásos ébrenléti időszakban mért otthoni átlagot kell a célhoz mérni. A számításra az 1.2.6 és az 1.2.7 ajánlásra utal. A cél 80 év alatt 135/85 Hgmm alatt, 80 éves kortól 145/85 Hgmm alatt. Törékeny vagy több betegséggel élő betegnél orvosi mérlegelés kell. | Ez a próba szabálya, a kezelés követéséhez számol átlagot, életkor szerinti céllal. |
| 1.4.15 | A kezelésre adott választ rendelői méréssel kell követni, az otthoni mérés használatát az 1.4.22 írja le. | Korlát, hogy a PULSE az otthoni adatot az orvos elé teszi, a rendelői mérést nem váltja ki. |

**A próba felépítése**

1. **Adat.** Egy mesterséges, 68 éves beteg négy napnyi otthoni mérése FHIR
   R4 formában (naponta két alkalom, alkalmanként két leolvasás, összesen 16
   vérnyomás-Observation) [@fhir-r4-observation]. A mérés LOINC-kódot kap
   (panel 85354-9, szisztolés 8480-6, diasztolés 8462-4) [@loinc-85354-9],
   az egység UCUM-kódot (`mm[Hg]`), az időpont helyi időeltolást (`+02:00`).
2. **Szabály.** A fenti logika CQL-ben (Clinical Quality Language)
   [@cql-spec]. A kétértelmű pontok paraméterek, így ugyanaz a szabály több
   beállítással is futtatható.
3. **Fordítás és futtatás.** A CQL-t egy fordítószolgáltatás ELM-re (a CQL
   gépi formájára, itt JSON-ban) fordítja [@cql-translation-service], a meglévő
   cql-execution motor futtatja [@cql-execution] a cql-exec-fhir adapterrel,
   amely a FHIR-adatot a motor elé teszi [@cql-exec-fhir]. Minden verzió
   rögzített (fordító 4.2.0, cql-execution 3.3.2, cql-exec-fhir 2.2.0, FHIR
   4.0.1, Node 24), a Docker-image-ek lenyomattal.
4. **Eredmény.** A motor nemcsak igen/nem választ ad, hanem minden adatot, ami
   a magyarázathoz kell, vagyis hogy melyik nap esett ki, mely mérések (azonosítóval)
   számítottak, mennyi az átlag, az életkor és a cél.

**Eredmény és ellenőrzés**

Az eredményt egy külön Python-szkript ellenőrzi, amely sem a CQL-t, sem a
motort nem használja, és pontos törtekkel számol. Ugyanazt az adatot hét
beállítással futtattam le. Az alapbeállítás mellett a többi egy-egy
kétértelmű pont vagy eset hatását mutatja.

| Beállítás | Mérésszám | Átlag | Cél | Teljesül? |
|-----------------------------|-------|---------|-------|-----------|
| alap | 12 | 135 / 84,42 | 135/85 | nem |
| az első nap nem esik ki | 16 | 138 / 86,625 | 135/85 | nem |
| elég, ha az egyik érték a cél alatt van | 12 | 135 / 84,42 | 135/85 | **igen** |
| kerekítés egészre az összevetés előtt | 12 | 135 / 84,42 | 135/85 | nem |
| legalább 4 értékelhető nap kell | 12 | 135 / 84,42 | 135/85 | nincs elég adat |
| a beteg 80 év feletti | 12 | 135 / 84,42 | 145/85 | **igen** |
| az első nap a kirendelés kezdőnapja | 16 | 138 / 86,625 | 135/85 | nem |

Mind a hét esetben egyezik az átlag, a mérésszám, a kiesett és a figyelembe
vett mérések azonosítója, az életkor, a cél és az eredmény. Az egyetlen
eltérés a számábrázolásé, a motor lebegőpontosan számol (84,41666…), a pontos
érték 1013/12.

**Amit a próba feltárt**

- **Ismétlődő értékek.** A CQL-ben egy lekérdezés eredménye alapértelmezésben
  ismétlődés nélküli. Egy korábbi szabályvázlatban ezért két azonos mérés
  (például kétszer 136) egynek számított volna, és hibás lett volna az átlag.
  A próba során derült ki. A javítás egy kulcsszó (`return all`), és a
  független számítással való egyezés igazolja.
- **Motorhiba.** A használt motorverzióban egy alapérték nélküli, meg nem
  adott paraméter nem üres értéket ad, ezért egy összehasonlítás hamisan
  „nem teljesül"-t adott. A kerülőút, hogy minden paraméternek van alapértéke.
- **Időzóna.** A „nap" a mérés tárolt időeltolása szerint számít. Ha a PULSE
  UTC-ben adná ki a méréseket, egy éjfél utáni mérés az előző napra csúszna,
  és tévesen első napként eshetne ki. Az exportnak ezért helyi eltolással
  kell írnia, ez is indokolja a rendszerszintű időzónát.

**Nyitott döntések**

A próbában a kétértelmű pontok alapértékei a háttérkutatás javaslatai, nem
végleges döntések.

A kétértelmű pontok és a próbában használt alapértékek a következők.

1. Az első mérési nap a kezelés követésénél is kiesik, bár az ajánlás 1.2.7
   pontja a diagnózisról szól.
2. Az „első nap" az első mérés napja, nem a kirendelés kezdőnapja.
3. Mindkét átlagnak a cél alatt kell lennie, nem elég az egyiknek.
4. Legalább 3 értékelhető nap kell (az első nappal együtt 4).
5. Az összevetés előtt nincs kerekítés.
6. Az életkor a sorozat utolsó napján számít.
7. Az átlag minden leolvasás egyszerű átlaga, nem az alkalmankénti két
   leolvasás átlagainak átlaga (teljes pároknál a kettő ugyanaz, hiányos
   párnál eltér).
8. A hiányos (például csak szisztolés) mérés kimarad, és külön listán
   látszik. Javított mérésből a PULSE csak az utolsó változatot adja ki, a
   felülírt mérés nem kerül a motorhoz.

Ha nincs elég adat, az eredmény „nincs elég adat", a PULSE paneljén „Nem
értékelhető". A kiértékelés eredménye nem tárolódik, és nem hat a státuszra,
így kedvező státuszt sem adhat.

**Korlátok**

A FHIR-csomagot hivatalos validátorral még nem ellenőriztem. A próba egyetlen
fordító- és motorverzióval futott. A próba óta a PULSE a saját adataiból is
kiad FHIR-csomagot, és a backend egy végpontja a külön konténerben futó
motorral értékelteti ki a beteg méréseit (lásd a 3.5. alfejezetet). Az
eredményt az orvos az adatlap Áttekintés fülén, tájékoztató panelen látja, a
státuszra és a riasztásokra nem hat. A saját adatbázis marad az elsődleges.

# E. melléklet: A követési terv FHIR R4 leképezése {-}

**Három szint, öt kérdés**

A leképezést három szinten végeztem. A protokollszint a betegtől független
leírás arról, mit kell mérni, milyen gyakran, és milyen logika értékeli ki
(PlanDefinition, a logika Library-ként). A betegszint az, amit ebből egy
betegre előírnak (CarePlan, előírásonként ServiceRequest
[@fhir-r4-servicerequest]). Az eredményszint a beérkező adat és a belőle
született jelzés (Observation [@fhir-r4-observation], QuestionnaireResponse
[@fhir-r4-questionnaireresponse]). Egy megfeleltetés teljes, ha mezőről
mezőre, azonos jelentéssel átvihető. Részleges, ha van megfelelője, de
információ vész el, vagy saját konvenció kell hozzá. Nincs, ha a másik
oldalon nincs megfelelője.

A legfontosabb megállapítás, hogy a PULSE-ban nincs protokollszintű követési
sablon. A szabály és az előírás is egy beteghez tartozik, a kérdőívsablon egy
kérdőívé, nem egy követési tervé, a CQL-könyvtár pedig fájlként él a
CQL-szolgáltatás mellett, az adatbázis nem tud róla. Ezért a protokollszint
jórészt hiányzik, a beteg- és az eredményszinten viszont szinte mindennek
van megfelelője, többnyire részleges. Az előírás, az alkalom, a mérés és a
kitöltés mind megvan, csak más szerkezetben.

A beilleszthetőséghez öt kérdésre kerestem választ (honnan származik a
protokoll, melyik változata érvényes, milyen adatot igényel, mit lehet benne
betegenként beállítani, és mit ad vissza). Hogy ezeknek hol a helyük a
FHIR-ben, és hol tart ma a PULSE, azt az alábbi táblázat mutatja.

| Kérdés | Helye a FHIR-ben | A PULSE-ban ma |
|------------|------------------------------|------------------------------|
| eredet | PlanDefinition.relatedArtifact (hivatkozás) | csak szövegben (a CQL-fájl fejléce és a dolgozat) |
| változat | PlanDefinition.version, Library.version | a CQL-könyvtár verziója, amelyet a CQL-szolgáltatás minden eredménnyel visszaad, és a szabályverzió sorszáma, a kettő nincs összekötve |
| bemenő adat | Library.dataRequirement | a méréstípus LOINC-kódja és a CQL lekérése |
| betegenkénti beállítás | a definíciója Library.parameter. Az értéke az `$apply` hívásban a specifikáció szövege szerint név szerint átadható, bár a művelet R4-es paraméterlistája ilyet külön nem nevesít [@fhir-r4-using-expressions]. A célérték a beteg Goal erőforrásában is [@fhir-r4-goal] | saját szabálynál a szabályverzió paraméterei. A CQL-paramétereket a backend minden betegnél azonos alapértékkel adja át, csak az időszak változik |
| kimenet | az `$apply` kimenete egy CarePlan, benne a feltételek szerint alkalmazandó tevékenységekkel [@fhir-r4-plandefinition-apply] | saját szabálynál a riasztás, a szabályverzióval és a kiváltó adatokkal. A CQL-eredmény a panelen látszik, nem tárolódik |

**Ahol a két modell eltér**

A PULSE több olyat tud, aminek a FHIR-ben nincs természetes helye. A
riasztás a keletkezéskori szabályverzióra hivatkozik. Verzióra hivatkozni a
FHIR-ben is lehet (canonical url és verzió), de betegre szabott szabálynak
nincs saját erőforrása, és a verzió módosíthatatlanságát a szabvány nem
biztosítja, az a rendszer dolga. A riasztásnak életútja, deduplikációja és eseménytörténete van.
Az alkalom késve is teljesíthető, pótlási idővel. A javított mérés új sor, az
eredeti megmarad, míg a FHIR a javítást a mérés amended vagy corrected
státuszával jelöli [@fhir-r4-observation-status]. Az adathiány önálló, sosem
kedvező állapot. Fordítva, a FHIR tud olyat, amit a PULSE nem, vagyis feltételes és
egymásra épülő tevékenységeket (condition, trigger, relatedAction, egymásba
ágyazott action), gazdagabb időzítést (napi több alkalom, napszak, a hét
napjai, ismétlésszám) [@fhir-r4-datatypes], protokollból példányosított
tervet, és tágabb tervkörnyezetet (cél, kezelt betegség, ellátócsoport).

**Az alkalom.** Az alkalomnak a FHIR-ben nincs saját eleme. Saját
konvencióként alkalmanként egy Task erőforrást rendelnék hozzá
[@fhir-r4-task]. Ennek tárgya (focus) az előírásnak megfelelő ServiceRequest,
az időszaka (restriction.period) az alkalom időszaka, a kimenete (output) a
teljesítő mérés vagy kitöltés. Ezt a szabvány nem írja elő, ez az én
választásom. A Task állapotai [@fhir-r4-task-status] az esedékes, a
teljesítve és az elmulasztva állapotot nagyjából lefedik (ready, completed,
cancelled), a késve teljesítve viszont elvész, completed lesz belőle, a
késés legfeljebb egy szabadon kódolt üzleti állapotban (businessStatus)
maradhatna meg. A pótlási határ (mérésnél az időszak vége után 48 óra) sem
fér el, mert a restriction.period egyetlen időszak. A kapcsolat is csak egy
irányban írható le. A mérés nem hivatkozhat a Task erőforrásra, mert az
Observation basedOn és partOf eleme ezt nem engedi.

**A riasztás.** A riasztásnak nincs egyetlen pontos FHIR-megfelelője, ezért
három részre bontottam. A tartalma (beteg, súlyosság, kiváltó adatok) a
DetectedIssue erőforráshoz áll a legközelebb [@fhir-r4-detectedissue], de a
szabvány ezt szűkebb célra szánja, egy tervezett vagy folyamatban lévő
klinikai tevékenység problémájára, például gyógyszer-kölcsönhatásra. Egy
mérési eltérés ennek tág olvasata. Az elmaradt adatküldés sem illik bele
egyértelműen. A szabvány a technikai jellegű problémákat (például a hiányos
adatot) az OperationOutcome erőforráshoz utalja, és értelmezés kérdése, hogy
egy elmaradt otthoni mérés ide vagy a klinikai tevékenység problémái közé
tartozik. Az életút (felelős, állapot,
események) Task erőforrással és eseményenként egy Provenance erőforrással
[@fhir-r4-provenance] írható le. A DetectedIssue saját státusza
eredményállapot, nem munkafolyamat. A beteg összesített státuszához a Flag
erőforrás illik [@fhir-r4-flag], amely a beteg rekordjának tömör, figyelmeztető
kiemelése. Egy-egy riasztásra viszont nem, mert a Flag nem egy adott
személynek szóló jelzés. Mivel a riasztás jelentését csak több erőforrás
együtt, saját kiegészítésekkel adná vissza, a riasztás belső entitás maradt.

**Napi több alkalom.** A NICE napi kétszeri mérése FHIR-ben egy Timing-értékkel
leírható (naponta kétszer, hét napig), a PULSE-ban viszont ma nem írható elő, mert
egy időszakhoz egy alkalom tartozik, és ugyanarra a célra egyszerre egy
érvényes előírás lehet. Ez a rendszer korlátja, a továbbfejlesztési
lehetőségek között szerepel.

**Mit jelentene a megvalósítás**

A tervből három irányban lehetne továbblépni, egyik sem vállalás, csak
lehetséges továbbfejlesztés. A legkisebb a csak kiadás. A
meglévő FHIR-csomag mellé CarePlan, előírásonként ServiceRequest,
alkalmanként Task, a riasztásokból DetectedIssue, az orvosi visszajelzésből
Communication kerülne, az adatmodell változtatása nélkül. A második egy
statikus protokoll, vagyis a PlanDefinition és a Library leírása a repóban, egy új
protokolltábla (url, verzió, forrás), amelyre az előírás és a szabályverzió
hivatkozik, és egy szolgáltatás, amely a protokollból betegre előírást és
szabályt hoz létre. Ehhez már adatbázis-migráció kell. A harmadik a
szabványos `$apply` művelet, amely a PlanDefinition-ből CarePlan-t állít elő.
Ehhez egy FHIR-szerver és a művelet megvalósítása kellene, ezért a dolgozat
keretén kívül esik.

# F. melléklet: A tesztelés és a kiértékelés részletei {-}

**A tesztek száma**

A táblázat a tesztfüggvényeket számolja területenként, a 2026. december 10-i kódállapot (e586504) fájljai alapján. A paraméterezett tesztek (például egy határeset több értékkel) futáskor több
esetként jelennek meg, ezért a lefuttatott esetek száma ennél nagyobb.

| Szint | Terület | Fájlok | Tesztfüggvény |
|------------|------------------------------|------------------------------|------:|
| pytest | hitelesítés, jogosultság, felhasználók, admin, hibás kérés | `test_security`, `test_auth_api`, `test_access`, `test_users`, `test_health`, `test_admin_api`, `test_admin_users_api`, `test_validation_errors` | 75 |
| pytest | ugyanez, két független tesztkészlet (lásd a 6.3. alfejezetet) | `tests/independent_*/` | 219 |
| pytest | mérés és mérésjavítás | `test_measurements`, `test_measurement_correction` | 29 |
| pytest | szabálymotor (négy típus, verziók, szabály-API) | `test_rules`, `test_rule_types`, `test_rules_api` | 61 |
| pytest | riasztás-életút | `test_alert_lifecycle`, `test_alerts_api` | 45 |
| pytest | e-mail-kézbesítés, megjegyzés | `test_deliveries`, `test_notes_api` | 42 |
| pytest | kérdőív, pontozás, szerkesztő | `test_questionnaires`, `test_questionnaire_api`, `test_questionnaire_editor_api` | 54 |
| pytest | követési terv, alkalmak, státusz, teendők, háttérfolyamat, letiltott beteg | `test_occurrences`, `test_plan_changes`, `test_plans_api`, `test_status`, `test_tasks`, `test_worker`, `test_disabled_patient` | 197 |
| pytest | beteg- és orvosi lekérdezések | `test_patient_api`, `test_patient_list_queries`, `test_alert_list_queries` | 31 |
| pytest | FHIR-kiadás, NICE-kiértékelés, CQL-kliens | `test_fhir`, `test_nice`, `test_nice_api`, `test_cql_client` | 78 |
| pytest | demóadat, a 3. fejezet dátumozott példái | `test_seed`, `test_dated_examples` | 29 |
| pytest | a kiértékelés regressziós tesztje | `test_evaluation` | 21 |
| pytest | **összesen** | | **881** |
| `node --test` | CQL-szolgáltatás | `integration/` | 38 |
| Playwright | böngészős folyamatok | `e2e/tests/`, hat fájl | 34 |

**A jogosultság tesztjei**

A jogosultsági teszteket három csoportba soroltam. A számok
tesztfüggvényeket jelentenek, a paraméterezett tesztek futáskor ennél több
esetet adnak.

| Csoport | Fájlok | Tesztfüggvény | Mit bizonyít |
|------------------|-------------------|------|--------------------------|
| alapok | `test_security.py`, `test_auth_api.py`, `test_access.py` | 7 + 11 + 13 | a hash sózott és ellenőrizhető, a token lejár és nem hamisítható, a belépés minden hibára ugyanazt adja, a letiltott fiók kizárt. A beteg csak a sajátját, az orvos csak a hozzárendeltjét éri el, az admin semmit. Az összerendelés lezárása és létrejötte azonnal hat, az átfedő összerendelést az adatbázis elutasítja |
| végpontok | 14 tesztfájl (pl. `test_patient_api.py`, `test_alerts_api.py`, `test_rules_api.py`, `test_plans_api.py`, `test_notes_api.py`, `test_admin_users_api.py`) | 49 | idegen orvos, idegen beteg és admin 403-at kap az adott végponton, a nem létező azonosító is 403, az összerendelés lezárása a végpontokon is azonnal hat |
| független | két külön mappa (`tests/independent_*/`) | 145 + 74 | a hitelesítés és a hozzáférés követelményeiből, a meglévő tesztek ismerete nélkül írt tesztek |

**A bemenet ellenőrzése**

A kérdőívszerkesztő szövegmezőinél (név, kérdés, válaszfelirat, a skála
végfeliratai) szigorúbb a szabály. A szöveg nem tartalmazhat vezérlőkaraktert
(például NUL-t, sortörést vagy tabulátort), és nem állhat csak láthatatlan
karakterből, mert a beteg üres kérdést látna. A pontszámokat és a skála
határait szigorú egészként fogadja el, a `true`, az `"5"` vagy az `5.5`
érték is 422-t kap. A szerkesztőben csak az 1-től 5-ig és az 1-től 10-ig
tartó skála választható.

**A szabálymódosítás dátumozott példája**

A 3.3. alfejezet példája (a szabály szigorítása, ismételt aktiválódás az új
verzió szerint, majd a kiváltó mérés javítása).

| Időpont | Esemény | Eseménytörténet |
|-------|--------------------------|------------------------------|
| szept. 16. | Harmadik 140 feletti mérés (m1, m2, m3) | *keletkezett* · 2. verzió (>140, 3× 7 napon belül, közepes) · m1, m2, m3 |
| szept. 19. | Az orvos szigorít, 3. verzió (>135, 3× 7 napon belül, súlyos) | *szabály módosult* · a riasztás 2. verzió szerinti jelentése nem változik |
| szept. 20. | m4 = 138/88, a 2. verzió szerint rendben, a 3. szerint nem | *ismételt aktiválódás* · 3. verzió · m2, m3, m4 · közepes → súlyos |
| szept. 21. | A beteg javítja az m3-at (151 helyett 131) | *kiváltó adat javítva* · a feltétel már nem teljesül |
| szept. 21. | A riasztás nem záródik le magától | Az orvos zárja le indoklással → Kezelve |

**A kérdőív-pontozás számpéldája**

A 3.4. alfejezet képlete szerint, a demókérdőív sávjaival.

| Kérdés | Skála | Válasz | Pont |
|-----------|---------------------------|-------|----------------|
| Hogyan aludt? | 1 = nagyon rosszul … 5 = nagyon jól (a nagyobb a jobb) | 4 | 1 |
| Mennyire fáradt? | 1 = egyáltalán nem … 5 = nagyon (a kisebb a jobb) | 4 | 3 |
| Tapasztalt-e szédülést? | Nem / Ritkán / Naponta: 0 / 2 / 5 pont | Ritkán | 2 |
| | | **Összesen** | **6** → figyelmeztető sáv (6–10) |

**A dátumozott példák tesztjei**

A három eltérésnek közös oka volt. A két javított tételnél a határidő és a
pótlási idő vége között a státusz a dolgozat szerint Adathiány, a kódban
viszont Rendben vagy Kezelve volt. Itt a kódot igazítottam a dolgozathoz. A
megmaradt eltérés szóhasználati. Az alkalom-táblázat 3. sora a határidő után
„elmulasztva" állapotot ír, a kódban viszont ez az alkalom a pótlási idő
végéig esedékes, és csak utána lesz végleg elmulasztott. A státusz ilyenkor
már a dolgozat szerint Adathiány. Ezt ismert szóhasználati eltérésként hagytam
meg, a tesztben `xfail` jelöli.

**Ismert hibák és korlátok**

A tesztek és az átnézések nem szüntettek meg minden eltérést. Az alábbiak a
mai állapotban is fennállnak. Ezek a leadott állapot ismert korlátai.

| Terület | Jelenség |
|--------------|-----------------------------------------------------------|
| Követési terv | Ha az orvos egy ma véget érő előírást a mai határidő után vesz fel, a beteg azonnal Adathiányt kap, mert az előírás egyetlen alkalma már lejárt. |
| Követési terv | Ha az orvos módosításkor korábbra hozza a határidőt, és az új határidő aznap már elmúlt, a beteg azonnal Adathiányt kap, akkor is, ha a régi határidőhöz képest nem késett. |
| Státusz | Egy lejárt előírás el nem végzett utolsó alkalma éjfélkor kikerül a státuszból, innentől a 7 napos frissesség dönt, így a beteg az elmaradt alkalom ellenére Rendben lehet, pedig az alkalom még pótolható. |
| Felület | A még pótolható alkalmat a felület „Elmulasztott alkalom" felirattal mutatja, holott a rendszerben az elmulasztott a végleges állapot. |
| Kérdőívszerkesztő | Nem figyelmeztet nem mentett módosításra, más oldalra lépve vagy a lapot bezárva a módosítás elvész. A mentés visszajelzése a további szerkesztés közben is látszik. Az azonos feliratú válaszok tiltása másképp kódolt vagy láthatatlan karakterekkel megkerülhető. |
| API | A nem létező erőforrásra adott válasz nem egységes, a betegnél, a riasztásnál és a szabálynál 403, az előírásnál és a kérdőívnél 404. Idegen adatot ez nem fed fel, mert az előírást a rendszer csak a beteghez való hozzáférés ellenőrzése után keresi meg. |
| Letiltott beteg | Ha a beteg abban az időszakban van letiltva, amikor egy elmaradt alkalma a pótlási idő végén elmulasztottra zárul, az alkalom lezárul, de elmaradt adat riasztás belőle nem keletkezik, a visszaengedélyezés után sem. |
| Demóadat | Legkésőbb a betöltés utáni napon 10:01-től a demóbetegek aznapi mérése hiányzik, ezért a Rendben beteg is Adathiányra vált. Bemutató előtt az adatokat újra kell tölteni. |

Két további hiányosságról tudok. A szerkesztőn kívüli szabad szöveges mezők
még nem szűrik a NUL karaktert. Az alkalmazásszerver (uvicorn) naplójában a
kérés címével együtt a beteg azonosítója is megjelenik.

**A teljesítménymérés részletei.** Az 5.3. alfejezet méréséhez tartozó
grafikon és a mérésszám szerinti táblázat (medián, ezredmásodpercben, a
fejlécben a beteg méréseinek száma).

![A beteglista és a riasztáslista medián válaszideje a betegek számának függvényében](docs/kiertekeles/abrak/valaszido_betegszam.png){#abra:valaszido width=75%}

| Művelet | 100 | 1000 | 10 000 | 100 000 |
|----------------------------------|:----:|:----:|:----:|:----:|
| beteg adatlapjának fejléce | 26,4 | 26,4 | 29,0 | 54,6 |
| mérési előzmény (grafikon) | 14,4 | 29,1 | 29,1 | 33,4 |
| mérés rögzítése, rendben lévő érték | 24,5 | 24,2 | 25,0 | 23,9 |
| mérés rögzítése, új riasztással | 33,7 | 35,8 | 36,5 | 40,8 |
| a határsértő mérés kiértékelése | 22,3 | 22,0 | 22,3 | 26,4 |

**A felhasználói kipróbálás értékelései.** Az állítások értékelése (1 = egyáltalán nem értek egyet, 5 = teljesen
egyetértek).

| Állítás | R1 | R2 | R3 | R4 | R5 | Átlag |
|------------------------------------------------|:--:|:--:|:--:|:--:|:--:|:-----:|
| Könnyű volt eligazodni a felületen. | 5 | 5 | 4 | 4 | 4 | 4,4 |
| Belépés után egyértelmű volt, mi a mai teendőm. | 5 | 4 | 5 | 4 | 2 | 4,0 |
| A mérés rögzítése egyszerű volt. | 5 | 5 | 5 | 4 | 5 | 4,8 |
| A jelzések és a státuszok érthetőek voltak. | 4 | 3 | 4 | 4 | 5 | 4,0 |
| Értettem, miért jelzett a rendszer az orvosi nézetben. | 5 | 5 | 3 | 3 | 3 | 3,8 |
| Szívesen használnék ilyen rendszert, ha szükségem lenne rá. | 5 | 5 | 4 | 5 | 4 | 4,6 |

# G. melléklet: Verziók, konténerek és futtatás {-}

**Felhasznált technológiák**

| Terület | Eszköz | Verzió |
|-----------|---------------------------------|-------------|
| Felület | React | 19.3.0 |
| | TypeScript | 6.0.3 |
| | Vite | 8.3.2 |
| | Mantine | 9.6.3 |
| | TanStack React Query | 5.104.0 |
| | React Router | 7.18.4 |
| | i18next | 26.4.2 |
| Backend | Python | 3.12 |
| | FastAPI (uvicorn szerverrel) | 0.142.2 (0.54.0) |
| | Pydantic | 2.13.5 |
| | SQLAlchemy | 2.1.1 |
| | Alembic | 1.20.0 |
| | psycopg | 3.3.6 |
| | PyJWT, pwdlib (Argon2) | 2.15.1, 0.3.1 |
| Adatbázis | PostgreSQL | 17 |
| CQL-szolgáltatás | Node.js | 24.21.0 |
| | cql-execution, cql-exec-fhir | 3.3.2, 2.2.0 |
| Tesztelés, kódminőség | pytest | 9.1.1 |
| | Playwright | 1.64.1 |
| | ruff | 0.16.10 |
| | ESLint, Prettier | |
| Futtatás | Docker Compose, GitHub Actions | |

**A konténerek**

| Szolgáltatás | Image | Indítóparancs | Mikor indul | Állapotellenőrzés |
|-----------|-----------------|-------------------|-------------|---------------|
| `db` | `postgres:17` | az image saját parancsa | elsőként | `pg_isready` |
| `api` | `backend/Dockerfile` (`python:3.12-slim`) | migrációk, majd `uvicorn` | ha a `db` egészséges | `/api/health` |
| `worker` | ugyanaz, mint az `api`-é | `python -m app.worker` | ha az `api` egészséges | nincs |
| `cql` | `integration/Dockerfile`, `szolgaltatas` cél (`node:24.21.0-alpine3.24`) | `node szolgaltatas.mjs` | önállóan | `/health` |
| `mailpit` | `axllent/mailpit:v1.33.1` | az image saját parancsa | önállóan | az image saját ellenőrzése |
| `frontend` | `frontend/Dockerfile` (`node:24-alpine`, majd `nginx:alpine`) | nginx | az `api` után | nincs |

A Dockerfile-ok előbb csak a függőségek listáját másolják be
(`pyproject.toml` és `uv.lock`, illetve `package.json` és
`package-lock.json`), telepítik a zárolt verziókat, és csak utána a kódot,
így ha csak a kód változik, a függőségek rétege a gyorsítótárból jön. A
backend image-be a uv a hivatalos uv-image-ből kerül, és a fejlesztői
csomagok (pytest, ruff) nélkül települ. A felület kétlépcsős, az első image a
Node-dal lefordítja a kódot, a második már csak a statikus fájlokat és az
nginxet tartalmazza. A CQL-szolgáltatás image-ében az előre lefordított ELM és
a szolgáltatás kódja van. A folyamat nem rendszergazdaként, hanem a `node`
felhasználóval fut, és ha hibával kilép, a Docker újraindítja.

**Telepítés**

A kipróbáláshoz csak Docker kell (Windowson a Docker Desktop). A dolgozat a
`main` ág `m4` címkével jelölt állapotát írja le. A letöltés és az indítás
parancsai a következők (a demófiókokat a repó README-je sorolja fel). A
dolgozathoz csatolt zip kicsomagolása után a klónozás kihagyható, a többi
parancs ugyanaz.

```bash
git clone --branch m4 https://github.com/szombatikoni/pulse.git
cd pulse
docker compose up --build -d          # az image-ek építése és indítás
docker compose exec api python -m seed  # mesterséges demóadatok
```

Ezután a felület a `http://localhost:8080`, az API-leírás a
`http://localhost:8000/api/docs`, a Mailpit postafiókja a
`http://localhost:8025` címen érhető el. A `docker compose down`
leállít, a `docker compose down -v` az adatbázist is törli. A jelszavak és az
aláírókulcs alapértékei csak helyi használatra valók, eltérő értékhez a
`.env.example` fájlt kell `.env` néven lemásolni és átírni.

**A tesztek futtatása**

A backend tesztjei a `backend/` mappából futnak (`uv run pytest`), egy
elérhető PostgreSQL-adatbázissal. A CQL-szolgáltatás tesztjei az
`integration/` mappából (`npm ci`, majd `npm run teszt`). A böngészős
tesztekhez előbb el kell indítani a rendszert és betölteni a demóadatot
(`docker compose up --build -d`, majd `docker compose exec api python -m
seed`), utána az `e2e/` mappából `npm ci`, `npx playwright install
chromium`, majd `npx playwright test`.

A GitHub Actions minden, a `develop` vagy a `main` ágra kerülő változtatásnál
mindhármat lefuttatja (a 4.3.3. szakaszban leírt négy ellenőrzés
részeként), a böngészős tesztek előtt a láncpróbával. Hiba esetén a
képernyőképek letölthetők, a konténerek naplója a futás kimenetében
olvasható.
