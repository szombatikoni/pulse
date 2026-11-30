"""A Riasztások oldal végpontja (GET /api/alerts): az SQL-utasítások száma ne
nőjön a riasztások számával (N+1 lekérdezés), és a lista sorai ugyanazt a
magyarázatot adják, mint a beteg riasztásai (GET /api/patients/{id}/alerts,
amely riasztásonként külön magyaráz).

Minden beteg ugyanazt a forgatókönyvet kapja, hogy a riasztás minden kiváltó-
fajtája szerepeljen: küszöbriasztás ismételt aktiválódással és javított
kiváltóval (mérés), kérdőív-sávriasztás (kitöltés), elmaradt adat riasztás
(alkalom), és egy felelőshöz rendelés (szereplő és felelős neve).
"""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import event

from app.core.security import create_access_token
from app.models import Frequency, RuleType, Severity
from app.services.alerts import assign_alert
from app.services.measurements import correct_measurement, get_type_by_code
from app.services.occurrences import run_occurrence_check
from app.services.questionnaires import (
    assign_questionnaire,
    create_template,
    current_version,
    submit_questionnaire,
)
from app.services.rules import create_rule
from app.services.tasks import assign_measurement
from seed.questionnaires import WELLBEING_CODE, WELLBEING_NAME, WELLBEING_V1
from tests.factories import assign, make_doctor, make_patient, make_threshold_rule, record_bp


def auth(user):
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.fixture
def template(db, measurement_types):
    creator = make_doctor(db, email="kerdoiv@test.example", name="Dr. Kérdőív")
    return create_template(
        db, code=WELLBEING_CODE, name=WELLBEING_NAME, created_by=creator.id, spec=WELLBEING_V1
    )


def build_patients(db, doctor, count: int, template, prefix: str) -> None:
    now = datetime.now(UTC)
    start = (now - timedelta(days=10)).date()
    questions = [str(q.id) for q in current_version(db, template.id).questions]
    for i in range(count):
        patient = make_patient(
            db, email=f"{prefix}beteg{i}@test.example", name=f"{prefix}Beteg {i:02d}"
        )
        pid = patient.patient_profile.id
        assign(db, doctor, patient, valid_from=now - timedelta(days=30))
        assign_measurement(
            db,
            patient_id=pid,
            measurement_type=get_type_by_code(db, "blood_pressure"),
            assigned_by=doctor.id,
            start_date=start,
            frequency=Frequency.DAILY,
        )
        assign_questionnaire(
            db, patient_id=pid, template=template, assigned_by=doctor.id, start_date=start
        )
        for rule_type, params in (
            (RuleType.QUESTIONNAIRE, {"questionnaire": WELLBEING_CODE, "bands": ["warning"]}),
            (
                RuleType.MISSING_DATA,
                {"measurement_type": "blood_pressure", "consecutive_missed": 2},
            ),
        ):
            create_rule(
                db,
                patient_id=pid,
                created_by=doctor.id,
                rule_type=rule_type,
                params=params,
                severity=Severity.MODERATE,
            )
        # Elmaradt adat: a 10 napos napi előírásnak még nincs mérése.
        run_occurrence_check(db, now=now - timedelta(hours=3))
        # Küszöbriasztás, ismételt aktiválódás, majd a kiváltó javítása.
        make_threshold_rule(db, patient, doctor)
        first, alerts = record_bp(db, patient, 160, 95, at=now - timedelta(hours=2))
        record_bp(db, patient, 165, 96, at=now - timedelta(hours=1, minutes=30))
        correct_measurement(
            db,
            patient_id=pid,
            measurement_id=first.id,
            values={"systolic": 150, "diastolic": 92},
            now=now - timedelta(hours=1),
        )
        assign_alert(db, alerts[0], doctor, doctor, now=now - timedelta(minutes=50))
        # Kérdőív: alvás 2 (3 pont), fáradtság 4 (3 pont), szédülés nincs = 6, figyelmeztető.
        submit_questionnaire(
            db,
            patient_id=pid,
            template_code=WELLBEING_CODE,
            answers=dict(zip(questions, [2, 4, "never"], strict=True)),
            now=now - timedelta(minutes=40),
        )
    db.flush()


