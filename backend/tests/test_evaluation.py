"""A kiértékelés eszközei (backend/evaluation): a forgatókönyv-generátor és az
alapvonal. A hosszú futások (összevetés, teljesítménymérés) nem részei a
tesztkészletnek; itt csak egy forgatókönyv lejátszása fut ellenőrzésként."""

from datetime import UTC, datetime, time, timedelta

import pytest

from app.core.config import settings
from app.models import RuleType
from evaluation import scenarios
from evaluation.baseline import (
    BaselineFill,
    BaselineReading,
    baseline_signals,
    baseline_status,
    over_limit,
)
from evaluation.scenarios import (
    DAYS,
    ONSET_DIASTOLIC_MAX,
    ONSET_SYSTOLIC_MAX,
    TZ,
    all_scenarios,
    build,
    local,
)
from seed.demo import DEMO_RULES
from seed.questionnaires import WELLBEING_V1

LIMITS = {"systolic": {"max": 140}, "diastolic": {"max": 90}}


def over(reading) -> bool:
    return reading.systolic > ONSET_SYSTOLIC_MAX or reading.diastolic > ONSET_DIASTOLIC_MAX


def normal_band_max() -> int:
    return next(t.max for t in WELLBEING_V1.scoring_thresholds if t.band == "normal")


# -- a generátor ----------------------------------------------------------------


def test_generator_is_deterministic():
    assert all_scenarios() == all_scenarios()
    assert [s.key for s in all_scenarios()] == scenarios.KEYS


def test_frame_matches_the_application():
    assert TZ.key == settings.timezone
    window = next(p for t, _, p in DEMO_RULES if t is RuleType.WINDOW)
    # A kezdőpont határa = az időablakos szabály határa = az alapvonal határa.
    assert window["limits"] == {
        "systolic": {"max": ONSET_SYSTOLIC_MAX},
        "diastolic": {"max": ONSET_DIASTOLIC_MAX},
    }
    # A 30 napban nincs óraátállítás: minden nap 24 órás.
    noon = time(12, 0)
    assert {local(day, noon).utcoffset() for day in range(1, DAYS + 2)} == {
        local(1, noon).utcoffset()
    }


def test_background_is_under_every_limit():
    for reading in scenarios.background():
        assert 120 <= reading.systolic <= 128
        assert 76 <= reading.diastolic <= 82
    assert [r.day for r in scenarios.background()] == list(range(1, DAYS + 1))


def test_stable_patient():
    s = build("stabil")
    assert not any(over(r) for r in s.readings)
    assert {f.score for f in s.fills} == {2}
    assert s.onset is None


def test_single_outlier():
    s = build("kiugras")
    outliers = [r for r in s.readings if over(r)]
    assert [(r.day, r.systolic, r.diastolic) for r in outliers] == [(10, 152, 94)]
    assert s.onset == outliers[0].measured_at
    # A kiugrás a súlyos küszöbszabály (180) alatt marad.
    assert outliers[0].systolic <= 180


def test_slow_deterioration():
    s = build("romlas")
    late = [r for r in s.readings if r.day >= 12]
    # Naponta +2 Hgmm, ±1 zajjal: nem csökken, és a szakasz végére jóval magasabb.
    assert all(b.systolic >= a.systolic for a, b in zip(late, late[1:], strict=False))
    assert late[-1].systolic - late[0].systolic >= 2 * (len(late) - 1) - 2
    first = next(r for r in s.readings if over(r))
    assert s.onset == first.measured_at
    # A kezdőponttól minden mérés határon kívül, és 180 alatt.
    assert all(over(r) for r in s.readings if r.day >= first.day)
    assert max(r.systolic for r in s.readings) < 180


def test_missing_data_period():
    s = build("adathiany")
    days = {r.day for r in s.readings}
    assert set(range(1, DAYS + 1)) - days == set(range(13, 20))
    assert [f.day for f in s.fills] == [7, 21, 28]
    assert not any(over(r) for r in s.readings)
    assert s.onset == local(13, time(10, 0))


def test_worsening_questionnaire_with_stable_measurements():
    s = build("kerdoiv")
    scores = [f.score for f in s.fills]
    assert scores == [2, 3, 4, 5]
    # Mind a rendben sávban: a sávszabály nem jelezhet, csak a trend.
    assert max(scores) <= normal_band_max()
    assert not any(over(r) for r in s.readings)
    assert s.onset == s.fills[1].submitted_at


