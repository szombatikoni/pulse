"""A hat mesterséges beteg-forgatókönyv (tiszta adat, adatbázis nélkül).

Megszerkesztett bemutató esetek (docs/kiertekeles/FORGATOKONYVEK.md): mindegyik
egy-egy szabályt emel ki, az értékek a szabályok paramétereihez képest vannak
megválasztva (a 152 és a romlás 180 alatt, a pontszámok a sávhatár alatt, a 186
180 felett), így a késések a paraméterekből determinisztikusan következnek.

Közös keret minden forgatókönyvben:
- egy beteg, 30 nap: 1. nap = 2026. szeptember 1. (Europe/Budapest), a 30. nap
  szeptember 30.; óraátállítás nincs a szakaszban;
- napi vérnyomásmérés helyi 07:30-kor, rögzítés két perccel később; a háttér
  értékei rögzített véletlenmaggal (BACKGROUND_SEED) készülnek: szisztolés
  120 és 128, diasztolés 76 és 82 között, így mind határ alatti;
- heti „Közérzet" kitöltés a 7., 14., 21. és 28. napon 19:00-kor, alapból
  2 pontos válaszokkal (rendben sáv: 0 és 5 között);
- a forgatókönyv csak ettől eltérő elemeket ad hozzá vagy hagy el.

A kezdőpont (onset) az az időpont, amelyhez a jelzés késését mérjük; a
forgatókönyvenkénti meghatározás a SCENARIO_NOTES-ban és a dokumentumban van.
"""

import random
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Budapest")
START = date(2026, 9, 1)
DAYS = 30
BACKGROUND_SEED = 20260901

MEASURE_AT = time(7, 30)
RECORD_DELAY = timedelta(minutes=2)
FILL_AT = time(19, 0)
FILL_DAYS = (7, 14, 21, 28)

# A kezdőpont meghatározásához használt határ (a 3. forgatókönyvben az első
# ilyen érték a kezdőpont). Megegyezik az időablakos szabály határaival és így
# az alapvonaléval; ezt teszt ellenőrzi.
ONSET_SYSTOLIC_MAX = 140
ONSET_DIASTOLIC_MAX = 90

DIZZINESS_SCORE = {"never": 0, "rarely": 2, "daily": 5}


def local(day: int, at: time) -> datetime:
    """A forgatókönyv `day`. napjának (1-től) helyi időpontja."""
    return datetime.combine(START + timedelta(days=day - 1), at, tzinfo=TZ)


@dataclass(frozen=True)
class Reading:
    """Egy vérnyomásmérés: a mérés napja és helyi ideje, értékei."""

    day: int
    systolic: int
    diastolic: int
    at: time = MEASURE_AT

    @property
    def label(self) -> str:
        return f"m{self.day:02d}"

    @property
    def measured_at(self) -> datetime:
        return local(self.day, self.at)

    @property
    def recorded_at(self) -> datetime:
        return self.measured_at + RECORD_DELAY


@dataclass(frozen=True)
class Fill:
    """Egy „Közérzet" kitöltés: alvás 1-5 (5 a jó), fáradtság 1-5 (1 a jó), szédülés."""

    day: int
    sleep: int
    fatigue: int
    dizziness: str
    at: time = FILL_AT

    @property
    def label(self) -> str:
        return f"k{self.day:02d}"

    @property
    def submitted_at(self) -> datetime:
        return local(self.day, self.at)

    @property
    def score(self) -> int:
        """A pontszám a demókérdőív szabálya szerint (seed/questionnaires.py)."""
        return (5 - self.sleep) + (self.fatigue - 1) + DIZZINESS_SCORE[self.dizziness]


@dataclass(frozen=True)
class Correction:
    """Egy korábbi mérés javítása (a beteg utólag írja át az értéket)."""

    day: int
    at: time
    target: str  # a javított mérés címkéje (Reading.label)
    systolic: int
    diastolic: int

    @property
    def label(self) -> str:
        return f"{self.target}j"

    @property
    def recorded_at(self) -> datetime:
        return local(self.day, self.at)


@dataclass
class Scenario:
    number: int
    key: str
    name: str
    readings: list[Reading]
    fills: list[Fill]
    corrections: list[Correction] = field(default_factory=list)
    onset: datetime | None = None
    onset_note: str = ""


