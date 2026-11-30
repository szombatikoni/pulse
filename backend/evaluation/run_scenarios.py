"""A forgatókönyvek összevetése: alapvonal és szabálymotor ugyanazokon az adatokon.

Futtatás (a backend mappából):

    uv run python -m evaluation.run_scenarios

Az adatbázis az EVAL_DATABASE_URL (alapból a pulse_eval); a migrációk a futás
elején lefutnak. Minden forgatókönyv egy külső tranzakcióban fut, amelyet a
végén visszagörgetünk (mint a tesztekben), így az ismételt futás ugyanazt adja.
A kimenet a docs/kiertekeles/forgatokonyvek mappába kerül, az összefoglaló a
docs/kiertekeles/EREDMENYEK.md-be.
"""

import csv
import json
import os
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parents[1]
OUT_DIR = BACKEND_DIR.parent / "docs" / "kiertekeles"
DEFAULT_URL = "postgresql+psycopg://pulse:pulse@127.0.0.1:5432/pulse_eval"


def _prepare_environment() -> None:
    # Az alkalmazás a beállítást importáláskor olvassa, ezért itt, előtte.
    os.environ["DATABASE_URL"] = os.environ.get("EVAL_DATABASE_URL", DEFAULT_URL)
    os.environ["SMTP_HOST"] = ""  # e-mail nem megy ki, a kézbesítési sorok csak számolódnak


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=False) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def _write_csv(path: Path, header: list[str], rows: list[list[Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def run_all() -> list[dict[str, Any]]:
    from alembic import command
    from alembic.config import Config
    from sqlalchemy.orm import Session

    from app.core.db import engine
    from evaluation import simulate
    from evaluation.scenarios import all_scenarios

    command.upgrade(Config(str(BACKEND_DIR / "alembic.ini")), "head")
    results = []
    for scenario in all_scenarios():
        connection = engine.connect()
        transaction = connection.begin()
        db = Session(
            bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False
        )
        try:
            print(f"{scenario.number}. {scenario.name} ...", flush=True)
            results.append(simulate.run(db, scenario))
        finally:
            db.close()
            transaction.rollback()
            connection.close()
    return results


COMPARISON_HEADER = [
    "forgatokonyv",
    "nev",
    "kezdopont",
    "alapvonal_jelzesek",
    "alapvonal_elso_jelzes",
    "alapvonal_kesleltetes_ora",
    "motor_riasztasok",
    "motor_ismetelt_aktivalodasok",
    "motor_javitas_esemenyek",
    "motor_email_ertesitesek",
    "motor_elmulasztott_alkalmak",
    "motor_elso_riasztas",
    "motor_kesleltetes_ora",
    "motor_elso_nem_rendben_nap",
    "motor_adathiany_riasztas",
    "motor_kerdoiv_trend_riasztas",
]


def comparison_row(r: dict[str, Any]) -> list[Any]:
    """Az osszevetes.csv egy sora (a regressziós teszt is ezt hasonlítja)."""
    b, e = r["alapvonal"], r["szabalymotor"]
    return [
        r["forgatokonyv"],
        r["nev"],
        r["kezdopont"] or "",
        b["jelzesek_szama"],
        b["elso_jelzes"] or "",
        "" if b["kesleltetes_ora"] is None else b["kesleltetes_ora"],
        e["riasztasok_szama"],
        e["ismetelt_aktivalodasok_szama"],
        e["javitas_esemenyek_szama"],
        e["email_ertesitesek_szama"],
        e["elmulasztott_alkalmak_szama"],
        e["elso_riasztas"] or "",
        "" if e["kesleltetes_ora"] is None else e["kesleltetes_ora"],
        e["elso_nem_rendben_statusz_nap"] or "",
        "igen" if e["adathiany_felismerve"] else "nem",
        "igen" if e["kerdoiv_trend_felismerve"] else "nem",
    ]


def write_outputs(results: list[dict[str, Any]]) -> None:
    folder = OUT_DIR / "forgatokonyvek"
    for result in results:
        write_json(folder / f"{result['forgatokonyv']}_{result['kulcs']}.json", result)
    # A mért kódállapot külön fájlban, hogy a nyers eredmények ugyanarra a kódra
    # bitre azonosak maradjanak.
    from evaluation.perf import git_state

    write_json(folder / "kodallapot.json", git_state())

    _write_csv(
        folder / "osszevetes.csv",
        COMPARISON_HEADER,
        [comparison_row(r) for r in results],
    )

    timeline = []
    for r in results:
        base = {s["nap"]: s["statusz"] for s in r["alapvonal"]["statusz_naponta"]}
        for s in r["szabalymotor"]["statusz_naponta"]:
            timeline.append(
                [r["forgatokonyv"], s["nap"], s["statusz"], " ".join(s["okok"]), base[s["nap"]]]
            )
    _write_csv(
        folder / "statusz_idovonal.csv",
        ["forgatokonyv", "nap", "motor_statusz", "motor_okok", "alapvonal_statusz"],
        timeline,
    )

    events = []
    for r in results:
        for i, alert in enumerate(r["szabalymotor"]["riasztasok"], start=1):
            for event in alert["esemenyek"]:
                version = event["szabalyverzio"] or {}
                events.append(
                    [
                        r["forgatokonyv"],
                        i,
                        alert["szabaly"],
                        alert["szabaly_nev"],
                        event["esemeny"],
                        event["ido"],
                        version.get("verzio", ""),
                        " ".join(t["adat"] for t in event["kivalto_adatok"]),
                    ]
                )
    _write_csv(
        folder / "riasztas_esemenyek.csv",
        [
            "forgatokonyv",
            "riasztas",
            "szabaly",
            "szabaly_nev",
            "esemeny",
            "ido",
            "szabalyverzio",
            "kivalto_adatok",
        ],
        events,
    )


def main() -> None:
    _prepare_environment()
    results = run_all()
    write_outputs(results)
    from evaluation import report

    report.write_report()
    print(f"Kész: {OUT_DIR}")


if __name__ == "__main__":
    main()
