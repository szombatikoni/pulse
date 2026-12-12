::: {custom-style="Cimlap"}
Szegedi Tudományegyetem

Informatikai Intézet
:::

::: {custom-style="Cimlap cim"}
SZAKDOLGOZAT
:::

::: {custom-style="Cimlap lab"}
Szombati Konrád
:::

::: {custom-style="Cimlap kozep"}
2026
:::

{{oldaltores}}

::: {custom-style="Cimlap"}
Szegedi Tudományegyetem

Informatikai Intézet
:::

::: {custom-style="Cimlap cim"}
PULSE – Krónikus betegkövető telemedicina platform
:::

::: {custom-style="Cimlap kozep"}
Szakdolgozat
:::

```{=openxml}
<w:tbl><w:tblPr><w:jc w:val="center"/><w:tblW w:w="9000" w:type="dxa"/><w:tblLayout w:type="fixed"/><w:tblBorders><w:top w:val="nil"/><w:left w:val="nil"/><w:bottom w:val="nil"/><w:right w:val="nil"/><w:insideH w:val="nil"/><w:insideV w:val="nil"/></w:tblBorders></w:tblPr><w:tblGrid><w:gridCol w:w="4500"/><w:gridCol w:w="4500"/></w:tblGrid><w:tr><w:tc><w:tcPr><w:tcW w:w="4500" w:type="dxa"/></w:tcPr><w:p><w:pPr><w:jc w:val="center"/><w:spacing w:before="60" w:after="60"/></w:pPr><w:r><w:t xml:space="preserve">Készítette:</w:t></w:r></w:p></w:tc><w:tc><w:tcPr><w:tcW w:w="4500" w:type="dxa"/></w:tcPr><w:p><w:pPr><w:jc w:val="center"/><w:spacing w:before="60" w:after="60"/></w:pPr><w:r><w:t xml:space="preserve">Témavezető:</w:t></w:r></w:p></w:tc></w:tr><w:tr><w:tc><w:tcPr><w:tcW w:w="4500" w:type="dxa"/></w:tcPr><w:p><w:pPr><w:jc w:val="center"/><w:spacing w:before="60" w:after="60"/></w:pPr><w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">Szombati Konrád</w:t></w:r></w:p></w:tc><w:tc><w:tcPr><w:tcW w:w="4500" w:type="dxa"/></w:tcPr><w:p><w:pPr><w:jc w:val="center"/><w:spacing w:before="60" w:after="60"/></w:pPr><w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">Dr. Bilicki Vilmos</w:t></w:r></w:p></w:tc></w:tr><w:tr><w:tc><w:tcPr><w:tcW w:w="4500" w:type="dxa"/></w:tcPr><w:p><w:pPr><w:jc w:val="center"/><w:spacing w:before="60" w:after="60"/></w:pPr><w:r><w:t xml:space="preserve">üzemmérnök-informatikus BProf szakos hallgató</w:t></w:r></w:p></w:tc><w:tc><w:tcPr><w:tcW w:w="4500" w:type="dxa"/></w:tcPr><w:p><w:pPr><w:jc w:val="center"/><w:spacing w:before="60" w:after="60"/></w:pPr><w:r><w:t xml:space="preserve">egyetemi docens</w:t></w:r></w:p></w:tc></w:tr></w:tbl>
```

::: {custom-style="Cimlap lab"}
Szeged
:::

::: {custom-style="Cimlap kozep"}
2026
:::

# Feladatkiírás {-}

{{include docs/M1/01_feladatkiiras.md}}

# Tartalmi összefoglaló {-}

::: {custom-style="Mezonev"}
A téma megnevezése:
:::

::: {custom-style="Behuzas nelkul"}
Webes telemedicina-platform krónikus betegek otthoni méréseinek és
állapotkérdőíveinek követésére, konfigurálható, magyarázható
szabálykiértékeléssel.
:::

::: {custom-style="Mezonev"}
A megadott feladat megfogalmazása:
:::

::: {custom-style="Behuzas nelkul"}
A rendszer a betegek otthoni méréseit (vérnyomás, vércukor, pulzus, testsúly)
és az orvos által kirendelt kérdőívek kitöltéseit gyűjti, verziózott
szabályokkal kiértékeli, és az orvosnak priorizált beteglistát ad
magyarázható riasztásokkal.
:::

::: {custom-style="Mezonev"}
A megoldási mód:
:::

::: {custom-style="Behuzas nelkul"}
Háromrétegű webalkalmazást készítettem. A felület a böngészőben fut, a
szabálykiértékelést és a jogosultságkezelést a szerver végzi, az adatokat
relációs adatbázis tárolja. A szabályok és a kérdőívek minden módosítása új,
megváltoztathatatlan verziót hoz létre, a riasztás pedig eltárolja, melyik
szabályverzió és mely adatok váltották ki. A beteg státuszát a rendszer a
nyitott riasztásokból és az elmaradt teendőkből számítja. Egy klinikai ajánlás
(NICE NG136) vérnyomásátlagát szabványos CQL-motorral is kiszámítom, és a
saját számításommal vetem össze.
:::

::: {custom-style="Mezonev"}
Alkalmazott eszközök, módszerek:
:::

::: {custom-style="Behuzas nelkul"}
React, TypeScript és Mantine a felületen, Python, FastAPI és SQLAlchemy a
szerveren, PostgreSQL adatbázis, Docker. Az automatikus tesztek (pytest,
Playwright) és a telepítés GitHub Actions folyamatban futnak. A szabványos
adatcserét a HL7 FHIR R4, a klinikai szabály leírását a CQL adja. A
fejlesztéshez AI-asszisztenst használtam, a használatot naplóztam.
:::

::: {custom-style="Mezonev"}
Elért eredmények:
:::

::: {custom-style="Behuzas nelkul"}
A rendszer nyilvános demókörnyezetben fut, mesterséges adatokkal. Hat
mesterséges forgatókönyvön vetettem össze a rendszert az egyszerű küszöbfigyeléssel. A
tartós eltérést egyetlen, magyarázattal ellátott riasztásban jelzi, felismeri
az adathiányt és a határ alatt romló kérdőívet, cserébe a lassú romlásnál két
nappal később jelez. A beteglista 1000 betegnél egy másodperc körül válaszol.
Öt résztvevő kipróbálta a felületet, az észrevételeik alapján javítottam
rajta.
:::

::: {custom-style="Mezonev"}
Kulcsszavak:
:::

::: {custom-style="Behuzas nelkul"}
telemedicina, betegkövetés, szabálykiértékelés, verziózás, FastAPI, React
:::

# Tartalomjegyzék {-}

{{tartalomjegyzek}}
