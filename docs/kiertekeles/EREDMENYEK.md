# Kiértékelés: eredmények

> **Figyelmeztetés.** A PULSE demonstrációs rendszer, kizárólag mesterséges adatokkal működik, nem orvostechnikai eszköz, és nem pótolja az orvosi döntést. A forgatókönyvek a szoftver viselkedését mutatják, nem klinikai validálás.

Generálva: 2026-11-27; commit: e375f00 (a munkapéldány nem commitolt módosításaival). A fájlt a `backend/evaluation` eszközei írják; kézzel ne szerkeszd.

A mért kódállapot (az eredményfájlokban rögzítve): forgatókönyvek: e375f00 + módosítások; teljesítmény: e375f00 + módosítások; beteglista utána: e375f00 + módosítások, mért kód: munkapéldány; beteglista előtte: e375f00 + módosítások, mért kód: c234004; riasztáslista utána: e375f00 + módosítások, mért kód: munkapéldány; riasztáslista előtte: e375f00 + módosítások, mért kód: e375f00.

Újra előállítás (a backend mappából; az adatbázisok a pulse-e2e konténerben):

```
# egyszer: a két adatbázis (a mérésé mindig üresen indul)
docker exec pulse-e2e-db-1 psql -U pulse -d postgres -c "CREATE DATABASE pulse_eval"
docker exec pulse-e2e-db-1 psql -U pulse -d postgres -c "DROP DATABASE IF EXISTS pulse_eval_perf" -c "CREATE DATABASE pulse_eval_perf"

uv run python -m evaluation.run_scenarios   # forgatókönyvek (kb. 30 mp)
uv run python -m evaluation.perf            # teljesítmény (kb. 10 perc)
uv run python -m evaluation.report          # csak ez a fájl és az ábrák

# előtte-utána mérések (a perf után, ugyanazon az adatbázison)
git archive --format=zip -o regi.zip c234004 backend/app backend/seed
#   kicsomagolva egy külön mappába, pl. C:/temp/regi
git archive --format=zip -o regi_riasztas.zip e375f00 backend/app backend/seed
#   kicsomagolva egy külön mappába, pl. C:/temp/regi_riasztas
uv run python -m evaluation.perf --csak lista --cimke utana --kod munkapéldány
uv run python -m evaluation.perf --csak lista --app-root C:/temp/regi/backend --cimke elotte --kod c234004
uv run python -m evaluation.perf --csak riasztas --cimke utana --kod munkapéldány
uv run python -m evaluation.perf --csak riasztas --app-root C:/temp/regi_riasztas/backend --cimke elotte --kod e375f00
uv run python -m evaluation.report
```

Az adatbázis címe felülírható: EVAL_DATABASE_URL (forgatókönyvek), PERF_DATABASE_URL (mérés).

## 1. Összevetés: alapvonal és szabálymotor

A forgatókönyvek és a beállítás leírása: `FORGATOKONYVEK.md`. A késés a kezdőponttól az első jelzésig (alapvonal) vagy az első riasztásig (szabálymotor) eltelt idő; a jelzés a rögzítés idején születik (a mérés után 2 perccel).

Az alapvonal (a 11. fejezet szerint): minden 140 feletti szisztolés vagy 90 feletti diasztolés mérés egy jelzés, és minden kitöltés, amelynek pontszáma eléri a 6 pontot (a figyelmeztető sáv alsó határa), egy jelzés; elmaradt adatra nem jelez. Eltérés az M1 07-es dokumentumától (5. rész): ott a mérésnél csak a szisztolés 140-es határ szerepel; a diasztolés határ itt a motor 2. szabályával való egyezés miatt van benne, a jelzésszámokon ezekben a forgatókönyvekben nem változtat.

| # | Forgatókönyv | Kezdőpont | Alapvonal: jelzés | Alapvonal: első | Alapvonal: késés | Motor: riasztás | Motor: ismételt akt. | Motor: első riasztás | Motor: késés | Motor: első nem Rendben nap |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Stabil beteg | nincs | 0 | nincs | nincs | 0 | 0 | nincs | nincs | nincs |
| 2 | Egyszeri kiugrás | 10. nap 07:30 | 1 | 10. nap 07:32 | 0,03 óra | 0 | 0 | nincs | nincs | nincs |
| 3 | Lassú romlás | 16. nap 07:30 | 15 | 16. nap 07:32 | 0,03 óra | 1 | 12 | 18. nap 07:32 | 48,03 óra | 18 |
| 4 | Adathiányos időszak | 13. nap 10:00 | 0 | nincs | nincs | 1 | 3 | 17. nap 00:00 | 86,00 óra | 13 |
| 5 | Romló kérdőív stabil mérések mellett | 14. nap 19:00 | 0 | nincs | nincs | 1 | 1 | 21. nap 19:00 | 168,00 óra | 21 |
| 6 | Utólag javított mérés | 12. nap 07:30 | 1 | 12. nap 07:32 | 0,03 óra | 1 | 0 | 12. nap 07:32 | 0,03 óra | 12 |

| # | Alapvonal: értesítés | Motor: e-mail-értesítés (kézbesítési sor) | Motor: elmulasztott alkalom | Motor: adathiány riasztás | Motor: kérdőív-trend riasztás | Motor: Adathiány státuszú napok | Motor: napok lejárt határidejű vagy elmulasztott alkalom okkal |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0 | 0 | nem | nem | nincs | nincs |
| 2 | 1 | 0 | 0 | nem | nem | nincs | nincs |
| 3 | 15 | 1 | 0 | nem | nem | nincs | nincs |
| 4 | 0 | 1 | 8 | igen | nem | 13-16. nap (4 nap) | 13-20. nap (8 nap) |
| 5 | 0 | 1 | 0 | nem | igen | nincs | nincs |
| 6 | 1 | 1 | 0 | nem | nem | nincs | nincs |

