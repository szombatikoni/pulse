"""Egy forgatókönyv lejátszása a valódi alkalmazáskódon, szimulált idővel.

Nem saját szabálymotor: a mérés a record_measurement, a kitöltés a
submit_questionnaire, a javítás a correct_measurement, a háttérfolyamat a
run_occurrence_check, a státusz a compute_status útján megy, mindegyik a
szimulált időponttal (`now`), ahogy a tesztek és a demóadat is használják.

Az idő menete: óránként egy háttérfolyamat-futás (a worker alapbeállítása,
OCCURRENCE_CHECK_INTERVAL_SECONDS = 3600), közben a forgatókönyv eseményei a
saját idejükön; azonos időpontban előbb a háttérfolyamat fut. A státusz minden
nap helyi 23:00-kor kerül rögzítésre. Orvosi beavatkozás (megtekintés,
lezárás) egyik forgatókönyvben sincs, így a riasztások a szakasz végéig nyitva
maradnak.

A kimenetben nincs UUID: minden adat a forgatókönyvbeli címkéjével szerepel
(m12 = a 12. napi mérés, m12j = a javítása, k14 = a 14. napi kitöltés,
alkalom m13 = a 13. napi vérnyomás-alkalom), így két futás eredménye bitre azonos.
"""

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import (
    Alert,
    Assignment,
    AssignmentOccurrence,
    AssignmentTarget,
    DoctorPatient,
    Frequency,
    NotificationDelivery,
    OccurrenceStatus,
    RuleType,
    UserRole,
)
from app.services.alerts import explain_alert
from app.services.measurements import correct_measurement, get_type_by_code, record_measurement
from app.services.occurrences import missed_from, run_occurrence_check
from app.services.questionnaires import (
    assign_questionnaire,
    create_template,
    current_version,
    submit_questionnaire,
)
from app.services.rules import create_rule
from app.services.status import compute_status
from app.services.tasks import assign_measurement
from app.services.users import create_user
from evaluation.baseline import (
    BaselineFill,
    BaselineReading,
    baseline_signals,
    baseline_status,
)
from evaluation.scenarios import DAYS, START, TZ, Scenario, local
from seed.demo import DEMO_RULES
from seed.questionnaires import WELLBEING_CODE, WELLBEING_NAME, WELLBEING_V1
from seed.reference import seed_measurement_types

TICK = timedelta(hours=1)
STATUS_AT = time(23, 0)
PASSWORD = "kiertekeles-csak-helyi-2026"

# A szabályok rövid neve a DEMO_RULES sorrendjében (a kimenethez).
RULE_NAMES = [
    "küszöb >180 (súlyos)",
    "időablak 3x >140/90 7 napon belül (közepes)",
    "kérdőív figyelmeztető vagy kritikus sáv (közepes)",
    "kérdőív kritikus sáv (súlyos)",
    "kérdőív romló trend 3 kitöltésen át (közepes)",
    "elmaradt vérnyomás 2 egymást követő alkalommal (közepes)",
]


def baseline_limits() -> dict[str, dict[str, float]]:
    """Az alapvonal határai: a szabálykészlet időablakos szabályának határai
    (ugyanazok a számok, amelyekkel a szabálymotor a mérést határsértőnek látja)."""
    for rule_type, _severity, params in DEMO_RULES:
        if rule_type is RuleType.WINDOW:
            return params["limits"]
    raise LookupError("nincs időablakos szabály")


def baseline_score_limit() -> int:
    """Az alapvonal pontszámhatára: a szabálykészlet első kérdőív-sávszabályának
    (figyelmeztető vagy kritikus sáv) legalsó sávhatára a demókérdőívben. A
    WELLBEING_V1-ben a figyelmeztető sáv 6-tól kezdődik."""
    for rule_type, _severity, params in DEMO_RULES:
        if rule_type is RuleType.QUESTIONNAIRE and params.get("bands"):
            return min(
                int(t.min) for t in WELLBEING_V1.scoring_thresholds if t.band in params["bands"]
            )
    raise LookupError("nincs kérdőív-sávszabály")


def iso(at: datetime) -> str:
    return at.astimezone(TZ).isoformat()


def day_of(at: datetime) -> int:
    return (at.astimezone(TZ).date() - START).days + 1


def hours_between(start: datetime | None, end: datetime | None) -> float | None:
    if start is None or end is None:
        return None
    return round((end - start).total_seconds() / 3600, 2)


