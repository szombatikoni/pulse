"""Teljesítménymérés (NF4): a kiértékelés futásideje és a kulcsvégpontok
válaszideje növekvő adatmennyiségnél.

Futtatás (a backend mappából):

    uv run python -m evaluation.perf

A mérés menete:
- az adatbázis a PERF_DATABASE_URL (alapból a pulse_eval_perf, üres adatbázis);
- 1. tengely, betegek orvosonként (10, 100, 1000): lépcsőnként egy új orvos a
  saját betegeivel töltődik be, utána mérünk; így a háttérfolyamat futásideje a
  teljes betegszámmal (10, 110, 1110) együtt nő;
- 2. tengely, mérések egy betegnél (100, 1000, 10 000, 100 000): lépcsőnként
  egy új beteg óránkénti mérésekkel;
- a végpontok a valódi FastAPI-alkalmazáson át, folyamaton belül (TestClient,
  hálózat nélkül) mérődnek, a kérés saját sessionjével, ahogy élesben; az író
  kérés (mérés rögzítése) egy külső tranzakcióban fut, amelyet a mérés után
  visszagörgetünk, így az ismétlések ugyanazt az állapotot látják;
- minden mérés előtt bemelegítő hívások, utána ismételt mérés; a medián és a
  95. percentilis (legközelebbi rang) kerül a kimenetbe.

A betöltés nagy része tömeges INSERT (nem az API-n át); a riasztásokat adó
utolsó napok mérései és a kitöltések viszont a valódi szolgáltatásokon mennek,
hogy a riasztások és alkalmak a rendszer saját szabályai szerint jöjjenek létre.

Előtte-utána összevetés (a beteglista lekérdezésszáma): a régi kód egy
munkapéldányban (git archive c234004), ugyanazon az adatbázison:

    uv run python -m evaluation.perf --csak lista --app-root <régi backend mappa> \
        --cimke elotte --kod c234004
    uv run python -m evaluation.perf --csak lista --cimke utana --kod munkapéldány

Mérési korlát: az író végpontok commitja a mérésben RELEASE SAVEPOINT (nincs
WAL-írás), így a commit költsége nincs benne a számokban.
"""

import argparse
import json
import math
import os
import platform
import statistics
import sys
import time as clock
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, time, timedelta
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parents[1]
OUT_DIR = BACKEND_DIR.parent / "docs" / "kiertekeles" / "teljesitmeny"
DEFAULT_URL = "postgresql+psycopg://pulse:pulse@127.0.0.1:5432/pulse_eval_perf"

PATIENT_STEPS = [10, 100, 1000]
# (név, orvoskulcs-előtag, vegyes-e): az egyszerű kohorszban csak nyitott riasztás és
# Rendben van, a vegyesben Kezelve-jelölt (lezárt riasztás) és Adathiány is.
COHORTS = [("egyszeru", "p", False), ("vegyes", "v", True)]
REPEAT_LIST_ONLY = 10
MEASUREMENT_STEPS = [100, 1000, 10_000, 100_000]
WARMUP = 3
REPEAT_READ = 30
REPEAT_WRITE = 30
REPEAT_SERVICE = 50
REPEAT_WORKER = 20
HISTORY_DAYS = 30
BULK_CHUNK = 5000


def percentile(samples: list[float], p: float) -> float:
    """Legközelebbi rangú percentilis."""
    ordered = sorted(samples)
    rank = max(1, math.ceil(p / 100 * len(ordered)))
    return ordered[rank - 1]


def summary(samples: list[float]) -> dict[str, Any]:
    return {
        "n": len(samples),
        "median_ms": round(statistics.median(samples), 2),
        "p95_ms": round(percentile(samples, 95), 2),
        "min_ms": round(min(samples), 2),
        "max_ms": round(max(samples), 2),
    }


def timed(fn: Callable[[], Any], repeat: int, warmup: int = WARMUP) -> list[float]:
    for _ in range(warmup):
        fn()
    samples = []
    for _ in range(repeat):
        start = clock.perf_counter()
        fn()
        samples.append((clock.perf_counter() - start) * 1000)
    return samples