def count_statements(client, db, headers: dict) -> tuple[int, list[dict]]:
    db.expunge_all()
    statements: list[str] = []

    def count(conn, cursor, statement, *args):
        statements.append(statement)

    connection = db.connection()
    event.listen(connection, "before_cursor_execute", count)
    try:
        response = client.get("/api/alerts", headers=headers)
    finally:
        event.remove(connection, "before_cursor_execute", count)
    assert response.status_code == 200
    return len(statements), response.json()


def measure(client, db, template, count: int, prefix: str):
    doctor = make_doctor(db, email=f"{prefix}orvos@test.example")
    build_patients(db, doctor, count, template, prefix)
    return count_statements(client, db, auth(doctor)), doctor


def test_every_trigger_kind_is_on_the_list(client, db, template):
    (_, rows), _ = measure(client, db, template, 2, "k")
    kinds = {
        kind
        for row in rows
        for e in row["events"]
        for t in e["triggers"]
        for kind in ("measurement", "submission", "occurrence")
        if t[kind]
    }
    assert kinds == {"measurement", "submission", "occurrence"}
    assert len(rows) == 6  # betegenként küszöb, kérdőív, elmaradt adat
    types = {e["event_type"] for row in rows for e in row["events"]}
    assert {"created", "re_triggered", "trigger_corrected", "assigned"} <= types


def test_statement_count_does_not_grow_with_alerts(client, db, template):
    (two, rows_two), _ = measure(client, db, template, 2, "a")
    (ten, rows_ten), _ = measure(client, db, template, 10, "b")
    assert (len(rows_two), len(rows_ten)) == (6, 30)
    assert ten == two, (two, ten)


def test_list_rows_match_the_patient_alerts(client, db, template):
    (_, rows), doctor = measure(client, db, template, 3, "c")
    headers = auth(doctor)
    by_id = {}
    for patient_id in {row["patient"]["id"] for row in rows}:
        detail = client.get(
            f"/api/patients/{patient_id}/alerts?include_closed=true", headers=headers
        )
        assert detail.status_code == 200
        by_id.update({a["id"]: a for a in detail.json()})
    for row in rows:
        listed = {k: v for k, v in row.items() if k not in ("patient", "trigger")}
        assert listed == by_id[row["id"]]


def test_order_is_unchanged(client, db, template):
    # Elöl a súlyosabb, azon belül a frissebb (a szolgáltatás rendezése).
    (_, rows), _ = measure(client, db, template, 3, "d")
    rank = {"severe": 2, "moderate": 1}
    keys = [(rank[r["severity"]], r["created_at"]) for r in rows]
    assert keys == sorted(keys, reverse=True)


def test_equal_severity_and_time_are_ordered_by_id(client, db, measurement_types):
    # Azonos súlyosság és keletkezési idő: az azonosító dönt (csökkenő), mint a
    # beteg riasztásainál (alerts_by_patient), így a sorrend rögzített.
    doctor = make_doctor(db, email="torvos@test.example")
    at = datetime.now(UTC) - timedelta(hours=1)
    for i in range(4):
        patient = make_patient(db, email=f"tbeteg{i}@test.example", name=f"T Beteg {i}")
        assign(db, doctor, patient, valid_from=at - timedelta(days=1))
        make_threshold_rule(db, patient, doctor)
        record_bp(db, patient, 160, 95, at=at)
    db.flush()
    rows = client.get("/api/alerts", headers=auth(doctor)).json()
    assert len({r["created_at"] for r in rows}) == 1
    ids = [r["id"] for r in rows]
    assert ids == sorted(ids, reverse=True)


def test_many_trigger_ids_are_loaded_in_chunks(client, db, template, monkeypatch):
    # Sok kiváltó azonosító (a valóságban több tízezer is lehet) darabokban kerül
    # az IN-feltételbe; a kimenet ugyanaz, mint egy darabban.
    from app.services import alerts as alert_service

    doctor = make_doctor(db, email="dorvos@test.example")
    build_patients(db, doctor, 3, template, "ch")
    headers = auth(doctor)
    whole = client.get("/api/alerts", headers=headers).json()
    _, whole_rows = count_statements(client, db, headers)
    monkeypatch.setattr(alert_service, "ID_CHUNK", 2)
    chunked_count, chunked = count_statements(client, db, headers)
    monkeypatch.setattr(alert_service, "ID_CHUNK", 5000)
    single_count, _ = count_statements(client, db, headers)
    assert chunked == whole == whole_rows
    # Kis darabmérettel több utasítás fut: a darabolás valóban működik.
    assert chunked_count > single_count
