"""A szakdolgozat Word- és PDF-változatának előállítása a docs/dolgozat
markdown-fejezeteiből.

Használat (a repo gyökeréből):
    python docs/dolgozat/tools/build_dolgozat.py --vazlat   # átnézésre: minden fejezet
    powershell -ExecutionPolicy Bypass -File docs/dolgozat/tools/docx2pdf.ps1

    python docs/dolgozat/tools/build_dolgozat.py            # leadásra: csak a kész fejezetek
    powershell -ExecutionPolicy Bypass -File docs/dolgozat/tools/docx2pdf.ps1 -Pdf

    python docs/dolgozat/tools/build_dolgozat.py --selftest # a számozás önellenőrzése
    uv run --no-project --with pypdf python docs/dolgozat/tools/oldalszam.py   # oldalszámlálás

A forrás a markdown; a docx-ben tett javítások (változáskövetés, megjegyzések)
a markdownba átvezetve maradnak meg, a következő generálás a docx-et felülírja.

Jelölések a fejezetekben:
    # Cím {-}                     számozatlan fejezet (előlapok, Motiváció stb.)
    # A. melléklet: Cím {-}       melléklet: számozatlan 1. szintű cím, amely
                                  nagybetűvel, ponttal és a „melléklet” szóval
                                  kezdődik; az ábraszámozás itt újraindul a
                                  melléklet betűjével (A.1., A.2. ...), az alatta
                                  lévő ## és ### címek A.1., A.1.1. számot kapnak
    ![Aláírás](kep.png){#abra:kulcs}  ábra; hivatkozás rá a szövegben: @abra:kulcs
    [@kulcs]                      forráshivatkozás (forrasok.md); sorszáma az
                                  első előfordulás sorrendjében alakul (a
                                  csak mellékletben hivatkozott forrás is
                                  bekerül az irodalomjegyzékbe)
    {{include utvonal}}           másik markdown-fájl törzse (pl. a feladatkiírás);
                                  fejezetek összefésülésére nem való, lásd include()
    {{oldaltores}}  {{tartalomjegyzek}}  {{irodalomjegyzek}}

A táblázatokat a szkript nem számozza, ezért a mellékletek ezt nem érintik.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
D = ROOT / "docs" / "dolgozat"
BUILD = D / "build"

# (fájl, kész-e) — a kész fejezetek kerülnek a leadott változatba.
# Az átszerkesztés utáni lista (a 2026-11-27-i terv szerint). A sorrend kötött:
# érdemi rész, irodalomjegyzék, nyilatkozat(ok), köszönetnyilvánítás, mellékletek,
# elektronikus melléklet. A 97-es fájl a „# Irodalomjegyzék {-}” címmel kezdődjön
# (az oldalszam.py e cím végéig számol), a 98-as fájlban minden melléklet
# „# A. melléklet: Cím {-}” alakú címmel indul.
FEJEZETEK = [
    ("00_elolapok.md", True),
    ("01_bevezetes.md", True),
    ("02_rendszerterv.md", True),
    ("03_mukodes.md", True),
    ("04_megvalositas.md", True),
    ("05_kiertekeles.md", True),
    ("06_ai_hasznalat.md", True),
    ("07_osszegzes.md", True),
    ("97_zarolapok.md", True),
    ("98_mellekletek.md", True),
    ("99_elektronikus_melleklet.md", True),
]

OLDALTORES = '```{=openxml}\n<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n```'
TOC_JEL = "PULSE_TARTALOMJEGYZEK_HELYE"
# melléklet: számozatlan 1. szintű cím, pontosan „A. melléklet: Cím {-}” alakban
MELLEKLET = re.compile(r"^([A-Z])\. melléklet: \S")
# ami mellékletnek látszik (pl. „Melléklet”, „A melléklet”, „A. mellékletek”); ha nem
# pontosan a fenti alak, a generálás megáll, hogy ne számozzon csendben rosszul
MELLEKLET_GYANUS = re.compile(r"(?i)^[A-Z]\.? ?melléklet")
# a forrásfájl fejlécének kulcssora, pl. „**Cím:** …”
KULCSSOR = re.compile(r"^\*\*[^*]+:\*\*")
# ábrasor: ![Aláírás](kep.png), azonosítóval ![Aláírás](kep.png){#abra:kulcs}, az
# azonosító után szélességgel ![Aláírás](kep.png){#abra:kulcs width=60%}; a kódblokkon
# kívüli, „![”-vel kezdődő, de ennek nem megfelelő sor miatt a generálás megáll
ABRA = re.compile(r"^!\[(.*)\]\((.+?)\)(\{#(abra:[\w-]+)(?: width=(\d+%))?\})?\s*$")
# a feloldatlan ábrahivatkozás jele a kimenetben (lásd szamoz, abra_hiv)
FELOLDATLAN = re.compile(r"\[\?\?(abra:[^\]]*)\]")


def include(m):
    """Másik markdown-fájl törzse. Csak a forrásfájl fejléce marad ki: a „# ” főcím
    és közvetlenül utána a **Kulcs:** sorok (a feladatkiírás Cím/Hallgató/Témavezető
    sorai), egy kulcssor üres sor nélküli folytatásával együtt. Az első más jellegű
    sortól minden megmarad; korábban minden „**”-gal kezdődő sor kiesett, így pl. egy
    „**Példa: …**” bekezdés szó nélkül eltűnt volna. A fájl közepén (kódblokkon kívül)
    álló „# ” cím miatt a generálás megáll. Az eldobott sorokat a szkript kiírja."""
    utvonal = m.group(1).strip()
    t = (ROOT / utvonal).read_text(encoding="utf-8-sig")
    sorok, eldobott, fejlec, kulcs_utan, kodban = [], [], True, False, False
    for s in t.splitlines():
        if fejlec:
            if not s.strip():
                kulcs_utan = False; continue
            if s.startswith("# ") and not eldobott:
                eldobott.append(s); continue
            if KULCSSOR.match(s) or kulcs_utan:
                # a kulcssor folytatása (üres sor nélkül) ugyanannak a bekezdésnek része
                eldobott.append(s); kulcs_utan = True; continue
            fejlec = False
        if s.startswith("```"):
            kodban = not kodban
        if not kodban and s.startswith("# "):
            sys.exit(f"include ({utvonal}): a fájl közepén 1. szintű cím áll, ez elveszne: {s}\n"
                     "Fejezetek összefésülésére az include nem való.")
        sorok.append(s)
    for s in eldobott:
        print(f"include ({utvonal}): eldobott sor: {s}", file=sys.stderr)
    return "\n".join(sorok).strip()