@dataclass
class _Context:
    patient_id: uuid.UUID
    patient_user_id: uuid.UUID
    rule_index: dict[uuid.UUID, int]
    question_ids: list[str]
    labels: dict[uuid.UUID, str] = field(default_factory=dict)
    measurement_ids: dict[str, uuid.UUID] = field(default_factory=dict)


def _setup(db: Session, scenario: Scenario) -> _Context:
    seed_measurement_types(db)
    before = local(1, time(0, 0)) - timedelta(days=2)
    doctor = create_user(
        db,
        email=f"orvos.{scenario.key}@kiertekeles.example",
        password=PASSWORD,
        role=UserRole.DOCTOR,
        name="Dr. Kiértékelés",
    )
    patient = create_user(
        db,
        email=f"beteg.{scenario.key}@kiertekeles.example",
        password=PASSWORD,
        role=UserRole.PATIENT,
        name=f"{scenario.number}. forgatókönyv",
        birth_date=date(1960, 1, 1),
    )
    assert doctor.doctor_profile is not None and patient.patient_profile is not None
    patient_id = patient.patient_profile.id
    db.add(
        DoctorPatient(doctor_id=doctor.doctor_profile.id, patient_id=patient_id, valid_from=before)
    )
    template = create_template(
        db, code=WELLBEING_CODE, name=WELLBEING_NAME, created_by=doctor.id, spec=WELLBEING_V1
    )
    assign_measurement(
        db,
        patient_id=patient_id,
        measurement_type=get_type_by_code(db, "blood_pressure"),
        assigned_by=doctor.id,
        start_date=START,
        frequency=Frequency.DAILY,
        due_time=time(10, 0),
        suggested_time=time(7, 30),
    )
    assign_questionnaire(
        db,
        patient_id=patient_id,
        template=template,
        assigned_by=doctor.id,
        start_date=START,
        frequency=Frequency.WEEKLY,
        due_time=time(20, 0),
    )
    rule_index = {}
    for i, (rule_type, severity, params) in enumerate(DEMO_RULES):
        rule = create_rule(
            db,
            patient_id=patient_id,
            created_by=doctor.id,
            rule_type=rule_type,
            params=params,
            severity=severity,
            created_at=before + timedelta(minutes=i),
        )
        rule_index[rule.id] = i
    db.commit()
    questions = [str(q.id) for q in current_version(db, template.id).questions]
    return _Context(patient_id, patient.id, rule_index, questions)


def _events(scenario: Scenario) -> list[tuple[datetime, int, str, Any]]:
    """Az események időrendben; azonos időpontban a háttérfolyamat (0) előbb."""
    events: list[tuple[datetime, int, str, Any]] = []
    tick = local(1, time(0, 0))
    end = local(DAYS, time(0, 0)) + timedelta(days=1)
    while tick <= end:
        events.append((tick, 0, "tick", None))
        tick += TICK
    for day in range(1, DAYS + 1):
        events.append((local(day, STATUS_AT), 1, "status", day))
    for reading in scenario.readings:
        events.append((reading.recorded_at, 2, "reading", reading))
    for fill in scenario.fills:
        events.append((fill.submitted_at, 2, "fill", fill))
    for correction in scenario.corrections:
        events.append((correction.recorded_at, 2, "correction", correction))
    events.sort(key=lambda e: (e[0], e[1]))
    return events


def _occurrence_label(db: Session, occurrence_id: uuid.UUID) -> str:
    occurrence = db.get(AssignmentOccurrence, occurrence_id)
    assert occurrence is not None
    kind = "m" if occurrence.assignment.target_kind is AssignmentTarget.MEASUREMENT else "k"
    return f"alkalom {kind}{day_of(occurrence.due_at):02d}"


