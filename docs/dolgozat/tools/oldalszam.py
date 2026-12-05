"""Oldalszámlálás a generált PDF-ből: az 1. szintű címsorok oldalszáma, a fejezetek
hossza és az intézeti szabály szerint SZÁMÍTOTT oldalak száma.

Használat (a repo gyökeréből, a build_dolgozat.py és a docx2pdf.ps1 -Pdf után):
    uv run --no-project --with pypdf python docs/dolgozat/tools/oldalszam.py [pdf] [--md build.md]

Alapértelmezés: docs/dolgozat/PULSE_szakdolgozat.pdf és a hozzá generált
docs/dolgozat/build/PULSE_szakdolgozat.md (ebből vesszük az 1. szintű címeket,
ezért a PDF-nek és a markdownnak ugyanabból a generálásból kell származnia).
A pypdf nem projektfüggőség, a uv a futtatáshoz ideiglenesen telepíti.

Számított oldalak (Informatikai Intézet, 2. számú melléklet): tartalmi összefoglaló,
tartalomjegyzék, érdemi rész, irodalomjegyzék. A szkript ezt tartományként kezeli:
a „Tartalmi összefoglaló” első oldalától az „Irodalomjegyzék” utáni első
1. szintű cím előtti oldalig. Nem számít: a címlapok, a feladatkiírás, a
nyilatkozat, a köszönetnyilvánítás, a mellékletek és az elektronikus melléklet.

Az 1. szintű cím mindig új oldalon kezdődik (sablon.ps1), ezért egy cím oldala az,
amelynek első szövegsora (az oldalszám után) pontosan a cím.

Ezen felül két tördelési figyelmeztetést ad:
- ábra és felirata külön oldalon: az oldal első sora ábrafelirat, de az oldalon
  nincs kép;
- majdnem üres oldal: kevés szövegsor, kép nélkül (a fejezet utolsó oldalán ez
  természetes, ezért külön jelöljük).
"""
import re
import sys
from pathlib import Path

from pypdf import PdfReader

D = Path(__file__).resolve().parents[1]
ELSO = "Tartalmi összefoglaló"
UTOLSO = "Irodalomjegyzék"
KEVES_SOR = 12          # ennél kevesebb szövegsor kép nélkül: majdnem üres oldal
# ábrafelirat: „1.2. ábra”, „A.1. ábra”, vagy fejezetszám nélkül „3. ábra”
FELIRAT = re.compile(r"^(?:(?:\d+|[A-Z])\.)?\d+\. ábra")


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def cimek(md):
    """Az 1. szintű címek a generált markdownból (a számozással együtt)."""
    out, kodban = [], False
    for s in md.read_text(encoding="utf-8").splitlines():
        if s.startswith("```"):
            kodban = not kodban
        m = None if kodban else re.match(r"^# (.+?)\s*(\{-\})?\s*$", s)
        if m:
            out.append(norm(m.group(1)))
    return out


def sorok(oldal, szam):
    """Az oldal nem üres sorai az oldalszám sora nélkül, és hogy volt-e oldalszám."""
    ls = [norm(s) for s in (oldal.extract_text() or "").splitlines()]
    ls = [s for s in ls if s]
    if ls and ls[0] == str(szam):
        return ls[1:], True
    if ls and ls[-1] == str(szam):
        return ls[:-1], True
    return ls, False


def kezdodik(ls, cim):
    """Az oldal első sora(i) pontosan a cím (a hosszú cím több sorra is törhet)."""
    eleje = ""
    for s in ls[:4]:
        eleje = norm(eleje + " " + s)
        if eleje == cim:
            return True
        if len(eleje) >= len(cim):
            return False
    return False


def main(args):
    md = D / "build" / "PULSE_szakdolgozat.md"
    if "--md" in args:
        i = args.index("--md"); md = Path(args[i + 1]); del args[i:i + 2]
    pdf = Path(args[0]) if args else D / "PULSE_szakdolgozat.pdf"
    r = PdfReader(str(pdf))
    n = len(r.pages)
    eredm = [sorok(p, i + 1) for i, p in enumerate(r.pages)]
    lapok = [ls for ls, _ in eredm]
    szam_nelkul = [str(i + 1) for i, (_, van) in enumerate(eredm) if not van]
    kepes = [len(p.images) > 0 for p in r.pages]

    # címek oldala, sorrendben keresve (a tartalomjegyzék sorai nem zavarnak,
    # mert ott a cím után pontsor és oldalszám áll)
    hely, kezd, hiany = [], 0, []
    for c in cimek(md):
        for i in range(kezd, n):
            if kezdodik(lapok[i], c):
                hely.append((c, i + 1)); kezd = i + 1; break
        else:
            hiany.append(c)
            print(f"HIBA: a cím nem található a PDF-ben: {c}")
    if not hely:
        sys.exit("Egyetlen 1. szintű cím sem található; egyezik a PDF és a markdown?")

    print(f"{pdf.name}: {n} oldal")
    print("Oldalszám nélküli oldalak:", ", ".join(szam_nelkul) or "nincs", "(elvárt: 1, 2)\n")
    print(f"{'Oldal':>5} {'Db':>4}  Cím")
    vegek = [p - 1 for _, p in hely[1:]] + [n]
    nevek = [c for c, _ in hely]
    for (c, p), v in zip(hely, vegek):
        print(f"{p:>5} {v - p + 1:>4}  {c}")

    # hiányzó cím esetén a fejezethatárok tévesek lehetnek, ezért összeget nem adunk
    for c in (ELSO, UTOLSO):
        if c not in nevek and c not in hiany:
            hiany.append(c)
    if hiany:
        print("\nHIBA: a számított oldalszám nem állapítható meg, mert hiányzik: " + "; ".join(hiany))
    else:
        a = hely[nevek.index(ELSO)][1]
        b = vegek[nevek.index(UTOLSO)]
        print(f"\nSzámított oldalak: {b - a + 1} (a {a}–{b}. oldal); nem számított: {n - (b - a + 1)}")

    fejezetvegek = set(vegek)
    torott, ures = [], []
    for i, ls in enumerate(lapok):
        p = i + 1
        if ls and FELIRAT.match(ls[0]) and not kepes[i]:
            torott.append(f"{p}. oldal: „{ls[0][:60]}”")
        if len(ls) < KEVES_SOR and not kepes[i] and p > hely[0][1]:
            ures.append(f"{p}. oldal: {len(ls)} sor" + (" (fejezet vége)" if p in fejezetvegek else ""))
    print("\nÁbra és felirata külön oldalon:", "nincs" if not torott else "")
    for s in torott:
        print("  " + s)
    print(f"Majdnem üres oldal (< {KEVES_SOR} sor, kép nélkül):", "nincs" if not ures else "")
    for s in ures:
        print("  " + s)
    if hiany:
        sys.exit(1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")   # a magyar ékezetek Windows-konzolon is
    main(sys.argv[1:])
