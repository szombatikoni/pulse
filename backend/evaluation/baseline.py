"""Az alapvonal: egyszerű küszöbfigyelés (tiszta függvények, adatbázis nélkül).

A dolgozat 11. fejezete és az M1 07-es dokumentuma (5. rész) szerint:
- mérés: minden egyes mérés, amelynek bármelyik értéke a beteg határán kívül
  esik, egy jelzést ad (egy mérés legfeljebb egyet, akkor is, ha két értéke is
  átlépi). A határok ugyanazok a szótárak, mint a szabálymotor paraméterei
  ({"systolic": {"max": 140}, "diastolic": {"max": 90}}), és az összevetés is
  ugyanaz: a határ maga még rendben van (szigorú összehasonlítás);
- kérdőív: minden kitöltés, amelynek összpontszáma eléri a pontszámhatárt
  (a figyelmeztető sáv alsó határa), egy jelzést ad;
- nincs ismétlődési feltétel, időablak, összevonás, trend; elmaradt adatra nem
  jelez, mert nincs mihez határt kötnie.

Az adatok a beérkezésük sorrendjében jönnek: a javítás is egy beérkező mérés,
a korábbi jelzést nem vonja vissza.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class BaselineReading:
    label: str
    measured_at: datetime
    recorded_at: datetime
    values: Mapping[str, float]


@dataclass(frozen=True)
class BaselineFill:
    label: str
    submitted_at: datetime
    score: int


@dataclass(frozen=True)
class BaselineSignal:
    label: str
    at: datetime  # a jelzés ideje: a rögzítés (kitöltés) ideje
    values: Mapping[str, float]


def over_limit(values: Mapping[str, float], limits: Mapping[str, Mapping[str, float]]) -> bool:
    """Igaz, ha valamelyik érték a határon kívül esik (szigorúan)."""
    for component, limit in limits.items():
        value = values.get(component)
        if value is None:
            continue
        upper = limit.get("max")
        lower = limit.get("min")
        if upper is not None and value > upper:
            return True
        if lower is not None and value < lower:
            return True
    return False


def score_reaches(score: int, score_limit: int | None) -> bool:
    """Igaz, ha a kitöltés pontszáma eléri a határt (a határ maga már jelzés)."""
    return score_limit is not None and score >= score_limit


def baseline_signals(
    readings: Iterable[BaselineReading],
    limits: Mapping[str, Mapping[str, float]],
    fills: Iterable[BaselineFill] = (),
    score_limit: int | None = None,
) -> list[BaselineSignal]:
    """Az alapvonal jelzései (mérés és kitöltés) a beérkezés sorrendjében."""
    signals = [
        BaselineSignal(r.label, r.recorded_at, r.values)
        for r in readings
        if over_limit(r.values, limits)
    ]
    signals += [
        BaselineSignal(f.label, f.submitted_at, {"pontszam": f.score})
        for f in fills
        if score_reaches(f.score, score_limit)
    ]
    return sorted(signals, key=lambda s: (s.at, s.label))


def baseline_status(
    readings: Iterable[BaselineReading],
    limits: Mapping[str, Mapping[str, float]],
    at: datetime,
    fills: Iterable[BaselineFill] = (),
    score_limit: int | None = None,
) -> str:
    """Az alapvonal „státusza" egy időpontban: a legutóbbi már beérkezett mérés
    (mérési idő, azon belül rögzítés szerint) határon kívül van-e, vagy a
    legutóbbi kitöltés eléri-e a pontszámhatárt. Értéke "jelzes" vagy
    "nincs_jelzes"; adathiányt nem ismer."""
    known = [r for r in readings if r.recorded_at <= at]
    if known:
        latest = max(known, key=lambda r: (r.measured_at, r.recorded_at))
        if over_limit(latest.values, limits):
            return "jelzes"
    filled = [f for f in fills if f.submitted_at <= at]
    if filled and score_reaches(max(filled, key=lambda f: f.submitted_at).score, score_limit):
        return "jelzes"
    return "nincs_jelzes"