def _alerts(db: Session, ctx: _Context) -> list[dict[str, Any]]:
    alerts = db.scalars(
        select(Alert)
        .where(Alert.patient_id == ctx.patient_id)
        .options(selectinload(Alert.events))
        .execution_options(populate_existing=True)
    ).all()
    out = []
    for alert in sorted(alerts, key=lambda a: (a.created_at, ctx.rule_index[a.rule_id])):
        index = ctx.rule_index[alert.rule_id]
        events = []
        for explanation in explain_alert(db, alert):
            event = explanation.event
            version = explanation.version
            triggers = []
            for trigger in explanation.triggers:
                if trigger.measurement is not None:
                    m = trigger.measurement
                    values = {v.component.code: v.value for v in m.values}
                    triggers.append(
                        {
                            "adat": ctx.labels[m.id],
                            "ertekek": values,
                            "hatarsertes": [
                                f"{v.component} {v.value:g} > {v.limit:g}"
                                if v.bound == "max"
                                else f"{v.component} {v.value:g} < {v.limit:g}"
                                for v in trigger.violations
                            ],
                        }
                    )
                elif trigger.submission is not None:
                    triggers.append(
                        {
                            "adat": ctx.labels[trigger.submission.id],
                            "pontszam": trigger.submission.total_score,
                            "sav": trigger.band,
                        }
                    )
                elif trigger.occurrence is not None:
                    occ = trigger.occurrence.occurrence
                    triggers.append(
                        {
                            "adat": _occurrence_label(db, occ.id),
                            "hatarido": iso(occ.due_at),
                            "allapot": occ.status.value,
                        }
                    )
            events.append(
                {
                    "esemeny": event.event_type.value,
                    "ido": iso(event.created_at),
                    "szabalyverzio": (
                        {
                            "verzio": version.version_no,
                            "tipus": version.rule_type.value,
                            "sulyossag": version.severity.value,
                            "parameterek": version.params,
                        }
                        if version is not None
                        else None
                    ),
                    "kivalto_adatok": triggers,
                    "feltetel_teljesul": event.condition_met,
                }
            )
        events.sort(key=lambda e: e["ido"])
        out.append(
            {
                "szabaly": index + 1,
                "szabaly_nev": RULE_NAMES[index],
                "szabaly_tipus": DEMO_RULES[index][0].value,
                "keletkezett": iso(alert.created_at),
                "nap": day_of(alert.created_at),
                "sulyossag": alert.severity.value,
                "allapot": alert.status.value,
                "felulvizsgalando": alert.needs_review,
                "esemenyek": events,
            }
        )
    return out


def run(db: Session, scenario: Scenario) -> dict[str, Any]:
    """A forgatókönyv lejátszása; a hívó a végén visszagörgeti a tranzakciót."""
    ctx = _setup(db, scenario)
    limits = baseline_limits()
    score_limit = baseline_score_limit()
    baseline_readings: list[BaselineReading] = []
    baseline_fills: list[BaselineFill] = []
    engine_status: list[dict[str, Any]] = []
    base_status: list[dict[str, Any]] = []
    missed_total = 0

    for at, _order, kind, payload in _events(scenario):
        if kind == "tick":
            missed_total += run_occurrence_check(db, now=at).missed
        elif kind == "reading":
            values = {"systolic": payload.systolic, "diastolic": payload.diastolic}
            measurement, _ = record_measurement(
                db,
                patient_id=ctx.patient_id,
                type_code="blood_pressure",
                values=values,
                measured_at=payload.measured_at,
                now=payload.recorded_at,
            )
            ctx.labels[measurement.id] = payload.label
            ctx.measurement_ids[payload.label] = measurement.id
            baseline_readings.append(
                BaselineReading(payload.label, payload.measured_at, payload.recorded_at, values)
            )
        elif kind == "fill":
            q_sleep, q_fatigue, q_dizziness = ctx.question_ids
            submission, _ = submit_questionnaire(
                db,
                patient_id=ctx.patient_id,
                template_code=WELLBEING_CODE,
                answers={
                    q_sleep: payload.sleep,
                    q_fatigue: payload.fatigue,
                    q_dizziness: payload.dizziness,
                },
                now=at,
            )
            assert submission.total_score == payload.score, (submission.total_score, payload)
            ctx.labels[submission.id] = payload.label
            baseline_fills.append(BaselineFill(payload.label, at, submission.total_score))
        elif kind == "correction":
            values = {"systolic": payload.systolic, "diastolic": payload.diastolic}
            original = ctx.measurement_ids[payload.target]
            correction, _ = correct_measurement(
                db,
                patient_id=ctx.patient_id,
                measurement_id=original,
                values=values,
                actor_id=ctx.patient_user_id,
                now=at,
            )
            ctx.labels[correction.id] = payload.label
            measured = next(r for r in baseline_readings if r.label == payload.target).measured_at
            baseline_readings.append(BaselineReading(payload.label, measured, at, values))
        elif kind == "status":
            result = compute_status(db, ctx.patient_id, now=at)
            engine_status.append(
                {
                    "nap": payload,
                    "statusz": result.status.value,
                    "okok": [r.code for r in result.reasons],
                }
            )
            base_status.append(
                {
                    "nap": payload,
                    "statusz": baseline_status(
                        baseline_readings, limits, at, baseline_fills, score_limit
                    ),
                }
            )
        db.commit()

    alerts = _alerts(db, ctx)
    alert_ids = list(db.scalars(select(Alert.id).where(Alert.patient_id == ctx.patient_id)).all())
    deliveries = (
        db.scalar(
            select(func.count())
            .select_from(NotificationDelivery)
            .where(NotificationDelivery.alert_id.in_(alert_ids))
        )
        if alert_ids
        else 0
    )
    missed = [
        {"adat": _occurrence_label(db, o.id), "lezarva": iso(missed_from(o))}
        for o in db.scalars(
            select(AssignmentOccurrence)
            .join(Assignment)
            .where(
                Assignment.patient_id == ctx.patient_id,
                AssignmentOccurrence.status == OccurrenceStatus.MISSED,
            )
            .order_by(AssignmentOccurrence.due_at)
        )
    ]
    signals = baseline_signals(baseline_readings, limits, baseline_fills, score_limit)
    result = _summary(
        scenario, alerts, deliveries, missed_total, engine_status, signals, base_status
    )
    result["szabalymotor"]["elmulasztott_alkalmak"] = missed
    result["alapvonal"]["meres_hatarok"] = limits
    result["alapvonal"]["pontszamhatar"] = score_limit
    return result


