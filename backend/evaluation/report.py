"""Az EREDMENYEK.md és az ábrák összeállítása a nyers eredményekből.

Futtatás (a backend mappából; az összevetés és a mérés végén magától is lefut):

    uv run python -m evaluation.report

Csak azt írja le, amit a számok mutatnak; az értelmezés a dolgozat dolga.
"""

import json
import subprocess
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from evaluation import charts

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT = BACKEND_DIR.parent
OUT_DIR = ROOT / "docs" / "kiertekeles"
SCEN_DIR = OUT_DIR / "forgatokonyvek"
PERF_DIR = OUT_DIR / "teljesitmeny"
FIG_DIR = OUT_DIR / "abrak"

DISCLAIMER = (
    "> **Figyelmeztetés.** A PULSE demonstrációs rendszer, kizárólag mesterséges "
    "adatokkal működik, nem orvostechnikai eszköz, és nem pótolja az orvosi döntést. "
    "A forgatókönyvek a szoftver viselkedését mutatják, nem klinikai validálás."
)

STATUS_HU = {
    "severe": "Súlyos",
    "attention": "Figyelem",
    "no_data": "Adathiány",
    "handled": "Kezelve",
    "ok": "Rendben",
}
STATUS_LETTER = {"severe": "S", "attention": "F", "no_data": "A", "handled": "K", "ok": "R"}
EVENT_HU = {
    "created": "keletkezett",
    "re_triggered": "ismételt aktiválódás",
    "trigger_corrected": "kiváltó adat javítva",
    "rule_changed": "szabály módosult",
}
WINDOW_DAYS = 7
WINDOW_COUNT = 3
CRITICAL = 180


def _git(*args: str) -> str:
    try:
        return subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "ismeretlen"


def _when(value: str | None) -> str:
    """Pl. „16. nap 07:32" (a forgatókönyv napja, szeptember)."""
    if not value:
        return "nincs"
    at = datetime.fromisoformat(value)
    return f"{at.day}. nap {at:%H:%M}"


def _hours(value: float | None) -> str:
    if value is None:
        return "nincs"
    return f"{value:.2f}".replace(".", ",") + " óra"


def _ms(value: float) -> str:
    return f"{value:.1f}".replace(".", ",")


def _yes(value: bool) -> str:
    return "igen" if value else "nem"


def load_scenarios() -> list[dict[str, Any]]:
    files = sorted(SCEN_DIR.glob("[0-9]_*.json"))
    return [json.loads(f.read_text(encoding="utf-8")) for f in files]


