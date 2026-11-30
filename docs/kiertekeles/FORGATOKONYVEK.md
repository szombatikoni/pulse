# A kiértékelés forgatókönyvei és beállítása

> A PULSE demonstrációs rendszer, kizárólag mesterséges adatokkal működik, nem
> orvostechnikai eszköz, és nem pótolja az orvosi döntést. A forgatókönyvek a
> szoftver viselkedését vizsgálják, nem klinikai validálás.

A forgatókönyvek megszerkesztett bemutató esetek: mindegyik egy-egy szabályt
(vagy annak hiányát) emeli ki. Az értékek a szabályok paramétereihez képest
vannak megválasztva: a 152-es kiugrás és a lassú romlás 180 alatt marad, a
kérdőív pontszámai a figyelmeztető sáv határa alatt, a 186-os elírás 180 felett.
A késések ezért a paraméterekből determinisztikusan következnek (a levezetés az
EREDMENYEK.md-ben); a forgatókönyvek a szoftver tervezett viselkedését mutatják
meg, nem statisztikai mintát. A kód: `backend/evaluation/scenarios.py` (adatok),
`backend/evaluation/simulate.py` (lejátszás), `backend/evaluation/baseline.py`
(alapvonal).

## Közös keret

- Egy forgatókönyv = egy mesterséges beteg, 30 nap: az 1. nap 2026. szeptember
  1., a 30. nap szeptember 30. (Europe/Budapest; a szakaszban nincs
  óraátállítás).
- Mérés: vérnyomás naponta helyi 07:30-kor, rögzítés 07:32-kor. A háttér értékei
  rögzített véletlenmaggal (20260901) készülnek, minden forgatókönyvben
  ugyanazok: szisztolés 120 és 128, diasztolés 76 és 82 Hgmm között.
- Kérdőív: „Közérzet" (a demókérdőív, 0 és 13 pont között; sávok: 0-5 rendben,
  6-10 figyelmeztető, 11-13 kritikus), kitöltés a 7., 14., 21. és 28. napon
  19:00-kor, alapból 2 ponttal.
- Követési terv: vérnyomás naponta 10:00-ig, kérdőív hetente (az 1. naptól
  számított hét utolsó napján 20:00-ig).
- Szabálykészlet (a szabálymotoré, a demóadatokéval azonos, `seed/demo.py`
  DEMO_RULES; a 07-es működési szabályok 5. része szerint):
  1. küszöb: szisztolés > 180, súlyos;
  2. időablak: legalább 3 mérés > 140/90 7 napon belül, közepes;
  3. kérdőív: figyelmeztető vagy kritikus sáv, közepes;
  4. kérdőív: kritikus sáv, súlyos;
  5. kérdőív: romló trend 3 kitöltésen át, közepes;
  6. elmaradt adat: 2 egymást követő elmulasztott vérnyomás-alkalom, közepes.
- Alapvonal (egyszerű küszöbfigyelés), a dolgozat 11. fejezete szerint („minden
  határátlépésre külön riasztást ad; a kérdőívnél is csak egy pontszámhatárt
  néz”):
  - mérés: minden mérés, amelynek szisztolés értéke 140 felett vagy diasztolés
    értéke 90 felett van, egy jelzést ad a rögzítés idején. A határok a
    szabálymotor 2. szabályáéi (ugyanazok a számok, amelyekkel a motor a mérést
    határsértőnek látja). Eltérés az M1-től: a 07-es dokumentum 5. része csak a
    szisztolés 140-es határát írja; a diasztolés határ itt a motor határaival
    való egyezés miatt van benne. A forgatókönyvek jelzésszámán ez nem változtat
    (a diasztolés 90 feletti értékek mindegyike mellett a szisztolés is 140
    felett van);
  - kérdőív: minden kitöltés, amelynek pontszáma eléri a 6 pontot (a 3. szabály
    legalsó sávjának, a figyelmeztető sávnak az alsó határa a demókérdőívben),
    egy jelzést ad;
  - elmaradt adatra nem jelez, mert nincs mihez határt kötnie; ismétlődési
    feltétel, időablak, összevonás és trend nincs. A javítás a beérkező mérések
    egyike, a korábbi jelzést nem vonja vissza. Az alapvonal „státusza” egy
    időpontban: a legutóbbi mérés határon kívül van-e, vagy a legutóbbi kitöltés
    eléri-e a pontszámhatárt (jelzés / nincs jelzés).
- Szabálymotor: a valódi alkalmazáskód (rögzítés, kitöltés, javítás,
  háttérfolyamat, státusz) szimulált idővel. A háttérfolyamat óránként fut (a
  worker alapbeállítása), a státusz naponta 23:00-kor rögzül. Orvosi
  beavatkozás (megtekintés, lezárás) egyik forgatókönyvben sincs: a riasztások
  a szakasz végéig nyitva maradnak.
- Késés: az első jelzés (alapvonal) vagy az első riasztás (szabálymotor) ideje
  mínusz a forgatókönyv kezdőpontja, órában.

## A hat forgatókönyv

| # | Forgatókönyv | Mi tér el a háttértől | Kezdőpont |
|---|---|---|---|
| 1 | Stabil beteg | semmi | nincs (minden jelzés téves volna) |
| 2 | Egyszeri kiugrás | a 10. napon egyetlen 152/94 Hgmm-es mérés | a kiugró mérés (10. nap 07:30) |
| 3 | Lassú romlás | a 12. naptól a szisztolés naponta 2-vel nő 132-ről (±1 zaj, 30. nap kb. 168, 180 alatt), a diasztolés kétnaponta 1-gyel 82-ről | az első 140/90 feletti mérés |
| 4 | Adathiányos időszak | a 13. és 19. nap között nincs mérés, a 14. napi kitöltés elmarad; a 20. naptól folytatódik | az első elmaradt mérés határideje (13. nap 10:00) |
| 5 | Romló kérdőív stabil mérések mellett | a kitöltések pontszáma 2, 3, 4, 5 (mind a rendben sávban) | az első romló kitöltés (14. nap 19:00) |
| 6 | Utólag javított mérés | a 12. napon 186/88 rögzül (elírás), a 13. napon 08:00-kor a beteg a valódi értékre javítja | a hibás mérés (12. nap 07:30) |

A kezdőpont a 3. forgatókönyvben az adatokból adódik (az első 140/90 feletti
mérés); a többiben rögzített.

## Futtatás

```
docker exec pulse-e2e-db-1 psql -U pulse -d postgres -c "CREATE DATABASE pulse_eval"
cd backend
uv run python -m evaluation.run_scenarios
```

Az adatbázis: `EVAL_DATABASE_URL`, alapból
`postgresql+psycopg://pulse:pulse@127.0.0.1:5432/pulse_eval`. Minden
forgatókönyv egy visszagörgetett tranzakcióban fut, így az adatbázisban nem
marad nyoma, és az ismételt futás bitre azonos eredményt ad.