class Perf:
    """A betöltés és a mérések; az app modulokat a környezet beállítása után importálja."""

    def __init__(self) -> None:
        from fastapi.testclient import TestClient
        from sqlalchemy import event

        from app.core.db import engine
        from app.main import app

        self.engine = engine
        self.app = app
        self.client = TestClient(app)
        self.statements = 0
        self.captured: list[str] | None = None

        self.slow: list[tuple[float, str]] | None = None
        self.raw: list[tuple[str, Any]] = []

        def count(conn: Any, _cursor: Any, statement: str, *_args: Any) -> None:
            self.statements += 1
            if self.captured is not None:
                self.captured.append(statement)
            conn.info["eval_start"] = clock.perf_counter()

        def done(conn: Any, _cursor: Any, statement: str, parameters: Any, *_args: Any) -> None:
            if self.slow is not None:
                elapsed = (clock.perf_counter() - conn.info["eval_start"]) * 1000
                self.slow.append((elapsed, " ".join(statement.split())))
                self.raw.append((statement, parameters))

        event.listen(engine, "before_cursor_execute", count)
        event.listen(engine, "after_cursor_execute", done)

    # -- segédek ---------------------------------------------------------------

    def session(self) -> Any:
        from app.core.db import SessionLocal

        return SessionLocal()

    def headers(self, user_id: uuid.UUID) -> dict[str, str]:
        from app.core.security import create_access_token

        return {"Authorization": f"Bearer {create_access_token(user_id)}"}

    def get(self, url: str, headers: dict[str, str]) -> Any:
        response = self.client.get(url, headers=headers)
        assert response.status_code == 200, (url, response.status_code, response.text[:300])
        return response

    def statements_of(self, fn: Callable[[], Any]) -> int:
        before = self.statements
        fn()
        return self.statements - before

    def rolled_back(
        self, fn: Callable[[Any], Any], setup: Callable[[Any], Any] | None = None
    ) -> Callable[[], Any]:
        """Az fn egy visszagörgetett külső tranzakcióban; csak az fn ideje mérődik
        (a setup előtte, ugyanabban a tranzakcióban, mérés nélkül fut). Az fn-beli
        commit itt RELEASE SAVEPOINT, így a commit költsége (WAL-írás) nincs benne."""
        from sqlalchemy.orm import Session

        def run() -> float:
            connection = self.engine.connect()
            transaction = connection.begin()
            db = Session(
                bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False
            )
            try:
                if setup is not None:
                    setup(db)
                    db.flush()
                start = clock.perf_counter()
                fn(db)
                return (clock.perf_counter() - start) * 1000
            finally:
                db.close()
                transaction.rollback()
                connection.close()

        return run

    def timed_rolled_back(
        self,
        fn: Callable[[Any], Any],
        repeat: int,
        setup: Callable[[Any], Any] | None = None,
    ) -> list[float]:
        run = self.rolled_back(fn, setup)
        for _ in range(WARMUP):
            run()
        return [run() for _ in range(repeat)]

    def post_rolled_back(
        self, url: str, headers: dict[str, str], body: Any
    ) -> Callable[[Any], Any]:
        from app.core.db import get_db

        def call(db: Any) -> None:
            self.app.dependency_overrides[get_db] = lambda: db
            try:
                response = self.client.post(url, headers=headers, json=body)
            finally:
                self.app.dependency_overrides.clear()
            assert response.status_code == 201, (response.status_code, response.text[:300])

        return call

    # -- betöltés ---------------------------------------------------------------

    def reference(self) -> None:
        from sqlalchemy import select

        from app.models import QuestionnaireTemplate, UserRole
        from app.services.questionnaires import create_template
        from app.services.users import create_user
        from seed.questionnaires import WELLBEING_CODE, WELLBEING_NAME, WELLBEING_V1
        from seed.reference import seed_measurement_types

        with self.session() as db:
            seed_measurement_types(db)
            if (
                db.scalar(
                    select(QuestionnaireTemplate).where(
                        QuestionnaireTemplate.code == WELLBEING_CODE
                    )
                )
                is None
            ):
                author = create_user(
                    db,
                    email="kerdoiv@perf.example",
                    password="meres-csak-helyi-2026",
                    role=UserRole.DOCTOR,
                    name="Dr. Kérdőív",
                )
                create_template(
                    db,
                    code=WELLBEING_CODE,
                    name=WELLBEING_NAME,
                    created_by=author.id,
                    spec=WELLBEING_V1,
                )
            db.commit()

    def _bulk(self, db: Any, model: Any, rows: list[dict[str, Any]]) -> None:
        from sqlalchemy import insert

        for i in range(0, len(rows), BULK_CHUNK):
            db.execute(insert(model), rows[i : i + BULK_CHUNK])

    def load_cohort(
        self,
        key: str,
        patients: int,
        hourly_measurements: int | None = None,
        mixed: bool = False,
    ) -> Any:
        """Egy orvos `patients` beteggel. Betegenként: a demó szabálykészlete,
        napi vérnyomás- és heti kérdőív-előírás 30 napra, napi mérés 07:30-kor
        (vagy óránkénti, ha hourly_measurements meg van adva), heti kitöltések;
        minden harmadik betegnél az utolsó három nap mérése 150/95 (időablakos
        riasztás), minden tizediknél az egyik 185/95 (súlyos küszöbriasztás).

        Vegyes kohorsz (mixed): ezen felül minden ötödik betegnél (i % 5 == 1)
        az időablakos riasztást az orvos a betöltés végén lezárja, utána nincs
        rendben lévő adat (Kezelve), és minden ötödiknél (i % 5 == 2, ha nincs
        riasztása) az utolsó lezárult heti kitöltés elmarad (Adathiány)."""
        from app.core.config import settings
        from app.core.security import hash_password
        from app.models import (
            Assignment,
            AssignmentTarget,
            DoctorPatient,
            Frequency,
            Measurement,
            MeasurementValue,
            PatientProfile,
            Rule,
            RuleVersion,
            User,
            UserRole,
        )
        from app.services.measurements import get_type_by_code
        from app.services.rules import PARAMS_BY_TYPE
        from app.services.users import create_user
        from seed.demo import DEMO_RULES

        now = datetime.now(UTC)
        tz = settings.tz
        today = now.astimezone(tz).date()
        start = today - timedelta(days=HISTORY_DAYS - 1)
        since = now - timedelta(days=HISTORY_DAYS + 5)
        password_hash = hash_password("meres-csak-helyi-2026")

        with self.session() as db:
            doctor = create_user(
                db,
                email=f"orvos.{key}@perf.example",
                password="meres-csak-helyi-2026",
                role=UserRole.DOCTOR,
                name=f"Dr. Mérés {key}",
            )
            bp = get_type_by_code(db, "blood_pressure")
            components = {c.code: c.id for c in bp.components}
            from sqlalchemy import select

            from app.models import QuestionnaireTemplate

            template = db.scalar(
                select(QuestionnaireTemplate).where(QuestionnaireTemplate.code == "wellbeing")
            )
            users, profiles, links, rules, versions, assignments = [], [], [], [], [], []
            measurements, values = [], []
            patient_ids = []
            real_path: list[tuple[uuid.UUID, datetime, int, int]] = []
            fills: list[uuid.UUID] = []
            to_close: list[uuid.UUID] = []
            skip_last_fill: set[uuid.UUID] = set()
            for i in range(patients):
                closed = mixed and i % 5 == 1
                violating = i % 3 == 0 or closed
                user_id, patient_id = uuid.uuid4(), uuid.uuid4()
                patient_ids.append(patient_id)
                users.append(
                    {
                        "id": user_id,
                        "email": f"beteg.{key}.{i:04d}@perf.example",
                        "password_hash": password_hash,
                        "role": UserRole.PATIENT,
                        "is_active": True,
                    }
                )
                profiles.append(
                    {
                        "id": patient_id,
                        "user_id": user_id,
                        "name": f"Mérés {key} {i:04d}",
                        "birth_date": datetime(1960, 1, 1).date(),
                    }
                )
                links.append(
                    {
                        "id": uuid.uuid4(),
                        "doctor_id": doctor.doctor_profile.id,
                        "patient_id": patient_id,
                        "valid_from": since,
                    }
                )
                for n, (rule_type, severity, params) in enumerate(DEMO_RULES):
                    rule_id = uuid.uuid4()
                    created = since + timedelta(minutes=n)
                    rules.append(
                        {
                            "id": rule_id,
                            "patient_id": patient_id,
                            "created_by": doctor.id,
                            "is_active": True,
                            "created_at": created,
                        }
                    )
                    versions.append(
                        {
                            "id": uuid.uuid4(),
                            "rule_id": rule_id,
                            "version_no": 1,
                            "rule_type": rule_type,
                            "params": PARAMS_BY_TYPE[rule_type]
                            .model_validate(params)
                            .model_dump(exclude_none=True),
                            "severity": severity,
                            "created_by": doctor.id,
                            "created_at": created,
                        }
                    )
                assignments.append(
                    {
                        "id": uuid.uuid4(),
                        "patient_id": patient_id,
                        "assigned_by": doctor.id,
                        "target_kind": AssignmentTarget.MEASUREMENT,
                        "measurement_type_id": bp.id,
                        "frequency": Frequency.DAILY,
                        "due_time": time(10, 0),
                        "suggested_time": time(7, 30),
                        "start_date": start,
                    }
                )
                if hourly_measurements is None:
                    assignments.append(
                        {
                            "id": uuid.uuid4(),
                            "patient_id": patient_id,
                            "assigned_by": doctor.id,
                            "target_kind": AssignmentTarget.QUESTIONNAIRE,
                            "questionnaire_template_id": template.id,
                            "frequency": Frequency.WEEKLY,
                            "due_time": time(20, 0),
                            "start_date": start,
                        }
                    )
                    fills.append(patient_id)
                # A mérések: a valódi úton menő utolsó három nap előtt tömegesen.
                if hourly_measurements is None:
                    days = [
                        datetime.combine(start + timedelta(days=d), time(7, 30), tzinfo=tz)
                        for d in range(HISTORY_DAYS)
                    ]
                    days = [d for d in days if d + timedelta(minutes=2) < now]
                    bulk_times, last = days[:-3], days[-3:]
                    if closed:
                        to_close.append(patient_id)
                    if mixed and i % 5 == 2 and not violating:
                        skip_last_fill.add(patient_id)
                    for n, at in enumerate(last):
                        sys_v, dia_v = (150, 95) if violating else (124, 79)
                        if i % 10 == 0 and n == 1:
                            sys_v, dia_v = 185, 95
                        real_path.append((patient_id, at, sys_v, dia_v))
                else:
                    first = now.replace(minute=0, second=0, microsecond=0) - timedelta(hours=4)
                    bulk_times = [
                        first - timedelta(hours=h) for h in range(hourly_measurements - 3)
                    ]
                    for n in range(3):
                        at = now - timedelta(minutes=170 - 60 * n)
                        sys_v, dia_v = (185, 95) if n == 1 else (150, 95)
                        real_path.append((patient_id, at, sys_v, dia_v))
                for at in bulk_times:
                    measurement_id = uuid.uuid4()
                    measurements.append(
                        {
                            "id": measurement_id,
                            "patient_id": patient_id,
                            "type_id": bp.id,
                            "measured_at": at,
                            "recorded_at": at + timedelta(minutes=2),
                        }
                    )
                    values.append(
                        {
                            "id": uuid.uuid4(),
                            "measurement_id": measurement_id,
                            "component_id": components["systolic"],
                            "value": 120 + (len(values) % 9),
                        }
                    )
                    values.append(
                        {
                            "id": uuid.uuid4(),
                            "measurement_id": measurement_id,
                            "component_id": components["diastolic"],
                            "value": 76 + (len(values) % 7),
                        }
                    )
            self._bulk(db, User, users)
            self._bulk(db, PatientProfile, profiles)
            self._bulk(db, DoctorPatient, links)
            self._bulk(db, Rule, rules)
            self._bulk(db, RuleVersion, versions)
            self._bulk(db, Assignment, assignments)
            self._bulk(db, Measurement, measurements)
            self._bulk(db, MeasurementValue, values)
            db.commit()
            self._open_and_fulfil(db, patient_ids, now)
            self._real_path(db, real_path, fills, start, now, skip_last_fill)
            db.commit()
            if to_close:
                from app.models import Alert, AlertStatus
                from app.services.alerts import close_alert

                for alert in db.scalars(
                    select(Alert).where(
                        Alert.patient_id.in_(to_close), Alert.status != AlertStatus.CLOSED
                    )
                ).all():
                    close_alert(
                        db, alert, doctor, "Telefonon egyeztetve.", now=now - timedelta(minutes=1)
                    )
                db.commit()
            # Egy háttérfolyamat-futás a betöltés végén: utána az állapot nyugalmi
            # (a lejárt kitöltés elmulasztottra zárul, nincs több nyitandó alkalom).
            from app.services.occurrences import run_occurrence_check

            run_occurrence_check(db, now=datetime.now(UTC))
            db.commit()
        return doctor

    def _open_and_fulfil(self, db: Any, patient_ids: list[uuid.UUID], now: datetime) -> None:
        """A múltbeli alkalmak megnyitása (a háttérfolyamat első fele), majd a
        tömegesen betöltött mérések hozzárendelése: alkalmanként a napi első mérés,
        ahogy a fulfil_with_measurement tenné."""
        from sqlalchemy import select, update

        from app.models import (
            Assignment,
            AssignmentOccurrence,
            AssignmentTarget,
            Measurement,
            OccurrenceStatus,
        )
        from app.services.occurrences import open_due_occurrences, period_end

        open_due_occurrences(db, now)
        db.flush()
        occurrences = db.scalars(
            select(AssignmentOccurrence)
            .join(Assignment)
            .where(
                Assignment.patient_id.in_(patient_ids),
                Assignment.target_kind == AssignmentTarget.MEASUREMENT,
                AssignmentOccurrence.status == OccurrenceStatus.DUE,
            )
        ).all()
        firsts: dict[tuple[uuid.UUID, Any], tuple[uuid.UUID, datetime]] = {}
        rows = db.execute(
            select(
                Measurement.id,
                Measurement.patient_id,
                Measurement.measured_at,
                Measurement.recorded_at,
            )
            .where(Measurement.patient_id.in_(patient_ids))
            .order_by(Measurement.recorded_at)
        ).all()
        from app.core.config import settings

        for measurement_id, patient_id, measured_at, recorded_at in rows:
            key = (patient_id, measured_at.astimezone(settings.tz).date())
            firsts.setdefault(key, (measurement_id, recorded_at))
        updates = []
        for occurrence in occurrences:
            day = occurrence.period_start.astimezone(settings.tz).date()
            found = firsts.get((occurrence.assignment.patient_id, day))
            if found is None or found[1] >= period_end(occurrence):
                continue
            measurement_id, recorded_at = found
            late = recorded_at > occurrence.due_at
            updates.append(
                {
                    "id": occurrence.id,
                    "status": OccurrenceStatus.FULFILLED_LATE
                    if late
                    else OccurrenceStatus.FULFILLED,
                    "fulfilled_at": recorded_at,
                    "measurement_id": measurement_id,
                }
            )
        for i in range(0, len(updates), BULK_CHUNK):
            db.execute(update(AssignmentOccurrence), updates[i : i + BULK_CHUNK])
        db.commit()

    def _real_path(
        self,
        db: Any,
        readings: list[tuple[uuid.UUID, datetime, int, int]],
        fill_patients: list[uuid.UUID],
        start: Any,
        now: datetime,
        skip_last: set[uuid.UUID],
    ) -> None:
        """A riasztást adó mérések és a kitöltések a valódi szolgáltatásokon; a
        skip_last betegeknél az utolsó lezárult hét kitöltése elmarad."""
        from app.core.config import settings
        from app.services.measurements import record_measurement
        from app.services.questionnaires import current_version, submit_questionnaire

        for patient_id, at, systolic, diastolic in sorted(readings, key=lambda r: r[1]):
            record_measurement(
                db,
                patient_id=patient_id,
                type_code="blood_pressure",
                values={"systolic": systolic, "diastolic": diastolic},
                measured_at=at,
                now=at + timedelta(minutes=2),
            )
        if not fill_patients:
            return
        from sqlalchemy import select

        from app.models import QuestionnaireTemplate

        template = db.scalar(
            select(QuestionnaireTemplate).where(QuestionnaireTemplate.code == "wellbeing")
        )
        questions = [str(q.id) for q in current_version(db, template.id).questions]
        # A lezárult hetek utolsó napján 19:00-kor (2 pont, rendben sáv).
        week_ends = [
            datetime.combine(start + timedelta(days=7 * w + 6), time(19, 0), tzinfo=settings.tz)
            for w in range(HISTORY_DAYS // 7)
        ]
        past = [w for w in week_ends if w < now]
        for at in past:
            for patient_id in fill_patients:
                if at == past[-1] and patient_id in skip_last:
                    continue
                submit_questionnaire(
                    db,
                    patient_id=patient_id,
                    template_code="wellbeing",
                    answers=dict(zip(questions, [4, 2, "never"], strict=True)),
                    now=at,
                )
            db.commit()

    # -- mérések ---------------------------------------------------------------

    def doctor(self, key: str) -> Any:
        from sqlalchemy import select

        from app.models import User

        with self.session() as db:
            user = db.scalar(select(User).where(User.email == f"orvos.{key}@perf.example"))
            assert user is not None, key
            return user.id, user.doctor_profile.id

    def measure_list(self, key: str, repeat: int = REPEAT_READ) -> dict[str, Any]:
        """Az orvosi beteglista: lekérdezésszám (második hívás) és válaszidő. A
        második hívás többször futó utasításait (azonos SQL-szöveg) csoportosítva
        is rögzíti, hogy látsszon, mi nő a betegszámmal."""
        user_id, _ = self.doctor(key)
        headers = self.headers(user_id)
        first = self.statements_of(lambda: self.get("/api/doctor/patients", headers))
        self.captured = []
        second = self.statements_of(lambda: self.get("/api/doctor/patients", headers))
        texts, self.captured = self.captured, None
        repeated: dict[str, int] = {}
        for text in texts:
            short = " ".join(text.split())[:120]
            repeated[short] = repeated.get(short, 0) + 1
        rows = self.get("/api/doctor/patients", headers).json()
        statuses: dict[str, int] = {}
        reasons: dict[str, int] = {}
        for row in rows:
            statuses[row["status"]] = statuses.get(row["status"], 0) + 1
            for reason in {r["code"] for r in row["reasons"]}:
                reasons[reason] = reasons.get(reason, 0) + 1
        samples = timed(lambda: self.get("/api/doctor/patients", headers), repeat)
        return {
            "betegek": len(rows),
            "statuszok": statuses,
            "okok": reasons,
            "utasitas_elso_hivas": first,
            "utasitas_masodik_hivas": second,
            "ismetlodo_utasitasok": {k: v for k, v in sorted(repeated.items()) if v > 1},
            "ido": summary(samples),
        }

    def measure_alert_list(self, key: str, repeat: int = REPEAT_READ) -> dict[str, Any]:
        user_id, _ = self.doctor(key)
        headers = self.headers(user_id)
        rows = self.get("/api/alerts", headers).json()
        statements = self.statements_of(lambda: self.get("/api/alerts", headers))
        samples = timed(lambda: self.get("/api/alerts", headers), repeat)
        # A válasz ujjlenyomata: az előtte/utána mérésnél a két kód kimenete bájtra
        # összevethető (ugyanazon az adatbázison). A második a sorrendtől független
        # (sorok azonosító szerint rendezve): a régi kódban az azonos súlyosságú és
        # idejű riasztások sorrendjét az adatbázis adta, nem a kód.
        import hashlib

        response = self.get("/api/alerts", headers)
        by_id = json.dumps(
            sorted(response.json(), key=lambda r: r["id"]), ensure_ascii=False, sort_keys=True
        )
        return {
            "riasztasok": len(rows),
            "utasitas": statements,
            "valasz_sha256": hashlib.sha256(response.content).hexdigest()[:16],
            "valasz_sha256_id_szerint": hashlib.sha256(by_id.encode()).hexdigest()[:16],
            "ido": summary(samples),
        }

    def measure_worker(self) -> dict[str, Any]:
        """Nyugalmi futás: a betöltés végén már lefutott egy ellenőrzés, így itt
        nincs nyitandó vagy lezárandó alkalom (csak a keresés költsége)."""
        from app.services.occurrences import run_occurrence_check

        samples = self.timed_rolled_back(
            lambda db: run_occurrence_check(db, now=datetime.now(UTC)), REPEAT_WORKER
        )
        return {"ido": summary(samples)}

    def measure_worker_closing(self, key: str) -> dict[str, Any]:
        """Valódi munkát végző futás: az orvos betegeinél a vérnyomás-alkalmak a
        4 nappal ezelőtti naptól újra esedékesek, mintha a beteg azóta nem mért
        volna (előkészítés, nem mért). A futás betegenként 2 alkalmat
        elmulasztottra zár (a 4 és 3 nappal ezelőttit; a későbbiek még
        pótolhatók), és az elmaradt adat szabály betegenként új riasztást nyit
        e-mail-sorral. Visszagörgetve."""
        from sqlalchemy import select, update

        from app.core.config import settings
        from app.models import (
            Assignment,
            AssignmentOccurrence,
            AssignmentTarget,
            DoctorPatient,
            OccurrenceStatus,
        )
        from app.services.occurrences import local_midnight, run_occurrence_check

        _, doctor_profile_id = self.doctor(key)
        now = datetime.now(UTC)
        since = local_midnight(now.astimezone(settings.tz).date() - timedelta(days=4))
        patients = select(DoctorPatient.patient_id).where(
            DoctorPatient.doctor_id == doctor_profile_id
        )

        def setup(db: Any) -> None:
            targets = (
                select(AssignmentOccurrence.id)
                .join(Assignment)
                .where(
                    Assignment.patient_id.in_(patients),
                    Assignment.target_kind == AssignmentTarget.MEASUREMENT,
                    AssignmentOccurrence.due_at >= since,
                )
            )
            db.execute(
                update(AssignmentOccurrence)
                .where(AssignmentOccurrence.id.in_(targets))
                .values(status=OccurrenceStatus.DUE, fulfilled_at=None, measurement_id=None)
                .execution_options(synchronize_session=False)
            )

        results: list[Any] = []

        def run(db: Any) -> None:
            results.append(run_occurrence_check(db, now=now))

        samples = self.timed_rolled_back(run, REPEAT_WORKER, setup=setup)
        alerts: list[int] = []

        def count_alerts(db: Any) -> None:
            from sqlalchemy import func

            from app.models import Alert

            before = db.scalar(select(func.count()).select_from(Alert))
            run_occurrence_check(db, now=now)
            alerts.append(db.scalar(select(func.count()).select_from(Alert)) - before)

        self.rolled_back(count_alerts, setup)()
        return {
            "lezart_alkalmak": results[-1].missed,
            "uj_riasztasok": alerts[0],
            "ido": summary(samples),
        }

    def patient_of(self, doctor_key: str) -> tuple[uuid.UUID, uuid.UUID]:
        from sqlalchemy import select

        from app.models import DoctorPatient, PatientProfile

        _, doctor_profile_id = self.doctor(doctor_key)
        with self.session() as db:
            patient = db.scalar(
                select(PatientProfile)
                .join(DoctorPatient, DoctorPatient.patient_id == PatientProfile.id)
                .where(DoctorPatient.doctor_id == doctor_profile_id)
            )
            return patient.id, patient.user_id

    def explain(self, key: str, name: str, marker: str) -> None:
        """Az utoljára rögzített hívás első, `marker`-t tartalmazó utasításának
        EXPLAIN (ANALYZE, BUFFERS) kimenete fájlba (teljesitmeny/explain_<kulcs>_<név>.txt),
        ugyanazokkal a paraméterekkel. A terv a tábla statisztikáitól függ."""
        found = next(((s, p) for s, p in self.raw if marker in s), None)
        self.raw = []
        if found is None:
            return
        statement, params = found
        with self.engine.connect() as connection:
            plan = connection.exec_driver_sql(
                "EXPLAIN (ANALYZE, BUFFERS) " + statement, params
            ).all()
        state = git_state()
        text = (
            f"-- {key}, {name}; commit {state['commit']}, munkapéldány módosított: "
            f"{state['munkapeldany_modositott']}\n-- SQL:\n{statement}\n\n"
            + "\n".join(row[0] for row in plan)
            + "\n"
        )
        (OUT_DIR / f"explain_{key}_{name}.txt").write_text(text, encoding="utf-8", newline="\n")

    def measure_patient(self, key: str) -> dict[str, Any]:
        """Egy beteg végpontjai és a kiértékelés szolgáltatás-szinten."""
        from sqlalchemy import func, select

        from app.models import Alert, Measurement, MeasurementValue
        from app.services.measurements import get_type_by_code, record_measurement
        from app.services.rules import evaluate_measurement

        doctor_user, _ = self.doctor(key)
        patient_id, patient_user = self.patient_of(key)
        doctor_h = self.headers(doctor_user)
        patient_h = self.headers(patient_user)
        with self.session() as db:
            count = db.scalar(
                select(func.count())
                .select_from(Measurement)
                .where(Measurement.patient_id == patient_id)
            )
            alerts = db.scalar(
                select(func.count()).select_from(Alert).where(Alert.patient_id == patient_id)
            )
        out: dict[str, Any] = {"meresek": count, "riasztasok": alerts}
        reads = {
            "adatlap_fejlec": f"/api/patients/{patient_id}",
            "meresi_elozmeny_500": f"/api/patients/{patient_id}/measurements?limit=500",
            "riasztasok_lezartakkal": f"/api/patients/{patient_id}/alerts?include_closed=true",
        }
        for name, url in reads.items():
            statements = self.statements_of(lambda url=url: self.get(url, doctor_h))
            samples = timed(lambda url=url: self.get(url, doctor_h), REPEAT_READ)
            # A leglassabb utasítás egy (bemelegített) hívásban, az okok kereséséhez.
            self.slow, self.raw = [], []
            response = self.get(url, doctor_h)
            slowest, self.slow = sorted(self.slow, reverse=True)[:1], None
            if name == "adatlap_fejlec":
                self.explain(key, "fejlec_legutobbi_adat", "max(measurements.measured_at)")
            out[name] = {
                "utasitas": statements,
                "valasz_bajt": len(response.content),
                "leglassabb_utasitas": [
                    {"ms": round(ms, 2), "sql": sql[:300]} for ms, sql in slowest
                ],
                "ido": summary(samples),
            }

        url = f"/api/patients/{patient_id}/measurements"
        for name, values in {
            "rogzites_rendben": {"systolic": 124, "diastolic": 79},
            "rogzites_hatarserto": {"systolic": 150, "diastolic": 95},
        }.items():
            body = {
                "type_code": "blood_pressure",
                "values": values,
                "measured_at": datetime.now(UTC).isoformat(),
            }
            samples = self.timed_rolled_back(
                self.post_rolled_back(url, patient_h, body), REPEAT_WRITE
            )
            out[name] = {"ido": summary(samples)}
            if name == "rogzites_hatarserto":
                # Az időablakos szabály lekérdezése (window_violations) egy hívásból.
                self.slow, self.raw = [], []
                self.rolled_back(self.post_rolled_back(url, patient_h, body))()
                self.slow = None
                self.explain(key, "idoablak", "measurements.measured_at >=")

        # Új riasztás útja: előkészítésként (nem mért) a beteg nyitott riasztásai
        # lezárt állapotba kerülnek, így a határsértő mérés az időablakos
        # szabályon új riasztást nyit, e-mail-sorral együtt.
        def close_open(db: Any) -> None:
            from sqlalchemy import update

            from app.models import AlertStatus

            db.execute(
                update(Alert)
                .where(Alert.patient_id == patient_id, Alert.status != AlertStatus.CLOSED)
                .values(status=AlertStatus.CLOSED)
                .execution_options(synchronize_session=False)
            )

        body = {
            "type_code": "blood_pressure",
            "values": {"systolic": 150, "diastolic": 95},
            "measured_at": datetime.now(UTC).isoformat(),
        }
        samples = self.timed_rolled_back(
            self.post_rolled_back(url, patient_h, body), REPEAT_WRITE, setup=close_open
        )
        out["rogzites_uj_riasztas"] = {"ido": summary(samples)}

        # Szolgáltatás-szinten: csak a kiértékelés (a mérés már a sessionben van),
        # illetve a teljes rögzítés (ellenőrzés, mentés, alkalom, kiértékelés).
        def evaluation(values: dict[str, float]) -> Callable[[Any], Any]:
            def setup_and_run(db: Any) -> None:
                bp = get_type_by_code(db, "blood_pressure")
                now = datetime.now(UTC)
                measurement = Measurement(
                    patient_id=patient_id,
                    type=bp,
                    measured_at=now,
                    recorded_at=now,
                    values=[
                        MeasurementValue(component=c, value=values[c.code]) for c in bp.components
                    ],
                )
                db.add(measurement)
                db.flush()
                start = clock.perf_counter()
                evaluate_measurement(db, measurement, now=now)
                timings.append((clock.perf_counter() - start) * 1000)

            return setup_and_run

        for name, values in {
            "kiertekeles_rendben": {"systolic": 124, "diastolic": 79},
            "kiertekeles_hatarserto": {"systolic": 150, "diastolic": 95},
        }.items():
            timings: list[float] = []
            run = self.rolled_back(evaluation(values))
            for _ in range(WARMUP + REPEAT_SERVICE):
                run()
            out[name] = {"ido": summary(timings[WARMUP:])}

        def record(db: Any) -> None:
            now = datetime.now(UTC)
            record_measurement(
                db,
                patient_id=patient_id,
                type_code="blood_pressure",
                values={"systolic": 150, "diastolic": 95},
                measured_at=now,
                now=now,
            )

        out["rogzites_szolgaltatas_hatarserto"] = {
            "ido": summary(self.timed_rolled_back(record, REPEAT_SERVICE))
        }
        return out


# A mért kódot meghatározó útvonalak (a backend mappához képest): az alkalmazás,
# a demóadat, a migrációk és a függőségek. A dolgozat, az ábrák vagy a kiértékelő
# eszközök szerkesztése így nem jelöli módosítottnak a mért kódot.
MEASURED_PATHS = ["app", "seed", "alembic", "alembic.ini", "pyproject.toml", "uv.lock"]


def git_state() -> dict[str, Any]:
    """A mért kódállapot: a tároló commitja és hogy a mért kód (MEASURED_PATHS)
    módosított-e a munkapéldányban. A régi kód mérésénél (--app-root) is a
    tárolóé; a mért kódot a --kod adja."""
    import subprocess

    def git(*args: str) -> str:
        try:
            return subprocess.run(
                ["git", *args], cwd=BACKEND_DIR, capture_output=True, text=True, check=True
            ).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return "ismeretlen"

    return {
        "commit": git("rev-parse", "--short", "HEAD"),
        "munkapeldany_modositott": bool(git("status", "--porcelain", "--", *MEASURED_PATHS)),
    }


def environment(perf: Perf) -> dict[str, Any]:
    import fastapi
    import sqlalchemy
    from sqlalchemy import text

    with perf.engine.connect() as connection:
        pg = connection.execute(text("select version()")).scalar_one()
        # Egy üres lekérdezés (select 1) oda-vissza ideje: az alsó korlát
        # utasításonként ezen a gépen.
        for _ in range(20):
            connection.execute(text("select 1"))
        ping = []
        for _ in range(500):
            start = clock.perf_counter()
            connection.execute(text("select 1")).scalar_one()
            ping.append((clock.perf_counter() - start) * 1000)
    return {
        **git_state(),
        "select_1": {
            "n": len(ping),
            "median_ms": round(statistics.median(ping), 3),
            "p95_ms": round(percentile(ping, 95), 3),
        },
        "datum": datetime.now(UTC).astimezone().isoformat(timespec="seconds"),
        "os": platform.platform(),
        "processzor": platform.processor(),
        "logikai_magok": os.cpu_count(),
        "python": platform.python_version(),
        "sqlalchemy": sqlalchemy.__version__,
        "fastapi": fastapi.__version__,
        "postgresql": pg,
        "adatbazis_kapcsolat": "127.0.0.1:5432 (Docker-konténer ugyanazon a gépen)",
        "http": "folyamaton belüli ASGI-hívás (fastapi.testclient), hálózat nélkül",
        "ismetles": {
            "bemelegites": WARMUP,
            "olvaso_vegpont": REPEAT_READ,
            "iro_vegpont": REPEAT_WRITE,
            "szolgaltatas": REPEAT_SERVICE,
            "hatterfolyamat": REPEAT_WORKER,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="PULSE teljesítménymérés (NF4)")
    parser.add_argument(
        "--csak",
        choices=["lista", "riasztas"],
        help="csak a beteglista vagy a riasztáslista mérése, betöltés nélkül",
    )
    parser.add_argument("--app-root", help="más backend mappa app csomagja (pl. a régi kód)")
    parser.add_argument("--cimke", default="utana", help="a lista-mérés fájlneve (lista_<cimke>)")
    parser.add_argument(
        "--kod", default="munkapéldány", help="a mért kód leírása a kimenetben (pl. c234004)"
    )
    parser.add_argument(
        "--ismetles", type=int, default=REPEAT_LIST_ONLY, help="ismétlésszám a lista-méréshez"
    )
    args = parser.parse_args()

    os.environ["DATABASE_URL"] = os.environ.get("PERF_DATABASE_URL", DEFAULT_URL)
    os.environ["SMTP_HOST"] = ""
    if args.app_root:
        sys.path.insert(0, str(Path(args.app_root).resolve()))
    import app

    print(f"app csomag: {Path(app.__file__).parent}", flush=True)
    perf = Perf()

    if args.csak == "lista":
        result = {
            # Gépfüggő útvonal nem kerül a kimenetbe, csak a megadott leírás.
            "kod": args.kod,
            "kulso_app_mappa": bool(args.app_root),
            "kornyezet": git_state(),
            "ismetles": args.ismetles,
            "lista": {
                f"{prefix}{p}": perf.measure_list(f"{prefix}{p}", args.ismetles)
                for _name, prefix, _mixed in COHORTS
                for p in PATIENT_STEPS
            },
        }
        _write(OUT_DIR / f"lista_{args.cimke}.json", result)
        return
    if args.csak == "riasztas":
        result = {
            "kod": args.kod,
            "kulso_app_mappa": bool(args.app_root),
            "kornyezet": git_state(),
            "ismetles": args.ismetles,
            "riasztas": {
                f"{prefix}{p}": perf.measure_alert_list(f"{prefix}{p}", args.ismetles)
                for _name, prefix, _mixed in COHORTS
                for p in PATIENT_STEPS
            },
        }
        _write(OUT_DIR / f"riasztas_{args.cimke}.json", result)
        return

    from alembic import command
    from alembic.config import Config
    from sqlalchemy import func, select

    from app.models import PatientProfile

    command.upgrade(Config(str(BACKEND_DIR / "alembic.ini")), "head")
    with perf.session() as db:
        if db.scalar(select(func.count()).select_from(PatientProfile)):
            raise SystemExit(
                "A mérési adatbázis nem üres; új, üres adatbázis kell (PERF_DATABASE_URL)."
            )
    perf.reference()
    results: dict[str, Any] = {"kornyezet": environment(perf), "betegek": [], "meresek": []}

    for cohort, prefix, mixed in COHORTS:
        for patients in PATIENT_STEPS:
            key = f"{prefix}{patients}"
            print(f"betöltés: {cohort} kohorsz, {patients} beteg ...", flush=True)
            start = clock.perf_counter()
            perf.load_cohort(key, patients, mixed=mixed)
            loaded = clock.perf_counter() - start
            with perf.session() as db:
                total = db.scalar(select(func.count()).select_from(PatientProfile))
            print("mérés ...", flush=True)
            step = {
                "kohorsz": cohort,
                "betegek_orvosonkent": patients,
                "betegek_osszesen": total,
                "betoltes_mp": round(loaded, 1),
                "beteglista": perf.measure_list(key),
                "riasztaslista": perf.measure_alert_list(key),
                "hatterfolyamat": perf.measure_worker(),
                "hatterfolyamat_zarassal": perf.measure_worker_closing(key),
            }
            results["betegek"].append(step)
            _write(OUT_DIR / "meresek.json", results)

    for count in MEASUREMENT_STEPS:
        key = f"m{count}"
        print(f"betöltés: {count} mérés ...", flush=True)
        start = clock.perf_counter()
        perf.load_cohort(key, 1, hourly_measurements=count)
        loaded = clock.perf_counter() - start
        print("mérés ...", flush=True)
        step = {
            "meresek_beteg": count,
            "betoltes_mp": round(loaded, 1),
            **perf.measure_patient(key),
        }
        results["meresek"].append(step)
        _write(OUT_DIR / "meresek.json", results)

    results["hatterfolyamat_vegso"] = perf.measure_worker()
    _write(OUT_DIR / "meresek.json", results)
    print(f"Kész: {OUT_DIR / 'meresek.json'}")


def _write(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