def _readings_from(result: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """A forgatókönyv mérései a generátorból (a címkéjükkel)."""
    from evaluation.scenarios import build

    scenario = build(result["kulcs"])
    return {
        r.label: {"at": r.measured_at, "sys": r.systolic, "dia": r.diastolic}
        for r in scenario.readings
    }


def _in_window(readings: dict[str, dict[str, Any]], label: str) -> int:
    """Hány 140/90 feletti mérés van a mérés 7 napos ablakában (vele együtt)."""
    end = readings[label]["at"]
    start = end - timedelta(days=WINDOW_DAYS)
    return sum(
        1
        for r in readings.values()
        if start <= r["at"] <= end and (r["sys"] > 140 or r["dia"] > 90)
    )


def differences(result: dict[str, Any]) -> list[str]:
    """Az eltérések soronként, az adatokból (egy mondat egy eltérés)."""
    base = result["alapvonal"]
    engine = result["szabalymotor"]
    readings = _readings_from(result)
    lines: list[str] = []
    alert_triggers: dict[str, list[str]] = {}
    for alert in engine["riasztasok"]:
        for event in alert["esemenyek"]:
            for trigger in event["kivalto_adatok"]:
                alert_triggers.setdefault(trigger["adat"], []).append(
                    f"{alert['szabaly']}. szabály, {EVENT_HU[event['esemeny']]}"
                )
    signal_labels = [s["adat"] for s in base["jelzesek"]]
    # Melyik adat váltott ki maga eseményt (az esemény legújabb kiváltó adata).
    caused = {
        e["kivalto_adatok"][-1]["adat"]
        for a in engine["riasztasok"]
        for e in a["esemenyek"]
        if e["esemeny"] in ("created", "re_triggered") and e["kivalto_adatok"]
    }
    # 1. Alapvonal-jelzések, amelyek idején a motor nem ad eseményt.
    for signal in base["jelzesek"]:
        label = signal["adat"]
        reading = readings.get(label)
        if label in caused or reading is None:
            continue
        count = _in_window(readings, label)
        text = (
            f"{label} ({reading['sys']}/{reading['dia']} Hgmm, {_when(signal['ido'])}): az "
            f"alapvonal jelez; a szabálymotor ekkor nem, mert a 7 napos ablakban {count} "
            f"határsértő mérés van ({WINDOW_COUNT} kellene)"
        )
        if reading["sys"] <= CRITICAL:
            text += f", és a szisztolés nem haladja meg a {CRITICAL}-at"
        later = alert_triggers.get(label, [])
        if later:
            text += f"; később kiváltó adatként szerepel ({later[0]})"
        lines.append(text + ".")
    for alert in engine["riasztasok"]:
        created = next(e for e in alert["esemenyek"] if e["esemeny"] == "created")
        created_labels = [t["adat"] for t in created["kivalto_adatok"]]
        new_label = created_labels[-1] if created_labels else None
        rest = [e for e in alert["esemenyek"] if e["esemeny"] == "re_triggered"]
        rule = f"{_az(alert['szabaly'])} {alert['szabaly']}. szabály"
        if new_label in signal_labels:
            lines.append(
                f"{new_label}: mindkét módszer jelez ugyanakkor ({_when(created['ido'])}); a "
                f"szabálymotor riasztását {rule} nyitja "
                f"(kiváltó adat: {', '.join(created_labels)})."
            )
        else:
            lines.append(
                f"{_az(alert['szabaly']).capitalize()} {alert['szabaly']}. szabály "
                f"[{alert['szabaly_nev']}] riasztása "
                f"{_when(created['ido'])}-kor nyílik ({', '.join(created_labels)}); "
                + _why_baseline_silent(result, alert, created)
            )
        if rest:
            labels = [e["kivalto_adatok"][-1]["adat"] for e in rest]
            in_base = [label for label in labels if label in signal_labels]
            text = (
                f"A riasztás nyitva marad (orvosi lezárás nincs), ezért a további "
                f"{len(rest)} kiváltó adat ({_span(labels)}) ismételt aktiválódás, nem új riasztás"
            )
            if in_base:
                text += f"; az alapvonal ezek közül {len(in_base)} esetben külön jelzést ad"
            lines.append(text + ".")
        corrected = [e for e in alert["esemenyek"] if e["esemeny"] == "trigger_corrected"]
        for event in corrected:
            # [eredeti, javított]: „m12 helyett m12j".
            pair = " helyett ".join(t["adat"] for t in event["kivalto_adatok"])
            holds = "továbbra is teljesül" if event["feltetel_teljesul"] else "már nem teljesül"
            lines.append(
                f"{_when(event['ido'])}: a javítás ({pair}) „kiváltó adat javítva” eseményt ad, "
                f"a feltétel {holds}; "
                f"a riasztás nyitva marad, felülvizsgálandó jelöléssel "
                f"({_yes(alert['felulvizsgalando'])}); az alapvonal jelzése sem vonódik vissza."
            )
    for missed in engine.get("elmulasztott_alkalmak", []):
        label = missed["adat"]
        if label in alert_triggers:
            continue
        when = _when(missed["lezarva"])
        if label.startswith("alkalom k"):
            lines.append(
                f"Az {label} elmulasztva ({when}): csak a státuszt érinti; a szabálykészletben "
                "kérdőívre nincs elmaradt adat szabály, az alapvonal sem jelez."
            )
            continue
        closed = datetime.fromisoformat(missed["lezarva"])
        day = int(label[-2:])
        later = [
            name
            for name, r in readings.items()
            if r["at"] + timedelta(minutes=2) < closed and r["at"].day > day
        ]
        text = f"Az {label} elmulasztva ({when}): nem ad ismételt aktiválódást"
        if later:
            last = max(later, key=lambda name: readings[name]["at"])
            text += (
                f"; a lezárásakor már van későbbi, teljesített alkalom ({last}), így a "
                "legutóbbi két lezárt vérnyomás-alkalom nem mind elmulasztott"
            )
        lines.append(text + ".")
    first_day = engine["elso_nem_rendben_statusz_nap"]
    if first_day is not None:
        first_alert_day = engine["riasztasok"][0]["nap"] if engine["riasztasok"] else None
        if first_alert_day is None or first_day < first_alert_day:
            row = next(s for s in engine["statusz_naponta"] if s["nap"] == first_day)
            lines.append(
                f"A szabálymotor státusza már a {first_day}. nap 23:00-kor "
                f"{STATUS_HU[row['statusz']]} ({', '.join(sorted(set(row['okok'])))}), "
                "a riasztás előtt; az alapvonalnak nincs ilyen állapota."
            )
    if not lines:
        lines.append("Nincs eltérés: egyik módszer sem jelez.")
    return lines


def _scenario(results: list[dict[str, Any]], key: str) -> dict[str, Any] | None:
    return next((r for r in results if r["kulcs"] == key), None)


def _missing_note(results: list[dict[str, Any]]) -> str:
    r = _scenario(results, "adathiany")
    if r is None or not r["szabalymotor"]["riasztasok"]:
        return ""
    day = r["szabalymotor"]["riasztasok"][0]["nap"]
    return (
        f"A {r['forgatokonyv']}. forgatókönyvben a {day}. naptól a nyitott elmaradt adat "
        "riasztás a státuszt Figyelemre emeli, az alkalom ekkor már csak további ok."
    )


def _rule_param(rule_type: str, key: str) -> int:
    from seed.demo import DEMO_RULES

    return next(int(p[key]) for t, _, p in DEMO_RULES if t.value == rule_type and key in p)


def _delay_derivation(results: list[dict[str, Any]]) -> list[str]:
    """A késések levezetése a szabályparaméterekből és a forgatókönyv adataiból; a
    levezetett értéket a mért késéssel összeveti (egész órára)."""
    from app.services.measurements import MAX_BACKDATE
    from evaluation.scenarios import FILL_DAYS
    from evaluation.simulate import TICK

    out = []

    def check(r: dict[str, Any], expected: float) -> str:
        measured = r["szabalymotor"]["kesleltetes_ora"]
        ok = measured is not None and int(measured) == int(expected)
        return f"mért: {_hours(measured)}" + ("" if ok else " (ELTÉR a levezetéstől)")

    if r := _scenario(results, "romlas"):
        count = _rule_param("window", "count")
        expected = (count - 1) * 24
        out.append(
            f"- {r['forgatokonyv']}. forgatókönyv: (count − 1) × 1 nap = ({count} − 1) × 24 "
            f"= {expected} óra, mert napi mérésnél az időablakos szabály a {count}. határsértő "
            f"mérésnél nyit (a rögzítés a mérés után 2 perccel történik); {check(r, expected)}."
        )
    if r := _scenario(results, "adathiany"):
        consecutive = _rule_param("missing_data", "consecutive_missed")
        onset = datetime.fromisoformat(r["kezdopont"])
        to_midnight = 24 - onset.hour - onset.minute / 60
        catch_up = MAX_BACKDATE.total_seconds() / 3600
        expected = to_midnight + catch_up + (consecutive - 1) * 24
        out.append(
            f"- {r['forgatokonyv']}. forgatókönyv: {to_midnight:g} + {catch_up:g} + "
            f"({consecutive} − 1) × 24 = {expected:g} óra: az első elmaradt alkalom "
            f"határidejétől ({onset:%H:%M}) az időszak végéig (éjfél) {to_midnight:g} óra, utána "
            f"a {catch_up:g} órás pótlási ablak (ekkor zárul elmulasztottra), és a riasztáshoz "
            f"{consecutive} egymást követő elmulasztás kell, napi előírásnál "
            f"{consecutive - 1} nappal később; {check(r, expected)}. A szimulációban a "
            f"háttérfolyamat {int(TICK.total_seconds() // 3600)} óránként, egész órakor fut, "
            "így éjfélkor is; ez az alsó határ, egy tetszőleges fázisban, óránként futó "
            f"háttérfolyamat {expected:g} és {expected + 1:g} óra között jelez."
        )
    if r := _scenario(results, "kerdoiv"):
        trend = _rule_param("questionnaire", "trend_count")
        interval = FILL_DAYS[1] - FILL_DAYS[0]
        expected = (trend - 2) * interval * 24
        out.append(
            f"- {r['forgatokonyv']}. forgatókönyv: (trend_count − 2) × {interval} nap = "
            f"({trend} − 2) × {interval * 24} = {expected} óra: a kezdőpont a 2. (első romló) "
            f"kitöltés, a trendhez {trend} szigorúan növekvő kitöltés kell, a kitöltések "
            f"{interval} naponta jönnek; {check(r, expected)}."
        )
    return out


def _why_baseline_silent(
    result: dict[str, Any], alert: dict[str, Any], created: dict[str, Any]
) -> str:
    """Miért nem jelez az alapvonal a motor riasztására, az adatokból."""
    if alert["szabaly_tipus"] == "missing_data":
        return "az alapvonal elmaradt adatra nem jelez (nincs mihez határt kötnie)."
    if alert["szabaly_tipus"] == "questionnaire":
        limit = result["alapvonal"].get("pontszamhatar")
        scores = [t["pontszam"] for t in created["kivalto_adatok"] if "pontszam" in t]
        return (
            f"az alapvonal a kérdőívnél a pontszámhatárt ({limit} pont) figyeli, a kitöltések "
            f"pontszáma ({', '.join(str(s) for s in scores)}) ez alatt marad, ezért nem jelez; "
            "a szabálymotor többlete itt a romló trend felismerése."
        )
    return "az alapvonal erre nem jelez."


def _days(days: list[int]) -> str:
    if not days:
        return "nincs"
    return f"{days[0]}-{days[-1]}. nap ({len(days)} nap)"


def _engine_total(result: dict[str, Any]) -> int:
    engine = result["szabalymotor"]
    return engine["riasztasok_szama"] + engine["ismetelt_aktivalodasok_szama"]


def _az(number: int) -> str:
    """Névelő a sorszám elé (az 1., az 5., a 2.)."""
    return "az" if number in (1, 5) else "a"


def _span(labels: list[str]) -> str:
    if len(labels) <= 3:
        return ", ".join(labels)
    return f"{labels[0]} ... {labels[-1]}"


def _comparison_table(results: list[dict[str, Any]]) -> list[str]:
    out = [
        "| # | Forgatókönyv | Kezdőpont | Alapvonal: jelzés | Alapvonal: első | Alapvonal: késés "
        "| Motor: riasztás | Motor: ismételt akt. | Motor: első riasztás | Motor: késés "
        "| Motor: első nem Rendben nap |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        b, e = r["alapvonal"], r["szabalymotor"]
        out.append(
            f"| {r['forgatokonyv']} | {r['nev']} | {_when(r['kezdopont'])} "
            f"| {b['jelzesek_szama']} | {_when(b['elso_jelzes'])} | {_hours(b['kesleltetes_ora'])} "
            f"| {e['riasztasok_szama']} | {e['ismetelt_aktivalodasok_szama']} "
            f"| {_when(e['elso_riasztas'])} | {_hours(e['kesleltetes_ora'])} "
            f"| {e['elso_nem_rendben_statusz_nap'] or 'nincs'} |"
        )
    return out


def _explainable(result: dict[str, Any]) -> bool:
    return all(
        ev["szabalyverzio"] is not None and ev["kivalto_adatok"]
        for a in result["szabalymotor"]["riasztasok"]
        for ev in a["esemenyek"]
        if ev["esemeny"] in ("created", "re_triggered", "trigger_corrected")
    )


def _claim_section(results: list[dict[str, Any]]) -> list[str]:
    out = [
        "Az állítás: a verziózott, magyarázható szabálykiértékelés ugyanazokon az adatokon "
        "kevesebb és magyarázható jelzést ad, mint az egyszerű küszöbfigyelés, felismeri az "
        "adathiányt és a romló kérdőív-trendet, cserébe ismétlődő eltérésnél később jelez.",
        "",
        "| # | Forgatókönyv | Jelzésszám: alapvonal / motor riasztás (+ ismételt akt.) "
        "| Kevesebb riasztás? | Minden esemény magyarázható? | Adathiány riasztás | "
        "Kérdőív-trend riasztás | Első jelzés: motor később? |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        b, e = r["alapvonal"], r["szabalymotor"]
        nb, ne = b["jelzesek_szama"], e["riasztasok_szama"]
        fewer = "igen" if ne < nb else ("egyenlő" if ne == nb else "nem, több")
        if b["elso_jelzes"] and e["elso_riasztas"]:
            later_h = (
                datetime.fromisoformat(e["elso_riasztas"])
                - datetime.fromisoformat(b["elso_jelzes"])
            ).total_seconds() / 3600
            later = (
                f"igen, {_hours(round(later_h, 2)).removesuffix(' óra')} órával"
                if later_h > 0
                else ("egyszerre" if later_h == 0 else "nem, korábban")
            )
        elif b["elso_jelzes"]:
            later = "a motor nem jelez"
        elif e["elso_riasztas"]:
            later = "az alapvonal nem jelez"
        else:
            later = "egyik sem jelez"
        retrig = e["ismetelt_aktivalodasok_szama"]
        explained = _yes(_explainable(r)) if ne else "nincs riasztás"
        out.append(
            f"| {r['forgatokonyv']} | {r['nev']} | {nb} / {ne} (+{retrig}) "
            f"| {fewer} | {explained} | {_yes(e['adathiany_felismerve'])} "
            f"| {_yes(e['kerdoiv_trend_felismerve'])} | {later} |"
        )
    fewer_cases = [
        r["forgatokonyv"]
        for r in results
        if r["szabalymotor"]["riasztasok_szama"] < r["alapvonal"]["jelzesek_szama"]
    ]
    equal_cases = [
        r["forgatokonyv"]
        for r in results
        if r["szabalymotor"]["riasztasok_szama"] == r["alapvonal"]["jelzesek_szama"]
    ]
    more_cases = [
        r["forgatokonyv"]
        for r in results
        if r["szabalymotor"]["riasztasok_szama"] > r["alapvonal"]["jelzesek_szama"]
    ]
    later_cases = [
        r["forgatokonyv"]
        for r in results
        if r["alapvonal"]["elso_jelzes"]
        and r["szabalymotor"]["elso_riasztas"]
        and r["szabalymotor"]["elso_riasztas"] > r["alapvonal"]["elso_jelzes"]
    ]
    fired_rules = {a["szabaly"] for r in results for a in r["szabalymotor"]["riasztasok"]}
    never = [n for n in range(1, 7) if n not in fired_rules]
    out += [
        "",
        "Amit a számok mutatnak:",
        "",
        f"- Kevesebb riasztás az alapvonal jelzéseinél {len(fewer_cases)} forgatókönyvben "
        f"({_list(fewer_cases)}.), egyenlő {len(equal_cases)}-ben ({_list(equal_cases)}.), "
        f"több {len(more_cases)}-ben ({_list(more_cases)}.); ez utóbbiakban azért, mert a "
        "jelenségre az alapvonal meghatározása szerint nem jelez (lásd lent).",
        f"- A „később jelez” rész {len(later_cases)} forgatókönyvön nyugszik "
        f"({_list(later_cases)}.).",
        "- Ha az ismételt aktiválódásokat is jelzésnek számítjuk (riasztás + ismételt "
        "aktiválódás), a számok: "
        + "; ".join(
            f"{r['forgatokonyv']}.: {r['alapvonal']['jelzesek_szama']} / {_engine_total(r)}"
            for r in results
        )
        + " (alapvonal / motor).",
        "- A „több” esetek: az adathiánynál az alapvonalnak nincs mihez határt kötnie, "
        "ezért elmaradt adatra nem jelez; a romló kérdőívnél az alapvonal a pontszámhatárt "
        "figyeli, de az 5. forgatókönyv pontszámai a határ "
        f"({results[0]['alapvonal'].get('pontszamhatar')} pont) alatt maradnak, így nem "
        "jelez, a motor többlete a trend. Ezekben az összevetés a felismerést mutatja, nem "
        "a jelzésszám csökkenését.",
        "",
        "Kedvezőtlen vagy itt nem vizsgált:",
        "",
        *_unfavourable(results),
        f"- A szabálykészlet {', '.join(f'{n}.' for n in never)} szabálya egyik "
        "forgatókönyvben sem jelez, ezért ezek viselkedését ez az összevetés nem vizsgálja"
        + (
            " (a kérdőív sávszabályai: a pontszámok mindenhol a rendben sávban maradnak)."
            if {3, 4} <= set(never)
            else "."
        ),
    ]
    return out


def _unfavourable(results: list[dict[str, Any]]) -> list[str]:
    """Az orvosi beavatkozás hiánya miatt tartósan megmaradó státuszok, az adatokból."""
    out = []
    for r in results:
        engine = r["szabalymotor"]["statusz_naponta"]
        base = r["alapvonal"]["statusz_naponta"]
        if not r["szabalymotor"]["riasztasok"]:
            continue
        first = r["szabalymotor"]["riasztasok"][0]["nap"]
        tail = [s for s in engine if s["nap"] >= first]
        if r["kulcs"] == "javitas":
            base_clear = next(
                (s["nap"] for s in base if s["nap"] > first and s["statusz"] == "nincs_jelzes"),
                None,
            )
            out.append(
                f"- {r['forgatokonyv']}. {r['nev']}: a javított elírás után a motor státusza "
                f"a {tail[0]['nap']}. naptól a {tail[-1]['nap']}. napig "
                f"{STATUS_HU[tail[-1]['statusz']]} marad, mert orvos nem zárja le a "
                f"felülvizsgálandó riasztást; az alapvonal a {base_clear}. naptól nem jelez."
            )
        if r["kulcs"] == "adathiany":
            last_missed = max(r["szabalymotor"]["elmulasztott_alkalom_ok_napjai"])
            after = [s for s in engine if s["nap"] > last_missed]
            from evaluation.scenarios import build

            days = {reading.day for reading in build(r["kulcs"]).readings}
            resumed = min(d for d in days if d > 1 and d - 1 not in days)
            if after and all(s["statusz"] == after[0]["statusz"] for s in after):
                out.append(
                    f"- {r['forgatokonyv']}. {r['nev']}: a mérések a {resumed}. naptól újra "
                    f"érkeznek, a státusz mégis {STATUS_HU[after[0]['statusz']]} marad a "
                    f"{after[0]['nap']}-{after[-1]['nap']}. napon, mert a nyitott elmaradt "
                    "adat riasztást orvos nem zárja le."
                )
    return out


def _list(items: list[int]) -> str:
    return ", ".join(str(i) for i in items) if items else "egyik sem"


def _timeline_section(results: list[dict[str, Any]]) -> list[str]:
    out = [
        "Jelölés: S = Súlyos, F = Figyelem, A = Adathiány, K = Kezelve, R = Rendben "
        "(szabálymotor); az alapvonalnál J = a legutóbbi mérés határon kívül, - = nincs jelzés. "
        "Napi rögzítés 23:00-kor, 1-30. nap.",
        "",
        "| # | Módszer | 1-10. nap | 11-20. nap | 21-30. nap |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        engine = "".join(STATUS_LETTER[s["statusz"]] for s in r["szabalymotor"]["statusz_naponta"])
        base = "".join(
            "J" if s["statusz"] == "jelzes" else "-" for s in r["alapvonal"]["statusz_naponta"]
        )
        for name, row in (("motor", engine), ("alapvonal", base)):
            out.append(
                f"| {r['forgatokonyv']} | {name} | `{row[:10]}` | `{row[10:20]}` | `{row[20:]}` |"
            )
    out += [
        "",
        "Ábrák: `abrak/statusz_osszes.png` (mind a hat), forgatókönyvenként "
        "`abrak/statusz_<szám>_<kulcs>.png`.",
    ]
    return out


def _explanation_section(results: list[dict[str, Any]]) -> list[str]:
    out = [
        "Minden riasztás minden eseménye tárolja az alkalmazott szabályverziót és a kiváltó "
        "adatokat; az alábbi táblázat ezekből készül (a teljes adat: "
        "`forgatokonyvek/<szám>_<kulcs>.json`, `forgatokonyvek/riasztas_esemenyek.csv`).",
        "",
        "| # | Szabály (verzió) | Esemény | Idő | Kiváltó adatok |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        for alert in r["szabalymotor"]["riasztasok"]:
            for event in alert["esemenyek"]:
                version = event["szabalyverzio"] or {}
                triggers = []
                for t in event["kivalto_adatok"]:
                    if "hatarsertes" in t:
                        detail = ", ".join(t["hatarsertes"]) or "határon belül"
                        triggers.append(f"{t['adat']} ({detail})")
                    elif "pontszam" in t:
                        triggers.append(f"{t['adat']} ({t['pontszam']} pont, {t['sav']} sáv)")
                    else:
                        triggers.append(f"{t['adat']} ({t['allapot']})")
                out.append(
                    f"| {r['forgatokonyv']} | {alert['szabaly']}. {alert['szabaly_nev']} "
                    f"(v{version.get('verzio', '?')}) | {EVENT_HU[event['esemeny']]} "
                    f"| {_when(event['ido'])} | {'; '.join(triggers)} |"
                )
    return out


def scenario_report(results: list[dict[str, Any]]) -> list[str]:
    out = [
        "## 1. Összevetés: alapvonal és szabálymotor",
        "",
        "A forgatókönyvek és a beállítás leírása: `FORGATOKONYVEK.md`. A késés a kezdőponttól "
        "az első jelzésig (alapvonal) vagy az első riasztásig (szabálymotor) eltelt idő; a "
        "jelzés a rögzítés idején születik (a mérés után 2 perccel).",
        "",
        "Az alapvonal (a 11. fejezet szerint): minden 140 feletti szisztolés vagy 90 feletti "
        "diasztolés mérés egy jelzés, és minden kitöltés, amelynek pontszáma eléri a "
        f"{results[0]['alapvonal'].get('pontszamhatar')} pontot (a figyelmeztető sáv alsó "
        "határa), egy jelzés; elmaradt adatra nem jelez. Eltérés az M1 07-es dokumentumától "
        "(5. rész): ott a mérésnél csak a szisztolés 140-es határ szerepel; a diasztolés "
        "határ itt a motor 2. szabályával való egyezés miatt van benne, a jelzésszámokon "
        "ezekben a forgatókönyvekben nem változtat.",
        "",
        *_comparison_table(results),
        "",
        "| # | Alapvonal: értesítés | Motor: e-mail-értesítés (kézbesítési sor) "
        "| Motor: elmulasztott alkalom | Motor: adathiány riasztás | Motor: kérdőív-trend "
        "riasztás | Motor: Adathiány státuszú napok | Motor: napok lejárt határidejű vagy "
        "elmulasztott alkalom okkal |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        b, e = r["alapvonal"], r["szabalymotor"]
        out.append(
            f"| {r['forgatokonyv']} | {b['ertesitesek_szama']} | {e['email_ertesitesek_szama']} "
            f"| {e['elmulasztott_alkalmak_szama']} | {_yes(e['adathiany_felismerve'])} "
            f"| {_yes(e['kerdoiv_trend_felismerve'])} "
            f"| {_days(e['adathiany_statusz_napjai'])} "
            f"| {_days(e['elmulasztott_alkalom_ok_napjai'])} |"
        )
    out += [
        "",
        "Az alapvonal értesítésszáma a meghatározása szerint a jelzésszámmal egyenlő; a "
        "motor e-mailt csak új riasztásnál ad, ismételt aktiválódásnál nem. Az Adathiány "
        "státuszú napok és a lejárt határidejű vagy elmulasztott alkalom okú napok külön "
        "oszlopban vannak (a határidő után az alkalom még pótolható, elmulasztottra csak a "
        "pótlási ablak végén zárul). " + _missing_note(results),
        "",
        "A késések a szabályok paramétereiből adódnak:",
        "",
        *_delay_derivation(results),
        "",
        "Ábra: `abrak/jelzesek_forgatokonyvenkent.png`.",
        "",
        "### Eltérések forgatókönyvenként",
        "",
    ]
    for r in results:
        out.append(f"**{r['forgatokonyv']}. {r['nev']}**")
        out.append("")
        out += [f"- {line}" for line in differences(r)]
        out.append("")
    out += ["### Az állítás és az adatok", "", *_claim_section(results), ""]
    out += ["### Státusz naponta", "", *_timeline_section(results), ""]
    out += ["### A riasztások magyarázata", "", *_explanation_section(results), ""]
    return out


# -- teljesítmény -------------------------------------------------------------


def _row(name: str, cells: list[dict[str, Any] | None]) -> str:
    parts = [
        f"{_ms(c['ido']['median_ms'])} / {_ms(c['ido']['p95_ms'])}" if c else "-" for c in cells
    ]
    n = next((c["ido"]["n"] for c in cells if c), None)
    # A legközelebbi rangú 95. percentilis 20 mérés alatt a legnagyobb érték.
    label = "medián / max" if n is not None and n < 20 else "medián / p95"
    return f"| {name} (n = {n}; {label}) | " + " | ".join(parts) + " |"


def _line(name: str, values: list[Any]) -> str:
    return f"| {name} | " + " | ".join(str(v) for v in values) + " |"


def _cohort(data: dict[str, Any], name: str) -> list[dict[str, Any]]:
    return [s for s in data["betegek"] if s.get("kohorsz", "egyszeru") == name]


def _status_mix(step: dict[str, Any]) -> str:
    counts = step["beteglista"]["statuszok"]
    return ", ".join(f"{STATUS_HU[k]} {counts[k]}" for k in STATUS_HU if k in counts)


def _patients_table(steps: list[dict[str, Any]]) -> list[str]:
    out = [
        "| Mérés | " + " | ".join(f"{s['betegek_orvosonkent']} beteg" for s in steps) + " |",
        "|---|" + "---|" * len(steps),
        _line(
            "**SQL-utasítás, beteglista (1. / 2. hívás)**",
            [
                "**{utasitas_elso_hivas} / {utasitas_masodik_hivas}**".format(**s["beteglista"])
                for s in steps
            ],
        ),
        _line("**SQL-utasítás, riasztáslista**", [s["riasztaslista"]["utasitas"] for s in steps]),
        _row("GET /api/doctor/patients (beteglista)", [s["beteglista"] for s in steps]),
        _row("GET /api/alerts (riasztáslista)", [s["riasztaslista"] for s in steps]),
        _row("háttérfolyamat, nyugalmi futás", [s["hatterfolyamat"] for s in steps]),
        _row(
            "háttérfolyamat, zárással (lásd lent)",
            [s.get("hatterfolyamat_zarassal") for s in steps],
        ),
        _line(
            "a zárásos futás: elmulasztottra zárt alkalom / új riasztás",
            [
                "{lezart_alkalmak} / {uj_riasztasok}".format(**s["hatterfolyamat_zarassal"])
                if "hatterfolyamat_zarassal" in s
                else "-"
                for s in steps
            ],
        ),
        _line("státuszok a listán", [_status_mix(s) for s in steps]),
        _line("riasztás a riasztáslistán", [s["riasztaslista"]["riasztasok"] for s in steps]),
        _line("betegek összesen az adatbázisban", [s["betegek_osszesen"] for s in steps]),
        _line("betöltés ideje (mp)", [_ms(s["betoltes_mp"]) for s in steps]),
        "",
    ]
    return out


def _chunk_growth(steps: list[dict[str, Any]]) -> str:
    """Mely utasítások futnak a legnagyobb lépcsőn többször, mint a kisebbiken."""
    if len(steps) < 2:
        return "nincs adat"
    small = steps[-2]["beteglista"].get("ismetlodo_utasitasok", {})
    large = steps[-1]["beteglista"].get("ismetlodo_utasitasok", {})
    grown = [(k, v, small.get(k, 1)) for k, v in large.items() if v > small.get(k, 1)]
    return "; ".join(f"`{k[:50]}...` {old}× helyett {v}×" for k, v, old in grown) or "nincs"


def _growth(steps: list[dict[str, Any]]) -> list[str]:
    """Mi fut többször a beteglista második hívásában (azonos SQL-szöveg), lépcsőnként."""
    out = []
    for s in steps:
        repeated = s["beteglista"].get("ismetlodo_utasitasok", {})
        if not repeated:
            continue
        parts = "; ".join(f"{v}× `{k[:70]}...`" for k, v in repeated.items())
        out.append(f"- {s['betegek_orvosonkent']} beteg: {parts}")
    return out


def _time_vs_statements() -> list[str]:
    """Idő és utasításszám viszonya előtte és utána, a lista-mérések adataiból."""
    before = PERF_DIR / "lista_elotte.json"
    after = PERF_DIR / "lista_utana.json"
    if not (before.exists() and after.exists()):
        return []
    b = json.loads(before.read_text(encoding="utf-8"))["lista"]
    a = json.loads(after.read_text(encoding="utf-8"))["lista"]
    per_statement = [b[k]["ido"]["median_ms"] / b[k]["utasitas_masodik_hivas"] for k in b if k in a]
    out = [
        "- A régi beteglista-kódnál (c234004) az idő nagyjából az utasításszámmal arányos: "
        f"utasításonként {_ms3(min(per_statement))} és {_ms3(max(per_statement))} ms között "
        "(medián idő / utasításszám, minden lépcsőn).",
    ]
    for prefix, name in (("p", "egyszerű"), ("v", "vegyes")):
        small, large = a.get(f"{prefix}100"), a.get(f"{prefix}1000")
        first = a.get(f"{prefix}10")
        if not (small and large and first):
            continue
        slope = (large["ido"]["median_ms"] - small["ido"]["median_ms"]) / 900
        out.append(
            f"- Az új kódnál ({name} kohorsz) az utasításszám 10, 100 és 1000 betegnél "
            f"{first['utasitas_masodik_hivas']}, {small['utasitas_masodik_hivas']} és "
            f"{large['utasitas_masodik_hivas']}, az idő {_ms(first['ido']['median_ms'])}, "
            f"{_ms(small['ido']['median_ms'])} és {_ms(large['ido']['median_ms'])} ms: az idő "
            "nem az utasításszámmal, hanem nagyjából a betöltött és sorosított sorok számával "
            f"nő, 100 és 1000 beteg között betegenként kb. {_ms3(slope)} ms."
        )
    return out


def perf_report() -> list[str]:
    path = PERF_DIR / "meresek.json"
    if not path.exists():
        return [
            "## 2. Teljesítménymérés",
            "",
            "Még nem futott (`uv run python -m evaluation.perf`).",
            "",
        ]
    data = json.loads(path.read_text(encoding="utf-8"))
    env = data["kornyezet"]
    rep = env["ismetles"]
    ping = env.get("select_1")
    out = [
        "## 2. Teljesítménymérés (NF4)",
        "",
        "Az NF4 követelmény szó szerint (docs/M1/02_kovetelmenyek.md, 103-105. sor): "
        "„**NF4. Teljesítmény:** a kiértékelés futásideje és a kulcs API-végpontok "
        "válaszideje mérve, növekvő adatmennyiségnél (nagyságrendi lépcsők), táblázatban és "
        "grafikonon dokumentálva.” Számszerű határt a követelmény nem ad.",
        "",
        "Mérőkörnyezet:",
        "",
        f"- mért kód: commit {env.get('commit', 'ismeretlen')}"
        + (
            " (a munkapéldány nem commitolt módosításaival)"
            if env.get("munkapeldany_modositott")
            else ""
        ),
        f"- dátum: {env['datum']}; gép: {env['os']}, {env['processzor']}, "
        f"{env['logikai_magok']} logikai mag",
        f"- Python {env['python']}, SQLAlchemy {env['sqlalchemy']}, FastAPI {env['fastapi']}",
        f"- {env['postgresql'].split(' on ')[0]}, {env['adatbazis_kapcsolat']}",
        f"- HTTP: {env['http']}; egy kérés egyszerre (párhuzamos terhelés nincs)",
        f"- ismétlés: {rep['bemelegites']} bemelegítő hívás, utána olvasó végpont "
        f"{rep['olvaso_vegpont']}, író végpont {rep['iro_vegpont']}, szolgáltatás "
        f"{rep['szolgaltatas']}, háttérfolyamat {rep['hatterfolyamat']} mérés; a cellákban "
        "medián / 95. percentilis ezredmásodpercben (20 mérés alatt a 95. percentilis "
        "helyett a legnagyobb érték, a sor nevében jelölve), a sor nevében az ismétlésszám (n)",
        "",
        "Hogyan olvasandók a számok:",
        "",
        "- Mindkét szám mást mutat. Az SQL-utasítások száma a lekérdezések szerkezetét "
        "(gépfüggetlen: nő-e a betegek vagy riasztások számával); az idő a teljes munkát "
        "ezen a gépen (lekérdezések, betöltött és sorosított sorok).",
    ]
    if ping:
        out.append(
            f"- Egy üres lekérdezés (`select 1`) oda-vissza ideje ezen a gépen medián "
            f"{_ms3(ping['median_ms'])} ms, p95 {_ms3(ping['p95_ms'])} ms (n = {ping['n']}). "
            "Az alkalmazás és az adatbázis között itt a Windows-gép és a Docker Desktop "
            "konténere áll."
        )
    out += [
        *_time_vs_statements(),
        "- A compose-telepítésben (api és db közös Docker-hálózaton) az abszolút értékek "
        "mások lesznek.",
        "- Az író kérések és a háttérfolyamat egy visszagörgetett külső tranzakcióban futnak, "
        "így minden ismétlés ugyanazt az adatállapotot látja. A végpont commitja ekkor "
        "RELEASE SAVEPOINT (nincs WAL-írás), tehát a commit költsége nincs a számokban.",
        "",
        "### Betegek száma orvosonként",
        "",
        "Két kohorsz, lépcsőnként új orvos a saját betegeivel; a háttérfolyamat az adatbázis "
        "összes betegén fut. Betegenként: a demó szabálykészlete (6 szabály), napi "
        "vérnyomás- és heti kérdőív-előírás 30 napra, napi mérés, heti kitöltések. Az utolsó "
        "három nap mérése a valódi kiértékelésen megy át, i a beteg sorszáma (0-tól):",
        "",
        "- i % 3 == 0: mindhárom mérés 150/95, a harmadiknál időablakos riasztás (közepes); "
        "ha i % 10 == 0 is, a középső mérés 185/95, ez súlyos küszöbriasztást is nyit;",
        "- i % 10 == 0 és i % 3 ≠ 0: csak a középső mérés 185/95, így csak súlyos "
        "küszöbriasztás (az időablakhoz egy határsértő mérés kevés);",
        "- a többi betegnél a mérések rendben vannak.",
        "- Egyszerű kohorsz: csak a fentiek (Súlyos, Figyelem, Rendben).",
        "- Vegyes kohorsz: ezen felül i % 5 == 1 esetén a mérések 150/95-ösek (időablakos "
        "riasztás), és az orvos a betöltés végén lezárja a riasztást, utána nincs rendben "
        "lévő adat (Kezelve, ha nincs más nyitott riasztás); i % 5 == 2 esetén, ha a betegnek "
        "nincs riasztása, elmarad az utolsó lezárult heti kitöltés (Adathiány).",
        "",
        "A betöltés végén egy háttérfolyamat-futás. Az eredő státuszok lépcsőnként a "
        "táblázatok „státuszok a listán” sorában.",
        "",
        "A zárásos háttérfolyamat-futás előkészítése (nem mért, visszagörgetve): az orvos "
        "betegeinél a vérnyomás-alkalmak a 4 nappal ezelőtti naptól újra esedékesek, mintha "
        "a beteg azóta nem mért volna. A futás betegenként 2 alkalmat zár elmulasztottra, és "
        "az elmaradt adat szabály betegenként új riasztást nyit e-mail-sorral. A nyugalmi "
        "futásban nincs nyitandó vagy zárandó alkalom (csak a keresés költsége).",
        "",
    ]
    for cohort, title in (("egyszeru", "Egyszerű kohorsz"), ("vegyes", "Vegyes kohorsz")):
        steps = _cohort(data, cohort)
        if steps:
            out += [f"**{title}**", "", *_patients_table(steps)]
    mixed = _cohort(data, "vegyes")
    simple = _cohort(data, "egyszeru")
    if mixed:
        growth = ", ".join(
            f"{s['beteglista']['okok'].get('closed_awaiting_data', 0)} jelölt: "
            f"{s['beteglista']['utasitas_masodik_hivas']} utasítás"
            for s in mixed
        )
        out += [
            "A beteglista utasításszáma a vegyes kohorszban a Kezelve-jelöltek számával nő "
            f"({growth}): "
            "lezárt riasztásonként (amelynek szabályán nincs nyitott riasztás) egy lekérdezés "
            "marad, a status.py handled_reasons → ok_data_since hívása (jött-e a lezárás óta "
            "rendben lévő adat). Az egyszerű kohorszban ilyen beteg nincs; ott a szám 10 és "
            "100 beteg között nem változik, 1000 betegnél kissé nagyobb (lásd lent).",
            "",
            "A többször futó utasítások a második hívásban (azonos SQL-szöveg):",
            "",
            "Egyszerű kohorsz:",
            "",
            *_growth(simple),
            "",
            "Vegyes kohorsz:",
            "",
            *_growth(mixed),
            "",
            "Az egyszerű kohorszban 1000 betegnél azért több az utasítás, mert a SQLAlchemy "
            "selectinload legfeljebb 500 azonosítót tesz egy IN-feltételbe, így 500 felett "
            "ugyanaz a betöltés több utasításra oszlik: a fenti listában 1000 betegnél "
            + _chunk_growth(simple)
            + ". Ez lépcsőzetes (500 azonosítónként egy további utasítás), nem betegenkénti "
            "növekedés.",
            "",
        ]
    out += _before_after()
    out += _alert_before_after()
    msteps = data["meresek"]
    if msteps:
        out += [
            "### Mérések száma egy betegnél",
            "",
            "Egy beteg óránkénti vérnyomásméréssel (a legrégebbi a lépcsőtől függően akár "
            "évekkel korábbi); a 7 napos ablakba így legfeljebb 168 mérés esik. Két nyitott "
            "riasztás (időablakos és súlyos küszöb). A mérési előzmény végpontja a grafikon "
            "hívása (limit=500), ezért legfeljebb 500 mérést ad vissza.",
            "",
            "A határsértő POST a már nyitott időablakos riasztásba fut, tehát az ismételt "
            "aktiválódás útját méri. Az új riasztás útját (riasztás létrehozása és e-mail-sor) "
            "külön sor méri: ott előkészítésként (nem mért) a beteg nyitott riasztásai lezárt "
            "állapotba kerülnek, így a határsértő mérés új időablakos riasztást nyit.",
            "",
            "| Mérés | "
            + " | ".join(f"{s['meresek_beteg']:,}".replace(",", " ") + " mérés" for s in msteps)
            + " |",
            "|---|" + "---|" * len(msteps),
            _line(
                "**SQL-utasítás: fejléc / előzmény / riasztások**",
                [
                    f"**{s['adatlap_fejlec']['utasitas']} / {s['meresi_elozmeny_500']['utasitas']}"
                    f" / {s['riasztasok_lezartakkal']['utasitas']}**"
                    for s in msteps
                ],
            ),
        ]
        rows = [
            ("GET /api/patients/{id} (adatlap fejléce)", "adatlap_fejlec"),
            ("GET /api/patients/{id}/measurements?limit=500 (grafikon)", "meresi_elozmeny_500"),
            ("GET /api/patients/{id}/alerts?include_closed=true", "riasztasok_lezartakkal"),
            ("POST mérés, rendben lévő érték", "rogzites_rendben"),
            ("POST mérés, határsértő, ismételt aktiválódás", "rogzites_hatarserto"),
            ("POST mérés, határsértő, új riasztás", "rogzites_uj_riasztas"),
            ("szolgáltatás: evaluate_measurement, rendben lévő", "kiertekeles_rendben"),
            ("szolgáltatás: evaluate_measurement, határsértő", "kiertekeles_hatarserto"),
            ("szolgáltatás: record_measurement, határsértő", "rogzites_szolgaltatas_hatarserto"),
        ]
        for name, key in rows:
            out.append(_row(name, [s.get(key) for s in msteps]))
        out.append(
            _line(
                "előzmény válasza (bájt)",
                [s["meresi_elozmeny_500"].get("valasz_bajt", "-") for s in msteps],
            )
        )
        out.append(_line("betöltés ideje (mp)", [_ms(s["betoltes_mp"]) for s in msteps]))
        out += ["", *_s6(msteps)]
    if "hatterfolyamat_vegso" in data:
        final = data["hatterfolyamat_vegso"]["ido"]
        out += [
            f"A háttérfolyamat nyugalmi futása a teljes betöltés után (minden beteg, az "
            f"óránkénti mérésekkel együtt): medián {_ms(final['median_ms'])}, p95 "
            f"{_ms(final['p95_ms'])} ms (n = {final['n']}).",
            "",
        ]
    out += _nf4(data)
    out += [
        "Ábrák: `abrak/valaszido_betegszam.png`, `abrak/hatterfolyamat_nyugalmi.png` (az "
        "adatbázis összes betegszáma szerint), `abrak/hatterfolyamat_zarassal.png`, "
        "`abrak/valaszido_meresszam.png`, `abrak/kiertekeles_meresszam.png`, "
        "`abrak/utasitasszam_beteglista.png`.",
        "",
    ]
    return out


def _ms3(value: float) -> str:
    return f"{value:.2f}".replace(".", ",")


def _s6(msteps: list[dict[str, Any]]) -> list[str]:
    """A két ugrás a mérésszám-táblában, a mért adatokból és a vizsgálat eredményéből."""
    first, second = msteps[0], msteps[1] if len(msteps) > 1 else None
    out = ["Két ugrás a táblázatban:", ""]
    if second:
        out.append(
            "- Mérési előzmény, 100 → 1 000 mérés: a válasz "
            f"{first['meresi_elozmeny_500'].get('valasz_bajt')} bájtról "
            f"{second['meresi_elozmeny_500'].get('valasz_bajt')} bájtra nő (100 helyett a "
            "limit szerinti 500 sor), az utasításszám változatlan; a többletidő a nagyobb "
            "válasz előállítása (500 mérés betöltése és JSON-sorosítása). 1 000 felett a "
            "válasz mérete már nem nő; az idő (medián) "
            + ", ".join(
                f"{s['meresek_beteg']:,}".replace(",", " ")
                + f" mérésnél {_ms(s['meresi_elozmeny_500']['ido']['median_ms'])} ms"
                for s in msteps[1:]
            )
            + ", vagyis 1 000 és "
            + f"{msteps[-1]['meresek_beteg']:,}".replace(",", " ")
            + " mérés között "
            + _pct(
                second["meresi_elozmeny_500"]["ido"]["median_ms"],
                msteps[-1]["meresi_elozmeny_500"]["ido"]["median_ms"],
            )
            + "."
        )
    ten_k = next((s for s in msteps if s["meresek_beteg"] == 10_000), None)
    last = msteps[-1]
    slowest = last["adatlap_fejlec"].get("leglassabb_utasitas") or []
    if slowest and ten_k:
        before = (ten_k["adatlap_fejlec"].get("leglassabb_utasitas") or [{}])[0].get("ms")
        explains = sorted(p.name for p in PERF_DIR.glob("explain_*.txt"))
        out.append(
            "- Adatlap fejléce, 10 000 → 100 000 mérés: a leglassabb utasítás a státusz "
            "„legutóbbi adat” lekérdezése (status.py last_data_by_patient: a beteg nem "
            "felülírt méréseinek legnagyobb mérési ideje), egy hívásban "
            f"{_ms(before) if before is not None else '?'} ms, illetve "
            f"{_ms(slowest[0]['ms'])} ms. A beteg minden mérés-sorát beolvassa, mert a "
            "measurements táblán csak a patient_id egyoszlopos indexe van, (patient_id, "
            "measured_at) összetett index nincs; így az idő a beteg méréseinek számával "
            "lineárisan nő. Ugyanez igaz az időablakos szabály lekérdezésére "
            "(window_violations: beteg, típus, measured_at tartomány): a 7 napos ablakon "
            "kívüli sorokat is be kell olvasnia, majd kiszűrnie; ez magyarázza a határsértő "
            "kiértékelés növekedését. A pontos végrehajtási terv a tábla statisztikáitól "
            "függ (más adatbázison más tervet is kaphat); a mért tervek: "
            + ", ".join(f"`teljesitmeny/{n}`" for n in explains)
            + ". Ezen nem változtattunk; az index a hallgató döntése."
        )
    out.append("")
    return out


def _pct(before: float, after: float) -> str:
    return f"{_ms(before)} ms-ról {_ms(after)} ms-ra, {round((after / before - 1) * 100)}%-kal nő"


def _before_after() -> list[str]:
    before = PERF_DIR / "lista_elotte.json"
    after = PERF_DIR / "lista_utana.json"
    if not (before.exists() and after.exists()):
        return []
    bdata = json.loads(before.read_text(encoding="utf-8"))
    adata = json.loads(after.read_text(encoding="utf-8"))
    b, a = bdata["lista"], adata["lista"]
    out = [
        "### A beteglista előtte és utána",
        "",
        f"Előtte: {bdata['kod']} (git archive, külön munkapéldányban, --app-root); utána: "
        f"{adata['kod']} ({_git('rev-parse', '--short', 'HEAD')} és a nem commitolt "
        "módosítások). Mindkettő ugyanazon, teljesen betöltött adatbázison fut, egymás után, "
        f"{adata['ismetles']} ismétléssel; az 1. hívás itt már nem nyit új alkalmat (a "
        "betöltés megnyitotta őket).",
        "",
    ]
    for prefix, title in (("p", "Egyszerű kohorsz"), ("v", "Vegyes kohorsz")):
        keys = [k for k in a if k.startswith(prefix)]
        if not keys:
            continue
        out += [
            f"**{title}**",
            "",
            "| Mérés | " + " | ".join(f"{k[1:]} beteg" for k in keys) + " |",
            "|---|" + "---|" * len(keys),
            _line(
                "**SQL-utasítás előtte (2. hívás)**",
                [f"**{b[k]['utasitas_masodik_hivas']}**" for k in keys],
            ),
            _line(
                "**SQL-utasítás utána (2. hívás)**",
                [f"**{a[k]['utasitas_masodik_hivas']}**" for k in keys],
            ),
            _row("válaszidő előtte, ms", [b[k] for k in keys]),
            _row("válaszidő utána, ms", [a[k] for k in keys]),
            "",
        ]
    out += [
        "Az új időszak utáni első hívást (amely még hiányzó alkalmakat nyit) itt nem mértük, "
        "mert a betöltés már megnyitja az alkalmakat.",
        "",
    ]
    return out


def _alert_before_after() -> list[str]:
    before = PERF_DIR / "riasztas_elotte.json"
    after = PERF_DIR / "riasztas_utana.json"
    if not (before.exists() and after.exists()):
        return []
    bdata = json.loads(before.read_text(encoding="utf-8"))
    adata = json.loads(after.read_text(encoding="utf-8"))
    b, a = bdata["riasztas"], adata["riasztas"]
    raw_same = [k for k in a if b[k]["valasz_sha256"] == a[k]["valasz_sha256"]]
    content_same = [
        k for k in a if b[k].get("valasz_sha256_id_szerint") == a[k].get("valasz_sha256_id_szerint")
    ]
    # Ugyanaz a (mostani) kód a fő mérésben is mért: ott a bájtos egyezést várjuk.
    main = json.loads((PERF_DIR / "meresek.json").read_text(encoding="utf-8"))
    main_hash = {
        ("p" if s.get("kohorsz", "egyszeru") == "egyszeru" else "v")
        + str(s["betegek_orvosonkent"]): s["riasztaslista"].get("valasz_sha256")
        for s in main["betegek"]
    }
    main_same = [k for k in a if main_hash.get(k) == a[k]["valasz_sha256"]]
    out = [
        "### A riasztáslista előtte és utána",
        "",
        f"Előtte: {bdata['kod']} (a végpont riasztásonként kérte le a magyarázat adatait, "
        f"explain_alert a cikluson belül); utána: {adata['kod']} (az összes riasztás "
        "magyarázata egyszerre, fajtánként egy-egy lekérdezéssel: services/alerts.py "
        "explain_alerts; az azonos súlyosságú és idejű riasztások sorrendjét az azonosító "
        f"dönti el). Ugyanazon az adatbázison, egymás után, {adata['ismetles']} ismétléssel.",
        "",
        "A válaszok összevetése (SHA-256 ujjlenyomat, a hat lépcsőn):",
        "",
        f"- tartalom, a sorokat azonosító szerint rendezve, előtte és utána azonos: "
        f"{len(content_same)} / {len(a)} lépcsőn;",
        f"- bájtra (sorrenddel együtt) azonos előtte és utána: {len(raw_same)} / {len(a)} "
        "lépcsőn"
        + (
            "; ahol eltér, ott csak a sorrend más (a tartalom azonos): a régi kódban az "
            "azonos súlyosságú és keletkezési idejű riasztások sorrendjét az adatbázis adta;"
            if len(content_same) == len(a)
            else "; a tartalom is eltér, lásd a nyers fájlokat;"
        ),
        f"- a mostani kód két külön mérése (fő mérés és ez) bájtra azonos: "
        f"{len(main_same)} / {len(a)} lépcsőn.",
        "",
    ]
    for prefix, title in (("p", "Egyszerű kohorsz"), ("v", "Vegyes kohorsz")):
        keys = [k for k in a if k.startswith(prefix)]
        if not keys:
            continue
        out += [
            f"**{title}**",
            "",
            "| Mérés | " + " | ".join(f"{k[1:]} beteg" for k in keys) + " |",
            "|---|" + "---|" * len(keys),
            _line("riasztás a listán", [a[k]["riasztasok"] for k in keys]),
            _line("**SQL-utasítás előtte**", [f"**{b[k]['utasitas']}**" for k in keys]),
            _line("**SQL-utasítás utána**", [f"**{a[k]['utasitas']}**" for k in keys]),
            _row("válaszidő előtte, ms", [b[k] for k in keys]),
            _row("válaszidő utána, ms", [a[k] for k in keys]),
            "",
        ]
    return out


def _nf4(data: dict[str, Any]) -> list[str]:
    worst = []
    for s in data["betegek"]:
        for key, name in (("beteglista", "beteglista"), ("riasztaslista", "riasztáslista")):
            worst.append(
                (
                    s[key]["ido"]["p95_ms"],
                    f"{name}, {s['betegek_orvosonkent']} beteg, "
                    f"{s.get('kohorsz', 'egyszeru')} kohorsz",
                )
            )
    for s in data["meresek"]:
        for key in (
            "adatlap_fejlec",
            "meresi_elozmeny_500",
            "riasztasok_lezartakkal",
            "rogzites_hatarserto",
        ):
            worst.append((s[key]["ido"]["p95_ms"], f"{key}, {s['meresek_beteg']} mérés"))
    top = max(worst)
    return (
        [
            "### NF4",
            "",
            "A kiértékelés és a fő végpontok ideje minden lépcsőn mérve és itt dokumentálva "
            "(táblázat és ábra). A követelmény számszerű határt nem ad, ezért megfelelőségről "
            f"nem állítunk semmit. A legnagyobb mért 95. percentilis a végpontoknál: "
            f"{_ms(top[0])} ms ({top[1]}).",
            "",
        ]
        + [
            f"A háttérfolyamat zárásos futása (nem végpont) {s['betegek_orvosonkent']} betegnél, "
            f"{s.get('kohorsz', 'egyszeru')} kohorsz: medián "
            f"{_ms(s['hatterfolyamat_zarassal']['ido']['median_ms'])} ms "
            f"({s['hatterfolyamat_zarassal']['lezart_alkalmak']} elmulasztott alkalom, "
            f"{s['hatterfolyamat_zarassal']['uj_riasztasok']} új riasztás egy futásban)."
            for s in data["betegek"][-1:]
            if "hatterfolyamat_zarassal" in s
        ]
        + [""]
    )


def perf_charts() -> None:
    path = PERF_DIR / "meresek.json"
    if not path.exists():
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    steps = _cohort(data, "vegyes") or _cohort(data, "egyszeru")
    xs = [s["betegek_orvosonkent"] for s in steps]
    charts.line_chart(
        FIG_DIR / "valaszido_betegszam.png",
        "Válaszidő a betegszám függvényében, vegyes kohorsz (medián)",
        "betegek száma orvosonként",
        "ms (logaritmikus)",
        xs,
        [
            ("beteglista", [s["beteglista"]["ido"]["median_ms"] for s in steps]),
            ("riasztáslista", [s["riasztaslista"]["ido"]["median_ms"] for s in steps]),
        ],
        log_y=True,
    )
    # A háttérfolyamat az adatbázis összes betegét vizsgálja: a nyugalmi futás az összes
    # betegszám, a zárásos futás a lezárt alkalmak (az orvos betegei) szerint.
    all_steps = sorted(data["betegek"], key=lambda s: s["betegek_osszesen"])
    charts.line_chart(
        FIG_DIR / "hatterfolyamat_nyugalmi.png",
        "Háttérfolyamat, nyugalmi futás (medián)",
        "betegek száma az adatbázisban",
        "ms",
        [s["betegek_osszesen"] for s in all_steps],
        [("nyugalmi futás", [s["hatterfolyamat"]["ido"]["median_ms"] for s in all_steps])],
        log_x=False,
    )
    charts.line_chart(
        FIG_DIR / "hatterfolyamat_zarassal.png",
        "Háttérfolyamat, zárásos futás (medián)",
        "elmulasztottra zárt alkalmak egy futásban",
        "ms (logaritmikus)",
        [s["hatterfolyamat_zarassal"]["lezart_alkalmak"] for s in _cohort(data, "egyszeru")],
        [
            (
                name,
                [s["hatterfolyamat_zarassal"]["ido"]["median_ms"] for s in _cohort(data, key)],
            )
            for key, name in (("egyszeru", "egyszerű kohorsz"), ("vegyes", "vegyes kohorsz"))
        ],
        log_y=True,
    )
    before = PERF_DIR / "lista_elotte.json"
    after = PERF_DIR / "lista_utana.json"
    if before.exists() and after.exists():
        b = json.loads(before.read_text(encoding="utf-8"))["lista"]
        a = json.loads(after.read_text(encoding="utf-8"))["lista"]
        charts.line_chart(
            FIG_DIR / "utasitasszam_beteglista.png",
            "A beteglista SQL-utasításainak száma (2. hívás)",
            "betegek száma orvosonként",
            "utasítás (logaritmikus)",
            PATIENT_XS,
            [
                ("előtte, vegyes", [b[f"v{x}"]["utasitas_masodik_hivas"] for x in PATIENT_XS]),
                ("előtte, egyszerű", [b[f"p{x}"]["utasitas_masodik_hivas"] for x in PATIENT_XS]),
                ("utána, vegyes", [a[f"v{x}"]["utasitas_masodik_hivas"] for x in PATIENT_XS]),
                ("utána, egyszerű", [a[f"p{x}"]["utasitas_masodik_hivas"] for x in PATIENT_XS]),
            ],
            log_y=True,
        )
    msteps = data["meresek"]
    if not msteps:
        return
    mx = [s["meresek_beteg"] for s in msteps]
    charts.line_chart(
        FIG_DIR / "valaszido_meresszam.png",
        "Végpontok válaszideje a mérésszám függvényében (medián)",
        "mérések száma a betegnél",
        "ms",
        mx,
        [
            ("adatlap fejléce", [s["adatlap_fejlec"]["ido"]["median_ms"] for s in msteps]),
            ("mérési előzmény", [s["meresi_elozmeny_500"]["ido"]["median_ms"] for s in msteps]),
            ("riasztások", [s["riasztasok_lezartakkal"]["ido"]["median_ms"] for s in msteps]),
            (
                "rögzítés, új riasztás",
                [s["rogzites_uj_riasztas"]["ido"]["median_ms"] for s in msteps],
            ),
        ],
    )
    charts.line_chart(
        FIG_DIR / "kiertekeles_meresszam.png",
        "Egy új mérés kiértékelése (medián)",
        "mérések száma a betegnél",
        "ms",
        mx,
        [
            ("rendben lévő érték", [s["kiertekeles_rendben"]["ido"]["median_ms"] for s in msteps]),
            ("határsértő érték", [s["kiertekeles_hatarserto"]["ido"]["median_ms"] for s in msteps]),
        ],
    )


PATIENT_XS = [10, 100, 1000]


def _measured_states() -> str:
    """Az eredményfájlok kodallapot/kornyezet mezőiből: melyik commit, módosított-e."""
    sources = [
        ("forgatókönyvek", SCEN_DIR / "kodallapot.json", None),
        ("teljesítmény", PERF_DIR / "meresek.json", "kornyezet"),
        ("beteglista utána", PERF_DIR / "lista_utana.json", "kornyezet"),
        ("beteglista előtte", PERF_DIR / "lista_elotte.json", "kornyezet"),
        ("riasztáslista utána", PERF_DIR / "riasztas_utana.json", "kornyezet"),
        ("riasztáslista előtte", PERF_DIR / "riasztas_elotte.json", "kornyezet"),
    ]
    parts = []
    for name, path, key in sources:
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        state = data.get(key, {}) if key else data
        code = f", mért kód: {data['kod']}" if "kod" in data else ""
        dirty = " + módosítások" if state.get("munkapeldany_modositott") else ""
        parts.append(f"{name}: {state.get('commit', 'ismeretlen')}{dirty}{code}")
    return "; ".join(parts) or "nincs adat"


def write_report() -> None:
    results = load_scenarios()
    if results:
        charts.scenario_charts(results, FIG_DIR)
    perf_charts()
    commit = _git("rev-parse", "--short", "HEAD")
    dirty = bool(_git("status", "--porcelain"))
    lines = [
        "# Kiértékelés: eredmények",
        "",
        DISCLAIMER,
        "",
        f"Generálva: {date.today().isoformat()}; commit: {commit}"
        + (" (a munkapéldány nem commitolt módosításaival)" if dirty else "")
        + ". A fájlt a `backend/evaluation` eszközei írják; kézzel ne szerkeszd.",
        "",
        "A mért kódállapot (az eredményfájlokban rögzítve): " + _measured_states() + ".",
        "",
        "Újra előállítás (a backend mappából; az adatbázisok a pulse-e2e konténerben):",
        "",
        "```",
        "# egyszer: a két adatbázis (a mérésé mindig üresen indul)",
        'docker exec pulse-e2e-db-1 psql -U pulse -d postgres -c "CREATE DATABASE pulse_eval"',
        'docker exec pulse-e2e-db-1 psql -U pulse -d postgres -c "DROP DATABASE IF EXISTS '
        'pulse_eval_perf" -c "CREATE DATABASE pulse_eval_perf"',
        "",
        "uv run python -m evaluation.run_scenarios   # forgatókönyvek (kb. 30 mp)",
        "uv run python -m evaluation.perf            # teljesítmény (kb. 10 perc)",
        "uv run python -m evaluation.report          # csak ez a fájl és az ábrák",
        "",
        "# előtte-utána mérések (a perf után, ugyanazon az adatbázison)",
        "git archive --format=zip -o regi.zip c234004 backend/app backend/seed",
        "#   kicsomagolva egy külön mappába, pl. C:/temp/regi",
        "git archive --format=zip -o regi_riasztas.zip e375f00 backend/app backend/seed",
        "#   kicsomagolva egy külön mappába, pl. C:/temp/regi_riasztas",
        "uv run python -m evaluation.perf --csak lista --cimke utana --kod munkapéldány",
        "uv run python -m evaluation.perf --csak lista --app-root C:/temp/regi/backend "
        "--cimke elotte --kod c234004",
        "uv run python -m evaluation.perf --csak riasztas --cimke utana --kod munkapéldány",
        "uv run python -m evaluation.perf --csak riasztas --app-root "
        "C:/temp/regi_riasztas/backend --cimke elotte --kod e375f00",
        "uv run python -m evaluation.report",
        "```",
        "",
        "Az adatbázis címe felülírható: EVAL_DATABASE_URL (forgatókönyvek), PERF_DATABASE_URL "
        "(mérés).",
        "",
    ]
    if results:
        lines += scenario_report(results)
    lines += perf_report()
    text = "\n".join(lines).rstrip() + "\n"
    (OUT_DIR / "EREDMENYEK.md").write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    write_report()