Az alapvonal értesítésszáma a meghatározása szerint a jelzésszámmal egyenlő; a motor e-mailt csak új riasztásnál ad, ismételt aktiválódásnál nem. Az Adathiány státuszú napok és a lejárt határidejű vagy elmulasztott alkalom okú napok külön oszlopban vannak (a határidő után az alkalom még pótolható, elmulasztottra csak a pótlási ablak végén zárul). A 4. forgatókönyvben a 17. naptól a nyitott elmaradt adat riasztás a státuszt Figyelemre emeli, az alkalom ekkor már csak további ok.

A késések a szabályok paramétereiből adódnak:

- 3. forgatókönyv: (count − 1) × 1 nap = (3 − 1) × 24 = 48 óra, mert napi mérésnél az időablakos szabály a 3. határsértő mérésnél nyit (a rögzítés a mérés után 2 perccel történik); mért: 48,03 óra.
- 4. forgatókönyv: 14 + 48 + (2 − 1) × 24 = 86 óra: az első elmaradt alkalom határidejétől (10:00) az időszak végéig (éjfél) 14 óra, utána a 48 órás pótlási ablak (ekkor zárul elmulasztottra), és a riasztáshoz 2 egymást követő elmulasztás kell, napi előírásnál 1 nappal később; mért: 86,00 óra. A szimulációban a háttérfolyamat 1 óránként, egész órakor fut, így éjfélkor is; ez az alsó határ, egy tetszőleges fázisban, óránként futó háttérfolyamat 86 és 87 óra között jelez.
- 5. forgatókönyv: (trend_count − 2) × 7 nap = (3 − 2) × 168 = 168 óra: a kezdőpont a 2. (első romló) kitöltés, a trendhez 3 szigorúan növekvő kitöltés kell, a kitöltések 7 naponta jönnek; mért: 168,00 óra.

Ábra: `abrak/jelzesek_forgatokonyvenkent.png`.

### Eltérések forgatókönyvenként

**1. Stabil beteg**

- Nincs eltérés: egyik módszer sem jelez.

**2. Egyszeri kiugrás**

- m10 (152/94 Hgmm, 10. nap 07:32): az alapvonal jelez; a szabálymotor ekkor nem, mert a 7 napos ablakban 1 határsértő mérés van (3 kellene), és a szisztolés nem haladja meg a 180-at.

**3. Lassú romlás**

- m16 (141/84 Hgmm, 16. nap 07:32): az alapvonal jelez; a szabálymotor ekkor nem, mert a 7 napos ablakban 1 határsértő mérés van (3 kellene), és a szisztolés nem haladja meg a 180-at; később kiváltó adatként szerepel (2. szabály, keletkezett).
- m17 (141/84 Hgmm, 17. nap 07:32): az alapvonal jelez; a szabálymotor ekkor nem, mert a 7 napos ablakban 2 határsértő mérés van (3 kellene), és a szisztolés nem haladja meg a 180-at; később kiváltó adatként szerepel (2. szabály, keletkezett).
- m18: mindkét módszer jelez ugyanakkor (18. nap 07:32); a szabálymotor riasztását a 2. szabály nyitja (kiváltó adat: m16, m17, m18).
- A riasztás nyitva marad (orvosi lezárás nincs), ezért a további 12 kiváltó adat (m19 ... m30) ismételt aktiválódás, nem új riasztás; az alapvonal ezek közül 12 esetben külön jelzést ad.

**4. Adathiányos időszak**

- A 6. szabály [elmaradt vérnyomás 2 egymást követő alkalommal (közepes)] riasztása 17. nap 00:00-kor nyílik (alkalom m13, alkalom m14); az alapvonal elmaradt adatra nem jelez (nincs mihez határt kötnie).
- A riasztás nyitva marad (orvosi lezárás nincs), ezért a további 3 kiváltó adat (alkalom m15, alkalom m16, alkalom m17) ismételt aktiválódás, nem új riasztás.
- Az alkalom k14 elmulasztva (15. nap 00:00): csak a státuszt érinti; a szabálykészletben kérdőívre nincs elmaradt adat szabály, az alapvonal sem jelez.
- Az alkalom m18 elmulasztva (21. nap 00:00): nem ad ismételt aktiválódást; a lezárásakor már van későbbi, teljesített alkalom (m20), így a legutóbbi két lezárt vérnyomás-alkalom nem mind elmulasztott.
- Az alkalom m19 elmulasztva (22. nap 00:00): nem ad ismételt aktiválódást; a lezárásakor már van későbbi, teljesített alkalom (m21), így a legutóbbi két lezárt vérnyomás-alkalom nem mind elmulasztott.
- A szabálymotor státusza már a 13. nap 23:00-kor Adathiány (missed_occurrence), a riasztás előtt; az alapvonalnak nincs ilyen állapota.

**5. Romló kérdőív stabil mérések mellett**

- Az 5. szabály [kérdőív romló trend 3 kitöltésen át (közepes)] riasztása 21. nap 19:00-kor nyílik (k07, k14, k21); az alapvonal a kérdőívnél a pontszámhatárt (6 pont) figyeli, a kitöltések pontszáma (2, 3, 4) ez alatt marad, ezért nem jelez; a szabálymotor többlete itt a romló trend felismerése.
- A riasztás nyitva marad (orvosi lezárás nincs), ezért a további 1 kiváltó adat (k28) ismételt aktiválódás, nem új riasztás.

**6. Utólag javított mérés**

- m12: mindkét módszer jelez ugyanakkor (12. nap 07:32); a szabálymotor riasztását az 1. szabály nyitja (kiváltó adat: m12).
- 13. nap 08:00: a javítás (m12 helyett m12j) „kiváltó adat javítva” eseményt ad, a feltétel már nem teljesül; a riasztás nyitva marad, felülvizsgálandó jelöléssel (igen); az alapvonal jelzése sem vonódik vissza.

### Az állítás és az adatok

Az állítás: a verziózott, magyarázható szabálykiértékelés ugyanazokon az adatokon kevesebb és magyarázható jelzést ad, mint az egyszerű küszöbfigyelés, felismeri az adathiányt és a romló kérdőív-trendet, cserébe ismétlődő eltérésnél később jelez.