def test_corrected_measurement():
    s = build("javitas")
    wrong = next(r for r in s.readings if r.day == 12)
    assert wrong.systolic > 180
    (correction,) = s.corrections
    assert correction.target == wrong.label
    assert correction.recorded_at > wrong.recorded_at
    assert correction.systolic <= ONSET_SYSTOLIC_MAX
    assert correction.diastolic <= ONSET_DIASTOLIC_MAX
    assert s.onset == wrong.measured_at


# -- az alapvonal ---------------------------------------------------------------


def reading(label: str, hour: int, systolic: float, diastolic: float, recorded_hour=None):
    at = datetime(2026, 9, 1, hour, tzinfo=UTC)
    rec = datetime(2026, 9, 1, recorded_hour if recorded_hour is not None else hour, tzinfo=UTC)
    return BaselineReading(label, at, rec, {"systolic": systolic, "diastolic": diastolic})


@pytest.mark.parametrize(
    ("systolic", "diastolic", "expected"),
    [(140, 90, False), (141, 80, True), (120, 91, True), (140.5, 90, True), (120, 90, False)],
)
def test_limit_is_strict(systolic, diastolic, expected):
    assert over_limit({"systolic": systolic, "diastolic": diastolic}, LIMITS) is expected


def test_lower_bound():
    assert over_limit({"value": 3.9}, {"value": {"min": 4}})
    assert not over_limit({"value": 4}, {"value": {"min": 4}})


def test_every_crossing_is_one_signal_without_merging():
    readings = [
        reading("a", 1, 150, 95),  # két érték is határon kívül: egy jelzés
        reading("b", 2, 120, 80),
        reading("c", 3, 145, 85),
        reading("d", 4, 146, 85),
    ]
    assert [s.label for s in baseline_signals(readings, LIMITS)] == ["a", "c", "d"]


def test_signals_in_recording_order_and_correction_does_not_retract():
    readings = [
        reading("m12", 7, 186, 80, recorded_hour=7),
        reading("m12j", 7, 126, 80, recorded_hour=20),  # javítás: ugyanaz a mérési idő
        reading("m11", 6, 150, 80, recorded_hour=21),  # visszadátumozva, később rögzítve
    ]
    signals = baseline_signals(readings, LIMITS)
    assert [s.label for s in signals] == ["m12", "m11"]
    assert signals[0].at == readings[0].recorded_at


def test_baseline_status_follows_latest_measurement():
    readings = [reading("a", 1, 150, 95), reading("b", 5, 120, 80, recorded_hour=6)]
    at = datetime(2026, 9, 1, tzinfo=UTC)
    assert baseline_status(readings, LIMITS, at) == "nincs_jelzes"  # még nincs adat
    assert baseline_status(readings, LIMITS, at + timedelta(hours=2)) == "jelzes"
    assert baseline_status(readings, LIMITS, at + timedelta(hours=7)) == "nincs_jelzes"


def test_baseline_limits_come_from_the_rule_set():
    from evaluation.simulate import baseline_limits, baseline_score_limit

    assert baseline_limits() == LIMITS
    # A figyelmeztető sáv alsó határa a demókérdőívben.
    assert baseline_score_limit() == 6


def fill(label: str, hour: int, score: int) -> BaselineFill:
    return BaselineFill(label, datetime(2026, 9, 1, hour, tzinfo=UTC), score)


def test_questionnaire_score_limit_is_inclusive_and_every_fill_signals():
    fills = [fill("k1", 1, 5), fill("k2", 2, 6), fill("k3", 3, 11), fill("k4", 4, 4)]
    signals = baseline_signals([], LIMITS, fills, score_limit=6)
    assert [s.label for s in signals] == ["k2", "k3"]
    assert signals[0].values == {"pontszam": 6}
    # Pontszámhatár nélkül a kitöltés nem ad jelzést.
    assert baseline_signals([], LIMITS, fills) == []


def test_rising_scores_under_the_limit_give_no_signal():
    # Az 5. forgatókönyv: 2, 3, 4, 5 pont; az alapvonal trendet nem néz.
    fills = [fill(f"k{i}", i, score) for i, score in enumerate([2, 3, 4, 5], start=1)]
    assert baseline_signals([], LIMITS, fills, score_limit=6) == []


def test_measurement_and_fill_signals_are_merged_in_time_order():
    signals = baseline_signals([reading("m", 3, 150, 80)], LIMITS, [fill("k", 2, 7)], score_limit=6)
    assert [s.label for s in signals] == ["k", "m"]