def forrasok():
    """forrasok.md: '- kulcs: hivatkozás szövege' sorok."""
    f = {}
    for s in (D / "forrasok.md").read_text(encoding="utf-8-sig").splitlines():
        m = re.match(r"^- ([\w:-]+): (.+)$", s)
        if m:
            f[m.group(1)] = m.group(2).strip()
    return f


def szamoz(t, hol=None):
    """Fejezet- és ábraszámozás, ábrahivatkozások; a kódblokkok érintetlenek.
    Számozott 1. szintű cím: 1., 2. ...; az ábrák fejezetszám.sorszám alakúak.
    Melléklet (MELLEKLET minta): a fejezetszám helyén a melléklet betűje áll.
    Más számozatlan 1. szintű cím (Motiváció, Irodalomjegyzék stb.) nem nullázza
    a számlálókat. A hibás ábrasor (ABRA minta) miatt megáll; a hol(sor) függvény,
    ha megadták, a sort tartalmazó fájl nevét adja a hibaüzenethez.
    Visszaadja a szöveget és az ábrakulcs -> szám szótárat."""
    out, h1, h2, h3, abra = [], 0, 0, 0, 0
    betu = None   # a melléklet betűje, ha éppen mellékletben vagyunk
    betuk = []    # az eddigi mellékletek betűi (A, B, C sorrend ellenőrzéséhez)
    abrak = {}
    kodban = False
    for s in t.splitlines():
        if s.startswith("```"):
            kodban = not kodban
        if kodban:
            out.append(s); continue
        m = re.match(r"^(#{1,3}) (.+?)\s*(\{-\})?\s*$", s)
        if m:
            szint, cim, szamozatlan = len(m.group(1)), m.group(2), m.group(3)
            if szint == 1 and MELLEKLET_GYANUS.match(cim):
                mm = MELLEKLET.match(cim)
                if not (mm and szamozatlan):
                    sys.exit(f"Hibás melléklet-cím: „{s}”. Az elvárt alak: "
                             "„# A. melléklet: Cím {-}” (nagybetű, pont, kisbetűs „melléklet”, "
                             "kettőspont, a végén {-}).")
                varhato = chr(ord("A") + len(betuk))
                if mm.group(1) != varhato:
                    sys.exit(f"Hibás melléklet-betű: „{s}”. A mellékletek betűi A-tól "
                             f"sorban, kihagyás és ismétlés nélkül követik egymást; itt "
                             f"„{varhato}.” következne.")
                betuk.append(mm.group(1))
            if szint == 1 and szamozatlan:
                mm = MELLEKLET.match(cim)
                if mm:
                    betu = mm.group(1); h2 = h3 = abra = 0
                elif betu:
                    # melléklet utáni más számozatlan cím (pl. Elektronikus melléklet):
                    # a melléklet betűje itt már nem érvényes
                    betu = None; h2 = h3 = abra = 0
                out.append(f"# {cim} {{-}}"); continue
            if szamozatlan:
                out.append(f"{m.group(1)} {cim} {{-}}"); continue
            if szint == 1:
                h1 += 1; h2 = h3 = abra = 0; betu = None; szam = f"{h1}."
            else:
                fej = betu or h1
                if szint == 2:
                    h2 += 1; h3 = 0; szam = f"{fej}.{h2}."
                else:
                    h3 += 1; szam = f"{fej}.{h2}.{h3}."
            out.append(f"{m.group(1)} {szam} {cim} {{-}}"); continue
        # Az azonosító után szélesség is megadható: {#abra:kulcs width=60%}
        m = ABRA.match(s)
        if not m and s.startswith("!["):
            # különben szám nélkül menne át, a rá mutató hivatkozás pedig [??…] lenne
            honnan = hol(s) if hol else None
            sys.exit(f"Hibás ábrasor{f' ({honnan})' if honnan else ''}: „{s}”. Az elvárt alak: "
                     "„![Aláírás](kep.png)”, „![Aláírás](kep.png){#abra:kulcs}” vagy "
                     "„![Aláírás](kep.png){#abra:kulcs width=60%}” (egy szóköz, a szélesség "
                     "százalékban, azonosító nélkül szélesség nem adható meg).")
        if m:
            abra += 1
            if betu:
                szam = f"{betu}.{abra}."
            else:
                szam = f"{h1}.{abra}." if h1 else f"{abra}."
            if m.group(4):
                abrak[m.group(4)] = szam
            meret = f"{{width={m.group(5)}}}" if m.group(5) else ""
            out.append(f"![{szam} ábra – {m.group(1)}]({m.group(2)}){meret}"); continue
        out.append(s)
    t = "\n".join(out)

    # Ábrahivatkozás: „A @abra:x mutatja" -> „Az 1.1. ábra mutatja"; a névelő a
    # számtól függ (az 1., az 5., de a 2., a 10.), mellékletben a betű nevétől
    # (az A., az E., az F., de a B., a C.), ezért a generálás állítja be.
    def abra_hiv(m):
        szam = abrak.get(m.group(2), f"[??{m.group(2)}]")
        nevelo = m.group(1)
        if nevelo:
            if szam[0].isdigit():
                uj = "az" if int(re.match(r"\d+", szam).group()) in (1, 5) else "a"
            else:
                uj = "az" if szam[0] in "AEFILMNORSUXY" else "a"
            nevelo = (uj.capitalize() if nevelo[0].isupper() else uj) + " "
        return f"{nevelo or ''}{szam} ábra"
    t = re.sub(r"(\b[Aa]z? )?@(abra:[\w-]+)", abra_hiv, t)
    return t, abrak