| # | Forgatókönyv | Jelzésszám: alapvonal / motor riasztás (+ ismételt akt.) | Kevesebb riasztás? | Minden esemény magyarázható? | Adathiány riasztás | Kérdőív-trend riasztás | Első jelzés: motor később? |
|---|---|---|---|---|---|---|---|
| 1 | Stabil beteg | 0 / 0 (+0) | egyenlő | nincs riasztás | nem | nem | egyik sem jelez |
| 2 | Egyszeri kiugrás | 1 / 0 (+0) | igen | nincs riasztás | nem | nem | a motor nem jelez |
| 3 | Lassú romlás | 15 / 1 (+12) | igen | igen | nem | nem | igen, 48,00 órával |
| 4 | Adathiányos időszak | 0 / 1 (+3) | nem, több | igen | igen | nem | az alapvonal nem jelez |
| 5 | Romló kérdőív stabil mérések mellett | 0 / 1 (+1) | nem, több | igen | nem | igen | az alapvonal nem jelez |
| 6 | Utólag javított mérés | 1 / 1 (+0) | egyenlő | igen | nem | nem | egyszerre |

Amit a számok mutatnak:

- Kevesebb riasztás az alapvonal jelzéseinél 2 forgatókönyvben (2, 3.), egyenlő 2-ben (1, 6.), több 2-ben (4, 5.); ez utóbbiakban azért, mert a jelenségre az alapvonal meghatározása szerint nem jelez (lásd lent).
- A „később jelez” rész 1 forgatókönyvön nyugszik (3.).
- Ha az ismételt aktiválódásokat is jelzésnek számítjuk (riasztás + ismételt aktiválódás), a számok: 1.: 0 / 0; 2.: 1 / 0; 3.: 15 / 13; 4.: 0 / 4; 5.: 0 / 2; 6.: 1 / 1 (alapvonal / motor).
- A „több” esetek: az adathiánynál az alapvonalnak nincs mihez határt kötnie, ezért elmaradt adatra nem jelez; a romló kérdőívnél az alapvonal a pontszámhatárt figyeli, de az 5. forgatókönyv pontszámai a határ (6 pont) alatt maradnak, így nem jelez, a motor többlete a trend. Ezekben az összevetés a felismerést mutatja, nem a jelzésszám csökkenését.

Kedvezőtlen vagy itt nem vizsgált:

- 4. Adathiányos időszak: a mérések a 20. naptól újra érkeznek, a státusz mégis Figyelem marad a 21-30. napon, mert a nyitott elmaradt adat riasztást orvos nem zárja le.
- 6. Utólag javított mérés: a javított elírás után a motor státusza a 12. naptól a 30. napig Súlyos marad, mert orvos nem zárja le a felülvizsgálandó riasztást; az alapvonal a 13. naptól nem jelez.
- A szabálykészlet 3., 4. szabálya egyik forgatókönyvben sem jelez, ezért ezek viselkedését ez az összevetés nem vizsgálja (a kérdőív sávszabályai: a pontszámok mindenhol a rendben sávban maradnak).

### Státusz naponta

Jelölés: S = Súlyos, F = Figyelem, A = Adathiány, K = Kezelve, R = Rendben (szabálymotor); az alapvonalnál J = a legutóbbi mérés határon kívül, - = nincs jelzés. Napi rögzítés 23:00-kor, 1-30. nap.

| # | Módszer | 1-10. nap | 11-20. nap | 21-30. nap |
|---|---|---|---|---|
| 1 | motor | `RRRRRRRRRR` | `RRRRRRRRRR` | `RRRRRRRRRR` |
| 1 | alapvonal | `----------` | `----------` | `----------` |
| 2 | motor | `RRRRRRRRRR` | `RRRRRRRRRR` | `RRRRRRRRRR` |
| 2 | alapvonal | `---------J` | `----------` | `----------` |
| 3 | motor | `RRRRRRRRRR` | `RRRRRRRFFF` | `FFFFFFFFFF` |
| 3 | alapvonal | `----------` | `-----JJJJJ` | `JJJJJJJJJJ` |
| 4 | motor | `RRRRRRRRRR` | `RRAAAAFFFF` | `FFFFFFFFFF` |
| 4 | alapvonal | `----------` | `----------` | `----------` |
| 5 | motor | `RRRRRRRRRR` | `RRRRRRRRRR` | `FFFFFFFFFF` |
| 5 | alapvonal | `----------` | `----------` | `----------` |
| 6 | motor | `RRRRRRRRRR` | `RSSSSSSSSS` | `SSSSSSSSSS` |
| 6 | alapvonal | `----------` | `-J--------` | `----------` |

Ábrák: `abrak/statusz_osszes.png` (mind a hat), forgatókönyvenként `abrak/statusz_<szám>_<kulcs>.png`.

### A riasztások magyarázata

Minden riasztás minden eseménye tárolja az alkalmazott szabályverziót és a kiváltó adatokat; az alábbi táblázat ezekből készül (a teljes adat: `forgatokonyvek/<szám>_<kulcs>.json`, `forgatokonyvek/riasztas_esemenyek.csv`).

