# A pandoc által előállított docx utófeldolgozása a telepített Word-del (COM):
# tartalomjegyzék, táblázatkeretek, oldalszám, majd mentés DOCX formában.
# PDF csak a -Pdf kapcsolóval készül (a leadott, kész változathoz).
# Futtatás a repo gyökeréből a build_dolgozat.py után:
#   powershell -ExecutionPolicy Bypass -File docs/dolgozat/tools/docx2pdf.ps1 [-Pdf] [-PdfNev nev.pdf]
# (az M2 kezdeti dolgozata: -Pdf -PdfNev PULSE_kezdeti_dolgozat.pdf)
param([switch]$Pdf, [string]$PdfNev = "PULSE_szakdolgozat.pdf")
$d = Resolve-Path (Join-Path $PSScriptRoot "..")
$src = Join-Path $d "build\PULSE_szakdolgozat.docx"
$docx = Join-Path $d "PULSE_szakdolgozat.docx"
$pdfFajl = Join-Path $d $PdfNev
$jel = "PULSE_TARTALOMJEGYZEK_HELYE"
$ujj = Join-Path $d "build\docx.sha256"   # a legutóbb generált docx ujjlenyomata

# Ha a docx-et a legutóbbi generálás óta kézzel módosították (változáskövetés,
# megjegyzések), nem írjuk felül: előbb a markdownba kell átvezetni.
if ((Test-Path $docx) -and (Test-Path $ujj)) {
    if ((Get-FileHash $docx -Algorithm SHA256).Hash -ne (Get-Content $ujj -Raw).Trim()) {
        Write-Output "MEGALLT: a $docx a legutóbbi generálás óta módosult. Előbb vezesd át a javításokat a markdownba, vagy töröld a docx-et."
        exit 2
    }
}

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
$doc = $null
$tmp = $null
$hiba = $false
try {
    # egyedi nevű másolat: egy megszakított futás után a Word ugyanazt az
    # útvonalat rejtett figyelmeztetéssel nyitná meg
    $tmp = Join-Path $env:TEMP ("pulse_dolgozat_" + [guid]::NewGuid().ToString("N") + ".docx")
    Copy-Item $src $tmp
    $doc = $word.Documents.Open([string]$tmp, $false, $false, $false)

    # Táblázatok: vékony keret, a fejléc ismétlődik és nem szakad el; a címlap
    # kéthasábos (Készítette / Témavezető) táblázata keret nélkül marad
    $kepfelirat = 0   # táblázat előtti képfeliratok (nem kapnak KeepWithNext-et)
    foreach ($t in @($doc.Tables)) {
        if ($t.Range.Text -like "*Készítette*") {
            $t.Borders.Enable = 0
            $t.PreferredWidthType = 2; $t.PreferredWidth = 100   # teljes szélesség
            $t.Range.ParagraphFormat.SpaceAfter = 2
            continue
        }
        # a keretezést a sablon Table-stílusa adja (reference.docx)
        $t.Rows.Item(1).HeadingFormat = -1
        $t.Rows.Item(1).Range.Font.Bold = -1
        $t.Rows.AllowBreakAcrossPages = 0
        $t.Rows.Item(1).Range.ParagraphFormat.KeepWithNext = -1
        # Rövid táblázat (legfeljebb 8 sor) ne törjön két oldalra: az utolsó sor
        # kivételével minden sor együtt marad a következővel. A hosszabb táblázat
        # törhet, ott a fejléc ismétlődik.
        $n = $t.Rows.Count
        if ($n -le 8) {
            for ($i = 2; $i -lt $n; $i++) {
                $t.Rows.Item($i).Range.ParagraphFormat.KeepWithNext = -1
            }
        }
        # A táblázatot bevezető rövid bekezdés (pl. „Példa: …”) maradjon vele. Kivétel
        # a képfelirat (a pandoc „Image Caption” stílusa, styleId: ImageCaption; egyéni
        # stílus, a NameLocal magyar Wordben is ez): különben a kép, a felirat és a
        # táblázat egy blokként ugorhatna új oldalra
        $elozo = $t.Range.Previous(4, 1)   # 4 = wdParagraph
        if ($elozo -and $elozo.Tables.Count -eq 0 -and $elozo.Text.Trim().Length -gt 0 -and $elozo.Text.Length -le 160) {
            if ([string]$elozo.Paragraphs.Item(1).Style.NameLocal -eq "Image Caption") {
                $kepfelirat++
            } else {
                $elozo.ParagraphFormat.KeepWithNext = -1
            }
        }
    }
    Write-Output "Táblázat előtti képfelirat (KeepWithNext nélkül): $kepfelirat"

    # Tartalomjegyzék a jelölő bekezdés helyére (1–2. szint; a 3. szintű címek
    # számozottak maradnak, de a tartalomjegyzékben nem szerepelnek)
    $r = $doc.Content
    if ($r.Find.Execute($jel)) {
        $p = $r.Paragraphs.Item(1).Range
        $p.Text = ""
        $doc.TablesOfContents.Add($p, $true, 1, 2) | Out-Null
    }

    # Oldalszám jobbra lent. A két címlap (1. és 2. oldal) külön szakasz, oldalszám
    # nélkül; a szakasztörés az első 1. szintű cím (Feladatkiírás) elé kerül, a
    # számozás folytatódik, így a 3. oldalon „3” áll.
    $elsoCim = $null
    foreach ($par in $doc.Paragraphs) {
        if ($par.OutlineLevel -eq 1) { $elsoCim = $par; break }   # wdOutlineLevel1
    }
    if ($elsoCim -eq $null) { throw "Nincs 1. szintű cím a dokumentumban" }
    $oldalElotte = $doc.ComputeStatistics(2)   # wdStatisticPages
    $br = $elsoCim.Range
    $br.Collapse(1)                             # wdCollapseStart
    $br.InsertBreak(2)                          # wdSectionBreakNextPage
    if ($doc.Sections.Count -lt 2) { throw "A szakasztörés nem jött létre" }
    # A törés egy üres, címsorstílusú bekezdésben maradhat: alapszöveg legyen,
    # különben üres sorként a tartalomjegyzékbe kerülne és új oldalt kezdene
    $torBek = $doc.Sections.Item(1).Range.Paragraphs.Last
    if ($torBek.Range.Text.Trim([char]12, [char]13, ' ') -eq "") {
        $torBek.Style = $doc.Styles.Item(-1)   # wdStyleNormal
        $torBek.Range.ParagraphFormat.PageBreakBefore = 0
        $torBek.Range.Font.Size = 1
    }
    $sec1 = $doc.Sections.Item(1)
    $sec2 = $doc.Sections.Item(2)
    $sec1.PageSetup.DifferentFirstPageHeaderFooter = 0
    $sec2.PageSetup.DifferentFirstPageHeaderFooter = 0
    $sec2.Footers.Item(1).LinkToPrevious = $false
    $sec2.Footers.Item(1).PageNumbers.RestartNumberingAtSection = $false
    $sec2.Footers.Item(1).PageNumbers.Add(2, $true) | Out-Null   # wdAlignPageNumberRight
    $sec1.Footers.Item(1).Range.Text = ""
    $oldalUtana = $doc.ComputeStatistics(2)
    # Rossz helyre került törés ne mehessen át csendben: az oldalszám nem változhat,
    # és az első 1. szintű cím a 3. oldalon kell kezdődjön
    $cimOldal = $null
    foreach ($par in $doc.Sections.Item(2).Range.Paragraphs) {
        if ($par.OutlineLevel -eq 1) { $cimOldal = $par.Range.Information(3); break }   # wdActiveEndPageNumber
    }
    if ($oldalUtana -ne $oldalElotte) { throw "A szakasztörés megváltoztatta az oldalszámot: $oldalElotte -> $oldalUtana" }
    if ($cimOldal -ne 3) { throw "Az első 1. szintű cím nem a 3. oldalon kezdődik, hanem itt: $cimOldal" }
    Write-Output "Szakasztörés a belső címlap után; oldalszám: $oldalUtana, az első cím a $cimOldal. oldalon"

    $doc.Fields.Update() | Out-Null
    foreach ($toc in @($doc.TablesOfContents)) { $toc.Update() }

    $doc.SaveAs2([string]$docx, 16)
    if ($Pdf) { $doc.SaveAs2([string]$pdfFajl, 17) }
    $doc.Close([ref]0); $doc = $null
    (Get-FileHash $docx -Algorithm SHA256).Hash | Set-Content $ujj
    if ($Pdf) { Write-Output "OK: $docx ; $pdfFajl" } else { Write-Output "OK: $docx" }
} catch {
    Write-Output "HIBA: $($_.Exception.Message)"
    $hiba = $true
} finally {
    if ($doc -ne $null) { try { $doc.Close([ref]0) } catch {} }   # mentés nélkül
    try { $word.Quit([ref]0) } catch {}                           # wdDoNotSaveChanges
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($word)
    if ($tmp -and (Test-Path $tmp)) { Remove-Item $tmp -Force -ErrorAction SilentlyContinue }
}
if ($hiba) { exit 1 }