def feloldatlan(t):
    """A kimenő szövegben nem maradhat feloldatlan ábrahivatkozás ([??abra:kulcs]):
    elgépelt vagy hiányzó ábrakulcs esetén a generálás megáll."""
    kulcsok = sorted(set(FELOLDATLAN.findall(t)))
    if kulcsok:
        sys.exit("Feloldatlan ábrahivatkozás: " + ", ".join("@" + k for k in kulcsok)
                 + ". Nincs ilyen azonosítójú ábra ({#abra:kulcs}), vagy az ábrasor hibás.")


def hivatkozas(t, f):
    """Forráshivatkozások: [@a] vagy [@a; @b] -> [1] / [1, 2]. A sorszám a teljes
    szövegbeli első előfordulás szerint alakul, és az irodalomjegyzék csak ezután
    kerül a helyére, így a mellékletben (az irodalomjegyzék után) hivatkozott
    forrás is bekerül. Visszaadja a szöveget és a forráskulcsok sorrendjét."""
    sorrend = []

    def hiv(m):
        szamok = []
        for k in re.findall(r"@([\w:-]+)", m.group(1)):
            if k not in f:
                sys.exit(f"Ismeretlen forrás: {k} (forrasok.md)")
            if k not in sorrend:
                sorrend.append(k)
            szamok.append(str(sorrend.index(k) + 1))
        return "[" + ", ".join(szamok) + "]"
    t = re.sub(r"\[(@[\w:-]+(?:;\s*@[\w:-]+)*)\]", hiv, t)
    irodalom = "\n".join(f"{i}. {f[k]}" for i, k in enumerate(sorrend, 1)) or "*(Még nincs hivatkozott forrás.)*"
    return t.replace("{{irodalomjegyzek}}", irodalom), sorrend