| # | Szabály (verzió) | Esemény | Idő | Kiváltó adatok |
|---|---|---|---|---|
| 3 | 2. időablak 3x >140/90 7 napon belül (közepes) (v1) | keletkezett | 18. nap 07:32 | m16 (systolic 141 > 140); m17 (systolic 141 > 140); m18 (systolic 143 > 140) |
| 3 | 2. időablak 3x >140/90 7 napon belül (közepes) (v1) | ismételt aktiválódás | 19. nap 07:32 | m16 (systolic 141 > 140); m17 (systolic 141 > 140); m18 (systolic 143 > 140); m19 (systolic 146 > 140) |
| 3 | 2. időablak 3x >140/90 7 napon belül (közepes) (v1) | ismételt aktiválódás | 20. nap 07:32 | m16 (systolic 141 > 140); m17 (systolic 141 > 140); m18 (systolic 143 > 140); m19 (systolic 146 > 140); m20 (systolic 147 > 140) |
| 3 | 2. időablak 3x >140/90 7 napon belül (közepes) (v1) | ismételt aktiválódás | 21. nap 07:32 | m16 (systolic 141 > 140); m17 (systolic 141 > 140); m18 (systolic 143 > 140); m19 (systolic 146 > 140); m20 (systolic 147 > 140); m21 (systolic 149 > 140) |
| 3 | 2. időablak 3x >140/90 7 napon belül (közepes) (v1) | ismételt aktiválódás | 22. nap 07:32 | m16 (systolic 141 > 140); m17 (systolic 141 > 140); m18 (systolic 143 > 140); m19 (systolic 146 > 140); m20 (systolic 147 > 140); m21 (systolic 149 > 140); m22 (systolic 152 > 140) |
| 3 | 2. időablak 3x >140/90 7 napon belül (közepes) (v1) | ismételt aktiválódás | 23. nap 07:32 | m16 (systolic 141 > 140); m17 (systolic 141 > 140); m18 (systolic 143 > 140); m19 (systolic 146 > 140); m20 (systolic 147 > 140); m21 (systolic 149 > 140); m22 (systolic 152 > 140); m23 (systolic 155 > 140) |
| 3 | 2. időablak 3x >140/90 7 napon belül (közepes) (v1) | ismételt aktiválódás | 24. nap 07:32 | m17 (systolic 141 > 140); m18 (systolic 143 > 140); m19 (systolic 146 > 140); m20 (systolic 147 > 140); m21 (systolic 149 > 140); m22 (systolic 152 > 140); m23 (systolic 155 > 140); m24 (systolic 156 > 140) |
| 3 | 2. időablak 3x >140/90 7 napon belül (közepes) (v1) | ismételt aktiválódás | 25. nap 07:32 | m18 (systolic 143 > 140); m19 (systolic 146 > 140); m20 (systolic 147 > 140); m21 (systolic 149 > 140); m22 (systolic 152 > 140); m23 (systolic 155 > 140); m24 (systolic 156 > 140); m25 (systolic 159 > 140) |
| 3 | 2. időablak 3x >140/90 7 napon belül (közepes) (v1) | ismételt aktiválódás | 26. nap 07:32 | m19 (systolic 146 > 140); m20 (systolic 147 > 140); m21 (systolic 149 > 140); m22 (systolic 152 > 140); m23 (systolic 155 > 140); m24 (systolic 156 > 140); m25 (systolic 159 > 140); m26 (systolic 160 > 140) |
| 3 | 2. időablak 3x >140/90 7 napon belül (közepes) (v1) | ismételt aktiválódás | 27. nap 07:32 | m20 (systolic 147 > 140); m21 (systolic 149 > 140); m22 (systolic 152 > 140); m23 (systolic 155 > 140); m24 (systolic 156 > 140); m25 (systolic 159 > 140); m26 (systolic 160 > 140); m27 (systolic 163 > 140) |
| 3 | 2. időablak 3x >140/90 7 napon belül (közepes) (v1) | ismételt aktiválódás | 28. nap 07:32 | m21 (systolic 149 > 140); m22 (systolic 152 > 140); m23 (systolic 155 > 140); m24 (systolic 156 > 140); m25 (systolic 159 > 140); m26 (systolic 160 > 140); m27 (systolic 163 > 140); m28 (systolic 164 > 140) |
| 3 | 2. időablak 3x >140/90 7 napon belül (közepes) (v1) | ismételt aktiválódás | 29. nap 07:32 | m22 (systolic 152 > 140); m23 (systolic 155 > 140); m24 (systolic 156 > 140); m25 (systolic 159 > 140); m26 (systolic 160 > 140); m27 (systolic 163 > 140); m28 (systolic 164 > 140); m29 (systolic 165 > 140) |
| 3 | 2. időablak 3x >140/90 7 napon belül (közepes) (v1) | ismételt aktiválódás | 30. nap 07:32 | m23 (systolic 155 > 140); m24 (systolic 156 > 140); m25 (systolic 159 > 140); m26 (systolic 160 > 140); m27 (systolic 163 > 140); m28 (systolic 164 > 140); m29 (systolic 165 > 140); m30 (systolic 169 > 140, diastolic 91 > 90) |
| 4 | 6. elmaradt vérnyomás 2 egymást követő alkalommal (közepes) (v1) | keletkezett | 17. nap 00:00 | alkalom m13 (missed); alkalom m14 (missed) |
| 4 | 6. elmaradt vérnyomás 2 egymást követő alkalommal (közepes) (v1) | ismételt aktiválódás | 18. nap 00:00 | alkalom m14 (missed); alkalom m15 (missed) |
| 4 | 6. elmaradt vérnyomás 2 egymást követő alkalommal (közepes) (v1) | ismételt aktiválódás | 19. nap 00:00 | alkalom m15 (missed); alkalom m16 (missed) |
| 4 | 6. elmaradt vérnyomás 2 egymást követő alkalommal (közepes) (v1) | ismételt aktiválódás | 20. nap 00:00 | alkalom m16 (missed); alkalom m17 (missed) |
| 5 | 5. kérdőív romló trend 3 kitöltésen át (közepes) (v1) | keletkezett | 21. nap 19:00 | k07 (2 pont, normal sáv); k14 (3 pont, normal sáv); k21 (4 pont, normal sáv) |
| 5 | 5. kérdőív romló trend 3 kitöltésen át (közepes) (v1) | ismételt aktiválódás | 28. nap 19:00 | k14 (3 pont, normal sáv); k21 (4 pont, normal sáv); k28 (5 pont, normal sáv) |
| 6 | 1. küszöb >180 (súlyos) (v1) | keletkezett | 12. nap 07:32 | m12 (systolic 186 > 180) |
| 6 | 1. küszöb >180 (súlyos) (v1) | kiváltó adat javítva | 13. nap 08:00 | m12 (systolic 186 > 180); m12j (határon belül) |

## 2. Teljesítménymérés (NF4)

Az NF4 követelmény szó szerint (docs/M1/02_kovetelmenyek.md, 103-105. sor): „**NF4. Teljesítmény:** a kiértékelés futásideje és a kulcs API-végpontok válaszideje mérve, növekvő adatmennyiségnél (nagyságrendi lépcsők), táblázatban és grafikonon dokumentálva.” Számszerű határt a követelmény nem ad.