def _summary(
    scenario: Scenario,
    alerts: list[dict[str, Any]],
    deliveries: int,
    missed_total: int,
    engine_status: list[dict[str, Any]],
    signals: list,
    base_status: list[dict[str, Any]],
) -> dict[str, Any]:
    onset = scenario.onset
    first_alert = datetime.fromisoformat(alerts[0]["keletkezett"]) if alerts else None
    first_signal = signals[0].at if signals else None
    retriggers = sum(1 for a in alerts for e in a["esemenyek"] if e["esemeny"] == "re_triggered")
    corrected = sum(
        1 for a in alerts for e in a["esemenyek"] if e["esemeny"] == "trigger_corrected"
    )
    non_ok = [s for s in engine_status if s["statusz"] != "ok"]
    # Adathiány státuszú nap: maga a státusz no_data. Ettől külön: azok a napok,
    # amikor az okok között elmulasztott alkalom is van (akkor is, ha a státuszt
    # egy nyitott riasztás Figyelemre emeli).
    no_data = [s["nap"] for s in engine_status if s["statusz"] == "no_data"]
    missed_reason = [s["nap"] for s in engine_status if "missed_occurrence" in s["okok"]]
    return {
        "forgatokonyv": scenario.number,
        "kulcs": scenario.key,
        "nev": scenario.name,
        "leiras": scenario.onset_note,
        "kezdopont": iso(onset) if onset else None,
        "alapvonal": {
            "jelzesek_szama": len(signals),
            "ertesitesek_szama": len(signals),
            "elso_jelzes": iso(first_signal) if first_signal else None,
            "kesleltetes_ora": hours_between(onset, first_signal),
            "adathiany_felismerve": False,
            "kerdoiv_trend_felismerve": False,
            "jelzesek": [
                {"adat": s.label, "ido": iso(s.at), "ertekek": dict(s.values)} for s in signals
            ],
            "statusz_naponta": base_status,
        },
        "szabalymotor": {
            "riasztasok_szama": len(alerts),
            "ismetelt_aktivalodasok_szama": retriggers,
            "javitas_esemenyek_szama": corrected,
            "email_ertesitesek_szama": deliveries,
            "elmulasztott_alkalmak_szama": missed_total,
            "elso_riasztas": iso(first_alert) if first_alert else None,
            "kesleltetes_ora": hours_between(onset, first_alert),
            "elso_nem_rendben_statusz_nap": non_ok[0]["nap"] if non_ok else None,
            "adathiany_statusz_napjai": no_data,
            "elmulasztott_alkalom_ok_napjai": missed_reason,
            "adathiany_felismerve": any(
                a["szabaly_tipus"] == RuleType.MISSING_DATA.value for a in alerts
            ),
            "kerdoiv_trend_felismerve": any(
                "trend_count" in DEMO_RULES[a["szabaly"] - 1][2] for a in alerts
            ),
            "riasztasok": alerts,
            "statusz_naponta": engine_status,
        },
    }