def onellenorzes():
    """Kis beépített próba a számozásra (nem a dolgozat fájljain)."""
    minta = "\n".join([
        "# Motiváció {-}",
        "![Bevezető kép](a.png){#abra:m}",
        "![Széles](a.png){#abra:x width=60%}",
        "# Első",
        "## Alfejezet",
        "![Egy](a.png){#abra:egy}",
        "Lásd [@x]. Az @abra:egy és a @abra:ma.",
        "```",
        "# kódban ez nem cím",
        "![nem ábra](k.png)",
        "```",
        "# Második",
        "![Kettő](a.png){#abra:ketto}",
        "# Irodalomjegyzék {-}",
        "{{irodalomjegyzek}}",
        "# Nyilatkozat {-}",
        "![Aláírás](a.png)",
        "# A. melléklet: Részletek {-}",
        "## Táblák",
        "### Al",
        "![Melléklet A](a.png){#abra:ma}",
        "![Melléklet A2](a.png){#abra:ma2}",
        "Csak itt: [@y; @x]. A @abra:mb és a @abra:ma2.",
        "# B. melléklet: Képek {-}",
        "![Melléklet B](a.png){#abra:mb}",
        "# Elektronikus melléklet {-}",
        "## Tartalom",
        "![Utána](a.png)",
    ])
    t, abrak = szamoz(minta)
    t, sorrend = hivatkozas(t, {"x": "X forrás", "y": "Y forrás"})
    vart_abrak = {"abra:m": "1.", "abra:x": "2.", "abra:egy": "1.1.", "abra:ketto": "2.1.",
                  "abra:ma": "A.1.", "abra:ma2": "A.2.", "abra:mb": "B.1."}
    hibak = []
    if abrak != vart_abrak:
        hibak.append(f"ábraszámok: {abrak}")
    for resz in ["# 1. Első {-}", "## 1.1. Alfejezet {-}", "# 2. Második {-}",
                 "![2. ábra – Széles](a.png){width=60%}",   # a szélesség átmegy
                 "![2.2. ábra – Aláírás](a.png)",   # számozatlan cím nem nulláz
                 "# A. melléklet: Részletek {-}", "## A.1. Táblák {-}", "### A.1.1. Al {-}",
                 "![A.1. ábra – Melléklet A](a.png)", "![B.1. ábra – Melléklet B](a.png)",
                 "Az 1.1. ábra és az A.1. ábra.", "A B.1. ábra és az A.2. ábra.",
                 "# kódban ez nem cím", "![nem ábra](k.png)",
                 "Lásd [1].", "Csak itt: [2, 1].", "1. X forrás\n2. Y forrás"]:
        if resz not in t:
            hibak.append(f"hiányzik: {resz!r}")
    if sorrend != ["x", "y"]:
        hibak.append(f"forrássorrend: {sorrend}")
    # a melléklet betűje nem szivárog át a melléklet utáni számozatlan fejezetbe
    for resz in ["## 2.1. Tartalom {-}", "![2.1. ábra – Utána](a.png)"]:
        if resz not in t:
            hibak.append(f"melléklet után hiányzik: {resz!r}")
    if "B.1. Tartalom" in t or "B.2. ábra" in t:
        hibak.append("a melléklet betűje átszivárgott az Elektronikus mellékletbe")

    def megall(fv, *args):
        """Igaz, ha a hívás a generálást megállítja (sys.exit)."""
        try:
            fv(*args)
        except SystemExit:
            return True
        return False

    # mellékletnek látszó, de hibás címek: a generálás megáll
    for rossz in ["# A. melléklet: Nincs jelölés",            # hiányzik a {-}
                  "# A. Melléklet: Nagybetű {-}",
                  "# A melléklet: Pont nélkül {-}",
                  "# A. mellékletek: Többes szám {-}",
                  "# A. melléklet Kettőspont nélkül {-}",
                  "# A. melléklet: Egy {-}\n# A. melléklet: Ismét A {-}",
                  "# A. melléklet: Egy {-}\n# C. melléklet: Kihagyott B {-}",
                  "# B. melléklet: Nem A-val kezdődik {-}"]:
        if not megall(szamoz, rossz):
            hibak.append(f"nem állt meg: {rossz!r}")
    if megall(szamoz, "# Elektronikus melléklet {-}\n# Mellékletek {-}"):
        hibak.append("hamis riasztás a nem melléklet címekre")

    # hibás ábrasor: a generálás megáll (kódblokkban nem)
    for rossz in ["![Kép](a.png){#abra:k width=10cm}",   # a szélesség nem százalék
                  "![Kép](a.png){width=60%}",            # szélesség azonosító nélkül
                  "![Kép](a.png){#abra:k  width=60%}",   # két szóköz
                  "![Kép](a.png){#kep}",                 # nem abra: azonosító
                  "![Kép](a.png) szöveg"]:
        if not megall(szamoz, rossz):
            hibak.append(f"nem állt meg: {rossz!r}")
    if megall(szamoz, "```\n![Kép](a.png){width=60%}\n```"):
        hibak.append("hamis riasztás a kódblokkban álló ábrasorra")
    # feloldatlan ábrahivatkozás: a generálás megáll
    if not megall(feloldatlan, szamoz("# Egy\nLásd az @abra:nincs.")[0]):
        hibak.append("nem állt meg a feloldatlan ábrahivatkozásnál")
    if megall(feloldatlan, t):
        hibak.append("hamis riasztás feloldatlan ábrahivatkozásra")

    # include: csak a fejléc esik ki, a „**Példa: …**” bekezdés megmarad
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        def inc(szoveg):
            p = Path(tmp) / "inc.md"
            p.write_text(szoveg, encoding="utf-8")
            return include(re.match(r"\{\{include ([^}]+)\}\}", "{{include " + str(p) + "}}"))
        esetek = [
            ("# Cím\n\n**Kulcs:** érték\n**Másik:** érték\n\nSzöveg.\n\n**Példa: ez marad**\n",
             "Szöveg.\n\n**Példa: ez marad**"),
            # félkövérrel kezdődő első bekezdés nem fejléc
            ("# Cím\n\n**Fontos** első bekezdés.\n\nSzöveg.\n", "**Fontos** első bekezdés.\n\nSzöveg."),
            # tördelt kulcssor folytatása a fejléccel együtt marad ki
            ("# Cím\n\n**Kulcs:** hosszú\nfolytatás\n\nSzöveg.\n", "Szöveg."),
            # kódblokkban álló „# ” sor megmarad
            ("# Cím\n\nSzöveg.\n\n```\n# megjegyzés\n```\n", "Szöveg.\n\n```\n# megjegyzés\n```"),
        ]
        for be, vart in esetek:
            kimenet = inc(be)
            if kimenet != vart:
                hibak.append(f"include: {kimenet!r} (várt: {vart!r})")
        # a fájl közepén álló főcím miatt megáll
        if not megall(inc, "# Cím\n\nSzöveg.\n\n# Másik fejezet\n\nTovábbi.\n"):
            hibak.append("include: nem állt meg a fájl közepén álló főcímnél")
    if hibak:
        print("ONELLENORZES HIBA:\n  " + "\n  ".join(hibak))
        sys.exit(1)
    print("ONELLENORZES OK")