Mérőkörnyezet:

- mért kód: commit e375f00 (a munkapéldány nem commitolt módosításaival)
- dátum: 2026-11-27T14:27:19+01:00; gép: Windows-11-10.0.26300-SP0, AMD64 Family 26 Model 68 Stepping 0, AuthenticAMD, 16 logikai mag
- Python 3.12.10, SQLAlchemy 2.1.1, FastAPI 0.142.2
- PostgreSQL 17.11 (Debian 17.11-1.pgdg13+2), 127.0.0.1:5432 (Docker-konténer ugyanazon a gépen)
- HTTP: folyamaton belüli ASGI-hívás (fastapi.testclient), hálózat nélkül; egy kérés egyszerre (párhuzamos terhelés nincs)
- ismétlés: 3 bemelegítő hívás, utána olvasó végpont 30, író végpont 30, szolgáltatás 50, háttérfolyamat 20 mérés; a cellákban medián / 95. percentilis ezredmásodpercben (20 mérés alatt a 95. percentilis helyett a legnagyobb érték, a sor nevében jelölve), a sor nevében az ismétlésszám (n)

Hogyan olvasandók a számok:

- Mindkét szám mást mutat. Az SQL-utasítások száma a lekérdezések szerkezetét (gépfüggetlen: nő-e a betegek vagy riasztások számával); az idő a teljes munkát ezen a gépen (lekérdezések, betöltött és sorosított sorok).
- Egy üres lekérdezés (`select 1`) oda-vissza ideje ezen a gépen medián 0,61 ms, p95 0,70 ms (n = 500). Az alkalmazás és az adatbázis között itt a Windows-gép és a Docker Desktop konténere áll.
- A régi beteglista-kódnál (c234004) az idő nagyjából az utasításszámmal arányos: utasításonként 0,83 és 0,87 ms között (medián idő / utasításszám, minden lépcsőn).
- Az új kódnál (egyszerű kohorsz) az utasításszám 10, 100 és 1000 betegnél 26, 26 és 31, az idő 32,2, 78,3 és 620,7 ms: az idő nem az utasításszámmal, hanem nagyjából a betöltött és sorosított sorok számával nő, 100 és 1000 beteg között betegenként kb. 0,60 ms.
- Az új kódnál (vegyes kohorsz) az utasításszám 10, 100 és 1000 betegnél 35, 53 és 238, az idő 43,4, 111,9 és 989,6 ms: az idő nem az utasításszámmal, hanem nagyjából a betöltött és sorosított sorok számával nő, 100 és 1000 beteg között betegenként kb. 0,98 ms.
- A compose-telepítésben (api és db közös Docker-hálózaton) az abszolút értékek mások lesznek.
- Az író kérések és a háttérfolyamat egy visszagörgetett külső tranzakcióban futnak, így minden ismétlés ugyanazt az adatállapotot látja. A végpont commitja ekkor RELEASE SAVEPOINT (nincs WAL-írás), tehát a commit költsége nincs a számokban.

### Betegek száma orvosonként

Két kohorsz, lépcsőnként új orvos a saját betegeivel; a háttérfolyamat az adatbázis összes betegén fut. Betegenként: a demó szabálykészlete (6 szabály), napi vérnyomás- és heti kérdőív-előírás 30 napra, napi mérés, heti kitöltések. Az utolsó három nap mérése a valódi kiértékelésen megy át, i a beteg sorszáma (0-tól):

- i % 3 == 0: mindhárom mérés 150/95, a harmadiknál időablakos riasztás (közepes); ha i % 10 == 0 is, a középső mérés 185/95, ez súlyos küszöbriasztást is nyit;
- i % 10 == 0 és i % 3 ≠ 0: csak a középső mérés 185/95, így csak súlyos küszöbriasztás (az időablakhoz egy határsértő mérés kevés);
- a többi betegnél a mérések rendben vannak.
- Egyszerű kohorsz: csak a fentiek (Súlyos, Figyelem, Rendben).
- Vegyes kohorsz: ezen felül i % 5 == 1 esetén a mérések 150/95-ösek (időablakos riasztás), és az orvos a betöltés végén lezárja a riasztást, utána nincs rendben lévő adat (Kezelve, ha nincs más nyitott riasztás); i % 5 == 2 esetén, ha a betegnek nincs riasztása, elmarad az utolsó lezárult heti kitöltés (Adathiány).

A betöltés végén egy háttérfolyamat-futás. Az eredő státuszok lépcsőnként a táblázatok „státuszok a listán” sorában.

A zárásos háttérfolyamat-futás előkészítése (nem mért, visszagörgetve): az orvos betegeinél a vérnyomás-alkalmak a 4 nappal ezelőtti naptól újra esedékesek, mintha a beteg azóta nem mért volna. A futás betegenként 2 alkalmat zár elmulasztottra, és az elmaradt adat szabály betegenként új riasztást nyit e-mail-sorral. A nyugalmi futásban nincs nyitandó vagy zárandó alkalom (csak a keresés költsége).

**Egyszerű kohorsz**

| Mérés | 10 beteg | 100 beteg | 1000 beteg |
|---|---|---|---|
| **SQL-utasítás, beteglista (1. / 2. hívás)** | **26 / 26** | **26 / 26** | **31 / 31** |
| **SQL-utasítás, riasztáslista** | 12 | 12 | 16 |
| GET /api/doctor/patients (beteglista) (n = 30; medián / p95) | 29,6 / 32,5 | 65,9 / 98,8 | 546,4 / 579,1 |
| GET /api/alerts (riasztáslista) (n = 30; medián / p95) | 16,6 / 22,4 | 26,8 / 52,6 | 161,0 / 192,2 |
| háttérfolyamat, nyugalmi futás (n = 20; medián / p95) | 7,0 / 7,8 | 29,0 / 57,3 | 286,8 / 349,9 |
| háttérfolyamat, zárással (lásd lent) (n = 20; medián / p95) | 125,2 / 138,2 | 1208,6 / 1287,8 | 11954,0 / 12136,3 |
| a zárásos futás: elmulasztottra zárt alkalom / új riasztás | 20 / 10 | 200 / 100 | 2000 / 1000 |
| státuszok a listán | Súlyos 1, Figyelem 3, Rendben 6 | Súlyos 10, Figyelem 30, Rendben 60 | Súlyos 100, Figyelem 300, Rendben 600 |
| riasztás a riasztáslistán | 5 | 44 | 434 |
| betegek összesen az adatbázisban | 10 | 110 | 1110 |
| betöltés ideje (mp) | 1,6 | 15,8 | 154,4 |