def test_baseline_status_with_fills():
    at = datetime(2026, 9, 1, tzinfo=UTC)
    readings = [reading("m", 1, 120, 80)]
    fills = [fill("k", 2, 8), fill("k2", 4, 3)]
    assert baseline_status(readings, LIMITS, at + timedelta(hours=3), fills, 6) == "jelzes"
    assert baseline_status(readings, LIMITS, at + timedelta(hours=5), fills, 6) == "nincs_jelzes"


# -- egy forgatókönyv lejátszása a valódi szolgáltatásokon ----------------------


LETTER = {"severe": "S", "attention": "F", "no_data": "A", "handled": "K", "ok": "R"}

# A fő eredmények rögzített értékei (regressziós teszt): alapvonal-jelzés, motor-
# riasztás, ismételt aktiválódás, az első riasztás ideje, a napi státusz (1-30. nap).
# Ha a szabálymotor viselkedése változik, ez a teszt jelez, és a kiértékelési
# eredményeket (docs/kiertekeles) újra kell generálni. A teljes futás kb. 30 mp,
# a normál tesztkészlet része (a CI is futtatja).
GOLDEN = {
    "stabil": (0, 0, 0, None, "R" * 30),
    "kiugras": (1, 0, 0, None, "R" * 30),
    "romlas": (15, 1, 12, "2026-09-18T07:32:00+02:00", "R" * 17 + "F" * 13),
    "adathiany": (0, 1, 3, "2026-09-17T00:00:00+02:00", "R" * 12 + "A" * 4 + "F" * 14),
    "kerdoiv": (0, 1, 1, "2026-09-21T19:00:00+02:00", "R" * 20 + "F" * 10),
    "javitas": (1, 1, 0, "2026-09-12T07:32:00+02:00", "R" * 11 + "S" * 19),
}


@pytest.mark.parametrize("key", scenarios.KEYS)
def test_scenario_headline_results(db, key):
    from evaluation.simulate import run

    result = run(db, build(key))
    base, engine = result["alapvonal"], result["szabalymotor"]
    timeline = "".join(LETTER[s["statusz"]] for s in engine["statusz_naponta"])
    assert (
        base["jelzesek_szama"],
        engine["riasztasok_szama"],
        engine["ismetelt_aktivalodasok_szama"],
        engine["elso_riasztas"],
        timeline,
    ) == GOLDEN[key]
    # A közölt sor (docs/kiertekeles/forgatokonyvek/osszevetes.csv) teljes egészében
    # és a közölt napi státusz-idővonal is ugyanaz, mint amit a kód most ad.
    from evaluation.run_scenarios import COMPARISON_HEADER, comparison_row

    published = published_rows("osszevetes.csv")
    assert published[0] == COMPARISON_HEADER
    row = next(r for r in published[1:] if r[0] == str(result["forgatokonyv"]))
    assert row == [str(v) for v in comparison_row(result)]
    statuses = [
        r for r in published_rows("statusz_idovonal.csv")[1:] if r[0] == str(result["forgatokonyv"])
    ]
    assert [(r[2], r[3], r[4]) for r in statuses] == [
        (e["statusz"], " ".join(e["okok"]), b["statusz"])
        for e, b in zip(engine["statusz_naponta"], base["statusz_naponta"], strict=True)
    ]


def published_rows(name: str) -> list[list[str]]:
    import csv
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "docs" / "kiertekeles" / "forgatokonyvek" / name
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.reader(f))


def test_corrected_measurement_scenario_runs_on_the_real_services(db):
    from evaluation.simulate import run

    result = run(db, build("javitas"))
    base, engine = result["alapvonal"], result["szabalymotor"]
    assert base["jelzesek_szama"] == 1
    assert engine["riasztasok_szama"] == 1
    (alert,) = engine["riasztasok"]
    assert alert["szabaly_tipus"] == "threshold"
    assert alert["sulyossag"] == "severe"
    assert alert["felulvizsgalando"] is True
    assert [e["esemeny"] for e in alert["esemenyek"]] == ["created", "trigger_corrected"]
    corrected = alert["esemenyek"][1]
    assert [t["adat"] for t in corrected["kivalto_adatok"]] == ["m12", "m12j"]
    assert corrected["feltetel_teljesul"] is False
    assert len(engine["statusz_naponta"]) == DAYS