def main(vazlat):
    fajlok = []   # (fájlnév, szöveg az include-okkal), a hibaüzenetek helymegadásához
    for nev, kesz in FEJEZETEK:
        if kesz or vazlat:
            szoveg = (D / nev).read_text(encoding="utf-8-sig")
            fajlok.append((nev, re.sub(r"\{\{include ([^}]+)\}\}", include, szoveg)))
    t = "\n\n".join(szoveg for _, szoveg in fajlok)
    if not vazlat:
        # A „> **Jóváhagyandó…**" blokkok belső jegyzetek, a leadott változatba nem kellenek.
        t = re.sub(r"(?m)^> \*\*Jóváhagyandó.*\n(?:>.*\n)*\n?", "", t)

    def hol(sor):
        """Az első fájl neve, amelyben a sor előfordul (include-dal behúzott sornál
        az include-ot tartalmazó fejezeté)."""
        return next((nev for nev, szoveg in fajlok if sor in szoveg.splitlines()), None)

    t, abrak = szamoz(t, hol)
    t, sorrend = hivatkozas(t, forrasok())
    t = t.replace("{{oldaltores}}", OLDALTORES)
    t = t.replace("{{tartalomjegyzek}}", TOC_JEL)
    feloldatlan(t)

    BUILD.mkdir(exist_ok=True)
    md = BUILD / "PULSE_szakdolgozat.md"
    md.write_text(t, encoding="utf-8")
    docx = BUILD / "PULSE_szakdolgozat.docx"
    subprocess.run(["pandoc", str(md), "-f", "markdown-auto_identifiers", "-o", str(docx),
                    "--reference-doc", str(D / "sablon" / "reference.docx"),
                    "--resource-path", str(ROOT)], check=True)
    print("written", docx, f"({len(sorrend)} forrás, {sum(1 for _ in abrak)} hivatkozott ábra)")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        onellenorzes()
    else:
        main("--vazlat" in sys.argv)