**Vegyes kohorsz**

| Mérés | 10 beteg | 100 beteg | 1000 beteg |
|---|---|---|---|
| **SQL-utasítás, beteglista (1. / 2. hívás)** | **35 / 35** | **53 / 53** | **238 / 238** |
| **SQL-utasítás, riasztáslista** | 12 | 12 | 14 |
| GET /api/doctor/patients (beteglista) (n = 30; medián / p95) | 44,5 / 52,0 | 104,5 / 132,7 | 971,8 / 1037,2 |
| GET /api/alerts (riasztáslista) (n = 30; medián / p95) | 17,4 / 18,1 | 24,7 / 50,5 | 133,9 / 164,3 |
| háttérfolyamat, nyugalmi futás (n = 20; medián / p95) | 321,9 / 368,4 | 332,3 / 357,1 | 604,7 / 692,1 |
| háttérfolyamat, zárással (lásd lent) (n = 20; medián / p95) | 422,6 / 473,0 | 1512,8 / 1595,6 | 12231,9 / 12584,5 |
| a zárásos futás: elmulasztottra zárt alkalom / új riasztás | 20 / 10 | 200 / 100 | 2000 / 1000 |
| státuszok a listán | Súlyos 1, Figyelem 2, Adathiány 2, Kezelve 2, Rendben 3 | Súlyos 10, Figyelem 23, Adathiány 14, Kezelve 20, Rendben 33 | Súlyos 100, Figyelem 233, Adathiány 134, Kezelve 200, Rendben 333 |
| riasztás a riasztáslistán | 4 | 37 | 367 |
| betegek összesen az adatbázisban | 1120 | 1220 | 2220 |
| betöltés ideje (mp) | 2,3 | 16,3 | 156,7 |

A beteglista utasításszáma a vegyes kohorszban a Kezelve-jelöltek számával nő (2 jelölt: 35 utasítás, 20 jelölt: 53 utasítás, 200 jelölt: 238 utasítás): lezárt riasztásonként (amelynek szabályán nincs nyitott riasztás) egy lekérdezés marad, a status.py handled_reasons → ok_data_since hívása (jött-e a lezárás óta rendben lévő adat). Az egyszerű kohorszban ilyen beteg nincs; ott a szám 10 és 100 beteg között nem változik, 1000 betegnél kissé nagyobb (lásd lent).

A többször futó utasítások a második hívásban (azonos SQL-szöveg):

Egyszerű kohorsz:

- 10 beteg: 2× `SELECT assignments.id, assignments.patient_id, assignments.assigned_by...`; 2× `SELECT measurement_types.id, measurement_types.code, measurement_types...`; 2× `SELECT measurements.id, measurements.patient_id, measurements.type_id,...`; 2× `SELECT patient_profiles.id, user_disabled_periods.disabled_at, user_di...`; 2× `SELECT rule_versions.id, rule_versions.rule_id, rule_versions.version_...`; 2× `SELECT users.id, users.email, users.password_hash, users.role, users.i...`
- 100 beteg: 2× `SELECT assignments.id, assignments.patient_id, assignments.assigned_by...`; 2× `SELECT measurement_types.id, measurement_types.code, measurement_types...`; 2× `SELECT measurements.id, measurements.patient_id, measurements.type_id,...`; 2× `SELECT patient_profiles.id, user_disabled_periods.disabled_at, user_di...`; 2× `SELECT rule_versions.id, rule_versions.rule_id, rule_versions.version_...`; 2× `SELECT users.id, users.email, users.password_hash, users.role, users.i...`
- 1000 beteg: 2× `SELECT assignments.id, assignments.patient_id, assignments.assigned_by...`; 2× `SELECT measurement_types.id, measurement_types.code, measurement_types...`; 3× `SELECT measurement_values.measurement_id, measurement_values.id, measu...`; 3× `SELECT measurements.corrected_from, measurements.id, measurements.pati...`; 2× `SELECT measurements.id, measurements.patient_id, measurements.type_id,...`; 2× `SELECT patient_profiles.id, user_disabled_periods.disabled_at, user_di...`; 2× `SELECT rule_versions.id, rule_versions.rule_id, rule_versions.version_...`; 3× `SELECT users.id, users.email, users.password_hash, users.role, users.i...`

Vegyes kohorsz:

- 10 beteg: 2× `SELECT alert_events.alert_id, alert_events.id, alert_events.actor_id, ...`; 2× `SELECT assignment_occurrences.id, assignment_occurrences.assignment_id...`; 2× `SELECT assignments.id, assignments.patient_id, assignments.assigned_by...`; 3× `SELECT measurement_types.id, measurement_types.code, measurement_types...`; 4× `SELECT measurements.id, measurements.patient_id, measurements.type_id,...`; 2× `SELECT patient_profiles.id, user_disabled_periods.disabled_at, user_di...`; 2× `SELECT rule_versions.id, rule_versions.rule_id, rule_versions.version_...`; 3× `SELECT users.id, users.email, users.password_hash, users.role, users.i...`
- 100 beteg: 2× `SELECT alert_events.alert_id, alert_events.id, alert_events.actor_id, ...`; 2× `SELECT assignment_occurrences.id, assignment_occurrences.assignment_id...`; 2× `SELECT assignments.id, assignments.patient_id, assignments.assigned_by...`; 3× `SELECT measurement_types.id, measurement_types.code, measurement_types...`; 22× `SELECT measurements.id, measurements.patient_id, measurements.type_id,...`; 2× `SELECT patient_profiles.id, user_disabled_periods.disabled_at, user_di...`; 2× `SELECT rule_versions.id, rule_versions.rule_id, rule_versions.version_...`; 3× `SELECT users.id, users.email, users.password_hash, users.role, users.i...`
- 1000 beteg: 2× `SELECT alert_events.alert_id, alert_events.id, alert_events.actor_id, ...`; 2× `SELECT assignment_occurrences.id, assignment_occurrences.assignment_id...`; 2× `SELECT assignments.id, assignments.patient_id, assignments.assigned_by...`; 3× `SELECT measurement_types.id, measurement_types.code, measurement_types...`; 3× `SELECT measurement_values.measurement_id, measurement_values.id, measu...`; 3× `SELECT measurements.corrected_from, measurements.id, measurements.pati...`; 202× `SELECT measurements.id, measurements.patient_id, measurements.type_id,...`; 2× `SELECT patient_profiles.id, user_disabled_periods.disabled_at, user_di...`; 2× `SELECT rule_versions.id, rule_versions.rule_id, rule_versions.version_...`; 4× `SELECT users.id, users.email, users.password_hash, users.role, users.i...`