SCENARIO_NOTES = {
    "stabil": (
        "Minden mérés határ alatt, minden kitöltés 2 pont. Kezdőpont nincs: itt "
        "minden jelzés téves jelzés volna."
    ),
    "kiugras": (
        "A 10. napon egyetlen 152/94 Hgmm-es mérés, előtte és utána a háttér. "
        "Kezdőpont: a kiugró mérés ideje (10. nap 07:30)."
    ),
    "romlas": (
        "A 12. naptól a szisztolés naponta 2 Hgmm-rel nő (132-ről, ±1 Hgmm "
        "zajjal; a 30. napon 168 körül, 180 alatt), a diasztolés kétnaponta 1-gyel "
        "(82-ről). Kezdőpont: az első 140/90 feletti mérés ideje."
    ),
    "adathiany": (
        "A 13. és a 19. nap között (7 nap) nincs mérés, és a 14. napi kitöltés "
        "is elmarad; a 20. naptól a mérések folytatódnak. Kezdőpont: az első "
        "elmaradt mérés határideje (13. nap 10:00)."
    ),
    "kerdoiv": (
        "A mérések a háttér szerint stabilak; a heti kitöltések pontszáma "
        "2, 3, 4, 5 (mind a rendben sávban, 0 és 5 között). Kezdőpont: az első "
        "romló kitöltés (14. nap 19:00, 2 pont után 3)."
    ),
    "javitas": (
        "A 12. napon a beteg 186/88 Hgmm-et rögzít (elírás), a 13. napon 08:00-kor "
        "javítja a valódi (háttér) értékre. Kezdőpont: a hibás mérés ideje "
        "(12. nap 07:30)."
    ),
}


def background() -> list[Reading]:
    """A közös háttér: 30 napi, határ alatti mérés, rögzített véletlenmaggal."""
    rng = random.Random(BACKGROUND_SEED)
    return [
        Reading(day, 124 + rng.randint(-4, 4), 79 + rng.randint(-3, 3))
        for day in range(1, DAYS + 1)
    ]


def standard_fills() -> list[Fill]:
    """Heti kitöltés 2 ponttal: alvás 4 (1 pont), fáradtság 2 (1 pont), szédülés nincs."""
    return [Fill(day, 4, 2, "never") for day in FILL_DAYS]


def _replace(readings: list[Reading], new: Reading) -> list[Reading]:
    return [new if r.day == new.day else r for r in readings]


def _first_over_limit(readings: list[Reading]) -> datetime | None:
    for reading in readings:
        if reading.systolic > ONSET_SYSTOLIC_MAX or reading.diastolic > ONSET_DIASTOLIC_MAX:
            return reading.measured_at
    return None


def build(key: str) -> Scenario:
    """Egy forgatókönyv adatai; minden hívás ugyanazt adja (determinisztikus)."""
    readings = background()
    fills = standard_fills()
    note = SCENARIO_NOTES[key]
    if key == "stabil":
        return Scenario(1, key, "Stabil beteg", readings, fills, onset_note=note)
    if key == "kiugras":
        readings = _replace(readings, Reading(10, 152, 94))
        return Scenario(
            2,
            key,
            "Egyszeri kiugrás",
            readings,
            fills,
            onset=local(10, MEASURE_AT),
            onset_note=note,
        )
    if key == "romlas":
        rng = random.Random(BACKGROUND_SEED + 3)
        readings = [
            r
            if r.day < 12
            else Reading(r.day, 132 + 2 * (r.day - 12) + rng.randint(-1, 1), 82 + (r.day - 12) // 2)
            for r in readings
        ]
        return Scenario(
            3,
            key,
            "Lassú romlás",
            readings,
            fills,
            onset=_first_over_limit(readings),
            onset_note=note,
        )
    if key == "adathiany":
        readings = [r for r in readings if not 13 <= r.day <= 19]
        fills = [f for f in fills if f.day != 14]
        return Scenario(
            4,
            key,
            "Adathiányos időszak",
            readings,
            fills,
            onset=local(13, time(10, 0)),
            onset_note=note,
        )
    if key == "kerdoiv":
        fills = [
            Fill(7, 4, 2, "never"),  # 1 + 1 + 0 = 2
            Fill(14, 4, 3, "never"),  # 1 + 2 + 0 = 3
            Fill(21, 3, 3, "never"),  # 2 + 2 + 0 = 4
            Fill(28, 3, 4, "never"),  # 2 + 3 + 0 = 5
        ]
        return Scenario(
            5,
            key,
            "Romló kérdőív stabil mérések mellett",
            readings,
            fills,
            onset=local(14, FILL_AT),
            onset_note=note,
        )
    if key == "javitas":
        true_value = next(r for r in readings if r.day == 12)
        readings = _replace(readings, Reading(12, 186, true_value.diastolic))
        correction = Correction(13, time(8, 0), "m12", true_value.systolic, true_value.diastolic)
        return Scenario(
            6,
            key,
            "Utólag javított mérés",
            readings,
            fills,
            [correction],
            onset=local(12, MEASURE_AT),
            onset_note=note,
        )
    raise KeyError(key)


KEYS = ["stabil", "kiugras", "romlas", "adathiany", "kerdoiv", "javitas"]


def all_scenarios() -> list[Scenario]:
    return [build(key) for key in KEYS]