Az egyszerű kohorszban 1000 betegnél azért több az utasítás, mert a SQLAlchemy selectinload legfeljebb 500 azonosítót tesz egy IN-feltételbe, így 500 felett ugyanaz a betöltés több utasításra oszlik: a fenti listában 1000 betegnél `SELECT measurement_values.measurement_id, measurem...` 1× helyett 3×; `SELECT measurements.corrected_from, measurements.i...` 1× helyett 3×; `SELECT users.id, users.email, users.password_hash,...` 2× helyett 3×. Ez lépcsőzetes (500 azonosítónként egy további utasítás), nem betegenkénti növekedés.

### A beteglista előtte és utána

Előtte: c234004 (git archive, külön munkapéldányban, --app-root); utána: munkapéldány (e375f00 és a nem commitolt módosítások). Mindkettő ugyanazon, teljesen betöltött adatbázison fut, egymás után, 10 ismétléssel; az 1. hívás itt már nem nyit új alkalmat (a betöltés megnyitotta őket).

**Egyszerű kohorsz**

| Mérés | 10 beteg | 100 beteg | 1000 beteg |
|---|---|---|---|
| **SQL-utasítás előtte (2. hívás)** | **216** | **2103** | **20973** |
| **SQL-utasítás utána (2. hívás)** | **26** | **26** | **31** |
| válaszidő előtte, ms (n = 10; medián / max) | 186,4 / 209,6 | 1739,9 / 1792,6 | 17763,8 / 18351,0 |
| válaszidő utána, ms (n = 10; medián / max) | 32,2 / 36,3 | 78,3 / 93,0 | 620,7 / 673,8 |

**Vegyes kohorsz**

| Mérés | 10 beteg | 100 beteg | 1000 beteg |
|---|---|---|---|
| **SQL-utasítás előtte (2. hívás)** | **237** | **2322** | **23172** |
| **SQL-utasítás utána (2. hívás)** | **35** | **53** | **238** |
| válaszidő előtte, ms (n = 10; medián / max) | 198,8 / 200,4 | 2008,7 / 2134,1 | 19891,3 / 20732,3 |
| válaszidő utána, ms (n = 10; medián / max) | 43,4 / 49,0 | 111,9 / 140,3 | 989,6 / 1109,2 |

Az új időszak utáni első hívást (amely még hiányzó alkalmakat nyit) itt nem mértük, mert a betöltés már megnyitja az alkalmakat.

### A riasztáslista előtte és utána

Előtte: e375f00 (a végpont riasztásonként kérte le a magyarázat adatait, explain_alert a cikluson belül); utána: munkapéldány (az összes riasztás magyarázata egyszerre, fajtánként egy-egy lekérdezéssel: services/alerts.py explain_alerts; az azonos súlyosságú és idejű riasztások sorrendjét az azonosító dönti el). Ugyanazon az adatbázison, egymás után, 10 ismétléssel.

A válaszok összevetése (SHA-256 ujjlenyomat, a hat lépcsőn):

- tartalom, a sorokat azonosító szerint rendezve, előtte és utána azonos: 6 / 6 lépcsőn;
- bájtra (sorrenddel együtt) azonos előtte és utána: 0 / 6 lépcsőn; ahol eltér, ott csak a sorrend más (a tartalom azonos): a régi kódban az azonos súlyosságú és keletkezési idejű riasztások sorrendjét az adatbázis adta;
- a mostani kód két külön mérése (fő mérés és ez) bájtra azonos: 6 / 6 lépcsőn.

**Egyszerű kohorsz**

| Mérés | 10 beteg | 100 beteg | 1000 beteg |
|---|---|---|---|
| riasztás a listán | 5 | 44 | 434 |
| **SQL-utasítás előtte** | **31** | **226** | **2176** |
| **SQL-utasítás utána** | **12** | **12** | **16** |
| válaszidő előtte, ms (n = 10; medián / max) | 32,9 / 34,3 | 218,9 / 246,1 | 1997,6 / 2022,0 |
| válaszidő utána, ms (n = 10; medián / max) | 17,4 / 18,0 | 25,8 / 46,2 | 157,2 / 204,3 |

**Vegyes kohorsz**

| Mérés | 10 beteg | 100 beteg | 1000 beteg |
|---|---|---|---|
| riasztás a listán | 4 | 37 | 367 |
| **SQL-utasítás előtte** | **26** | **191** | **1841** |
| **SQL-utasítás utána** | **12** | **12** | **14** |
| válaszidő előtte, ms (n = 10; medián / max) | 28,9 / 29,7 | 180,5 / 205,4 | 1748,4 / 1784,2 |
| válaszidő utána, ms (n = 10; medián / max) | 16,6 / 39,1 | 24,7 / 46,0 | 134,9 / 142,6 |

### Mérések száma egy betegnél

Egy beteg óránkénti vérnyomásméréssel (a legrégebbi a lépcsőtől függően akár évekkel korábbi); a 7 napos ablakba így legfeljebb 168 mérés esik. Két nyitott riasztás (időablakos és súlyos küszöb). A mérési előzmény végpontja a grafikon hívása (limit=500), ezért legfeljebb 500 mérést ad vissza.

A határsértő POST a már nyitott időablakos riasztásba fut, tehát az ismételt aktiválódás útját méri. Az új riasztás útját (riasztás létrehozása és e-mail-sor) külön sor méri: ott előkészítésként (nem mért) a beteg nyitott riasztásai lezárt állapotba kerülnek, így a határsértő mérés új időablakos riasztást nyit.

| Mérés | 100 mérés | 1 000 mérés | 10 000 mérés | 100 000 mérés |
|---|---|---|---|---|
| **SQL-utasítás: fejléc / előzmény / riasztások** | **26 / 8 / 16** | **26 / 8 / 16** | **26 / 8 / 16** | **26 / 8 / 16** |
| GET /api/patients/{id} (adatlap fejléce) (n = 30; medián / p95) | 25,6 / 28,3 | 26,6 / 30,4 | 30,5 / 33,5 | 57,1 / 63,1 |
| GET /api/patients/{id}/measurements?limit=500 (grafikon) (n = 30; medián / p95) | 14,0 / 14,4 | 30,8 / 78,8 | 31,3 / 62,9 | 36,2 / 71,2 |
| GET /api/patients/{id}/alerts?include_closed=true (n = 30; medián / p95) | 18,2 / 19,0 | 18,6 / 19,2 | 18,9 / 20,3 | 18,8 / 20,1 |
| POST mérés, rendben lévő érték (n = 30; medián / p95) | 23,6 / 28,4 | 24,4 / 25,4 | 25,1 / 27,4 | 25,2 / 26,6 |
| POST mérés, határsértő, ismételt aktiválódás (n = 30; medián / p95) | 34,4 / 38,0 | 35,8 / 66,1 | 35,8 / 63,5 | 41,6 / 73,1 |
| POST mérés, határsértő, új riasztás (n = 30; medián / p95) | 34,9 / 43,7 | 39,7 / 66,9 | 37,3 / 65,0 | 44,7 / 71,0 |
| szolgáltatás: evaluate_measurement, rendben lévő (n = 50; medián / p95) | 13,1 / 13,8 | 11,7 / 12,2 | 11,9 / 12,6 | 12,2 / 12,8 |
| szolgáltatás: evaluate_measurement, határsértő (n = 50; medián / p95) | 22,6 / 23,8 | 22,3 / 50,0 | 22,9 / 50,9 | 27,5 / 57,2 |
| szolgáltatás: record_measurement, határsértő (n = 50; medián / p95) | 27,1 / 29,0 | 28,7 / 55,8 | 30,2 / 61,2 | 33,4 / 62,5 |
| előzmény válasza (bájt) | 31243 | 156043 | 156043 | 156043 |
| betöltés ideje (mp) | 1,4 | 1,5 | 2,1 | 8,6 |

Két ugrás a táblázatban:

- Mérési előzmény, 100 → 1 000 mérés: a válasz 31243 bájtról 156043 bájtra nő (100 helyett a limit szerinti 500 sor), az utasításszám változatlan; a többletidő a nagyobb válasz előállítása (500 mérés betöltése és JSON-sorosítása). 1 000 felett a válasz mérete már nem nő; az idő (medián) 1 000 mérésnél 30,8 ms, 10 000 mérésnél 31,3 ms, 100 000 mérésnél 36,2 ms, vagyis 1 000 és 100 000 mérés között 30,8 ms-ról 36,2 ms-ra, 18%-kal nő.
- Adatlap fejléce, 10 000 → 100 000 mérés: a leglassabb utasítás a státusz „legutóbbi adat” lekérdezése (status.py last_data_by_patient: a beteg nem felülírt méréseinek legnagyobb mérési ideje), egy hívásban 3,5 ms, illetve 29,5 ms. A beteg minden mérés-sorát beolvassa, mert a measurements táblán csak a patient_id egyoszlopos indexe van, (patient_id, measured_at) összetett index nincs; így az idő a beteg méréseinek számával lineárisan nő. Ugyanez igaz az időablakos szabály lekérdezésére (window_violations: beteg, típus, measured_at tartomány): a 7 napos ablakon kívüli sorokat is be kell olvasnia, majd kiszűrnie; ez magyarázza a határsértő kiértékelés növekedését. A pontos végrehajtási terv a tábla statisztikáitól függ (más adatbázison más tervet is kaphat); a mért tervek: `teljesitmeny/explain_m100000_fejlec_legutobbi_adat.txt`, `teljesitmeny/explain_m100000_idoablak.txt`, `teljesitmeny/explain_m10000_fejlec_legutobbi_adat.txt`, `teljesitmeny/explain_m10000_idoablak.txt`, `teljesitmeny/explain_m1000_fejlec_legutobbi_adat.txt`, `teljesitmeny/explain_m1000_idoablak.txt`, `teljesitmeny/explain_m100_fejlec_legutobbi_adat.txt`, `teljesitmeny/explain_m100_idoablak.txt`. Ezen nem változtattunk; az index a hallgató döntése.

A háttérfolyamat nyugalmi futása a teljes betöltés után (minden beteg, az óránkénti mérésekkel együtt): medián 641,8, p95 703,7 ms (n = 20).

### NF4

A kiértékelés és a fő végpontok ideje minden lépcsőn mérve és itt dokumentálva (táblázat és ábra). A követelmény számszerű határt nem ad, ezért megfelelőségről nem állítunk semmit. A legnagyobb mért 95. percentilis a végpontoknál: 1037,2 ms (beteglista, 1000 beteg, vegyes kohorsz).

A háttérfolyamat zárásos futása (nem végpont) 1000 betegnél, vegyes kohorsz: medián 12231,9 ms (2000 elmulasztott alkalom, 1000 új riasztás egy futásban).

Ábrák: `abrak/valaszido_betegszam.png`, `abrak/hatterfolyamat_nyugalmi.png` (az adatbázis összes betegszáma szerint), `abrak/hatterfolyamat_zarassal.png`, `abrak/valaszido_meresszam.png`, `abrak/kiertekeles_meresszam.png`, `abrak/utasitasszam_beteglista.png`.
