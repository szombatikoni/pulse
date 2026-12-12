# Bevezetés: a probléma és a meglévő megoldások

## Motiváció

Szinte mindenki ismer olyan embert a környezetében, aki magas vérnyomással vagy cukorbetegséggel él. A kezelőorvos ilyenkor jellemzően rendszeres otthoni mérést kér, reggel-este vérnyomást, étkezések előtt vércukrot. A valóságban az értékek legtöbbször egy kockás füzetbe, egy fiókban lapuló papírra vagy sehova sem kerülnek, és a következő kontrollon az orvos egy gyűrött lapról, vagy ami rosszabb, emlékezetből próbálja rekonstruálni az elmúlt három hónapot.

Egy füzetnyi számoszlopból trendet kiolvasni az orvosnak is időigényes, a betegnek szinte lehetetlen. A súlyosabb gond, hogy a két kontroll közötti időszak vakfolt. Ha valakinek a vérnyomása hetek óta emelkedik, vagy egy reggel kiugróan magas értéket mér, arról az orvos jó eséllyel csak hónapokkal később értesül. Az orvosnak közben az idő a legszűkösebb erőforrása, nem várható el, hogy minden gondozott beteg adatait naponta átnézze. Nem több adatra van szüksége, hanem olyan eszközre, amely megmondja, kire kell odafigyelni.

A magas vérnyomás a WHO becslése szerint 2024-ben világszerte 1,4 milliárd 30–79 éves felnőttet érintett, a korosztály 33%-át [@who-hypertension]. Egy friss metaanalízis szerint az otthoni mérés csökkenti a vérnyomást, különösen akkor, ha távfelügyelettel vagy további orvosi támogatással párosul [@satoh2025-hbpm]. Az otthon mért adat tehát akkor ér a legtöbbet, ha valaki rendszeresen ránéz, és szükség esetén reagál.

Szakdolgozatomban erre készítek megoldást, egy olyan rendszert, amely a beteg és az orvos számára egy helyen fogja össze a méréseket, a kérdőíveket és a jelzéseket. A beteg a webes felületen rögzíti a méréseit, és kitölti az orvos által kirendelt állapotkérdőíveket, hiszen az állapot romolhat úgy is, hogy a számok még rendben vannak. Az orvos betegre szabott szabályokat állít be. A rendszer jelez, ha egy mérés átlépi a határt, ha a beteg néhány napon belül többször is a határ fölött mér, ha a kérdőívei egyre rosszabbak, vagy ha nem küld adatot, és minden jelzésnél látszik, melyik szabály és mely adatok váltották ki. A mérésekből és a kérdőívekből együtt számított státusz alapján az orvos rangsorolt beteglistát lát.

Hogy a rendszer valóban azt teszi-e, amit tervezek, mesterséges beteg-forgatókönyveken ellenőrzöm. Ugyanazokon az adatokon összevetem egy egyszerű határérték-figyeléssel, és megmutatom, hol és miért tér el tőle a jelzés, mikor vonja össze az ismétlődő eltéréseket, mikor jelez később, és mit ismer fel, amit a határérték-figyelés nem, például az elmaradt adatot. A rendszer demonstrációs célú, kizárólag mesterséges adatokkal működik, és nem helyettesíti az orvosi döntést.

A témát két okból választottam. Az egészségügy mint terület érdekelt, és olyan feladatot kerestem, amelyben egy teljes rendszert magam építhetek végig a felülettől a szerveren és az adatbázison át a konténerizált üzemeltetésig és a CI/CD folyamatokig.

## Területi áttekintés

Négy meglévő rendszert vizsgálok három kategóriából, két fogyasztói
naplóalkalmazást (SmartBP, mySugr), egy webes adatplatformot (Tidepool) és egy
intézményi távfelügyeleti platformot (Huma). Az állítások a gyártók hivatalos
oldalain, az alkalmazásáruházak leírásain és a súgóoldalakon alapulnak. A
mySugr-t és a Tidepoolt személyesen is kipróbáltam. Nyilvános anyagokból csak
az látszik, amit a gyártó leír. Ha egy funkcióról nem esik szó, abból nem
következik, hogy nincs.

### Fogyasztói naplóalkalmazások

**SmartBP.** Vérnyomásnapló iOS-re és Androidra. A beteg kézzel rögzíti a
méréseit, az alkalmazás kiszámolja a pulzusnyomást, az artériás
középnyomást (MAP) és a testtömegindexet, a méréseket módosítható határok
szerint színkódolja, és PDF- vagy CSV-riportot készít, amely e-mailben is
elküldhető [@smartbp-appstore]. Betegeknek szóló webes felületet sem a gyártó
oldalán, sem az áruházakban nem találtam. 2026 szeptemberében megjelent egy
ingyenes, webes klinikusi felület (SmartBP Clinic Care). A beteg klinikai
kóddal csatlakozik, az orvos hétnapos átlagokat, trendeket, mérési
aktivitást, gyógyszereket és riportokat lát [@smartbp-clinic]. A nyilvános
leírás szabályokról, riasztásról vagy kérdőívekről nem szól.

**mySugr.** A Roche cukorbetegeknek szóló naplója. Kézi rögzítést,
vércukormérő-csatlakoztatást és az orvosnak szóló PDF- és Excel-riportot
kínál. Az
EU-ban orvostechnikai eszköz (a napló IIa, a bóluskalkulátor IIb osztályú),
és csak kiválasztott országokban érhető el [@mysugr-site]. A magyar App
Store-ban elérhető, 2026. október 15-én telepítettem és kipróbáltam. A
céltartományt itt is a beteg állítja be (alapértelmezésben 70–180 mg/dl), és
testsúlycélt is megadhat, amely a testsúlyértékek színezését adja. A
PDF-riport a fizetős (PRO) változat része. A termék változik. A pumpavezérlő funkció 2026
júniusában megszűnt, a napló és a bóluskalkulátor megmaradt
[@mysugr-pumpcontrol], a Roche CGM-szenzorához tartozó
alkalmazások pedig a mySugr-be olvadnak [@accuchek-mysugr-switch].

### Webes adatplatform: Tidepool

A Tidepool nonprofit szervezet, a szoftvere nyílt forráskódú
[@tidepool-about]. Kizárólag diabéteszadattal foglalkozik. Inzulinpumpák,
folyamatos glükózmonitorok és vércukormérők adatait gyűjti, egy telepítendő
feltöltőprogrammal, az eszközgyártók felhőjével való összekapcsolással vagy
mobilalkalmazással [@tidepool-devices]. A webes felület dokumentációja csak
szöveges jegyzet rögzítését írja le [@tidepool-daily-view]. Az adatot a beteg
klinikai megosztókóddal vagy e-mailben oszthatja meg [@tidepool-sharing], és
Excel- vagy JSON-fájlba exportálhatja [@tidepool-export]. A céltartományt
alapesetben a beteg állítja be [@tidepool-target-range], a klinikai
csomagban (Tidepool+) a klinikus is rendelhet célt, előre beállítottak közül
[@tidepool-glycemic-targets]. A TIDE-felület glikémiás kategóriák szerint
automatikusan rangsorolja a betegeket. Az egyik kategória az alacsony
szenzorviselési idő, vagyis az adathiány [@tidepool-tide]. Az alapcsomag 250
betegig ingyenes, a bővebb betegszám szerint fizetős [@tidepool-plus-plans].

**Saját kipróbálás.** A webes felületet saját fiókkal próbáltam ki (utoljára
2026. október 15-én), a feltöltőprogramot és a mobilalkalmazást nem. A
dokumentációval egyezően nincs kézi mérésrögzítés, az „Upload Data" a
feltöltőprogram letöltését kéri (Mac vagy Windows). A céltartomány a beteg
saját profilbeállítása. Az alsó és a felső határt ő adja meg, és
visszaállíthatja az alapértékre (@abra:tidepool, B. melléklet).

### Intézményi távfelügyelet: Huma

A Huma platformja betegalkalmazásból és webes klinikusi portálból áll. A
beteg vitális jeleket és validált kérdőíveket küld, a portál a klinikus által
megadott küszöbök alapján jelöli meg a figyelmet igénylő betegeket, és
betegcsoportok szerinti priorizálást ad [@huma-hospital-at-home]. A platform
2023-ban betegségtől független szoftverként EU MDR IIb osztályú tanúsítást
kapott [@huma-mdr], 2024-ben pedig Huma Cloud Platform néven programozás
nélkül konfigurálható formában indult, intézményi partnerekkel
(gyógyszergyárak, egészségügyi szolgáltatók) [@huma-cloud-platform].
Nyilvános árazást és önkiszolgáló regisztrációt nem találtam, a hozzáférést
kérni kell [@huma-workspace].

## Összehasonlítás és a PULSE helye

A @abra:osszehasonlitas a négy vizsgált rendszert és a PULSE-t veti össze. A
jelölések a fejezetben hivatkozott forrásokon [@smartbp-appstore;
@smartbp-clinic; @mysugr-site; @tidepool-devices;
@tidepool-glycemic-targets; @tidepool-tide; @tidepool-plus-plans;
@huma-hospital-at-home; @huma-workspace; @mysugr-appstore] és a mySugr, illetve a Tidepool saját
kipróbálásán (2026. október 15.) alapulnak. Pipa és kereszt csak ott áll, ahol
ezt forrás vagy saját megfigyelés alátámasztja. Ahol a nyilvános leírás nem
szól egy funkcióról, azt külön jel mutatja.

![A vizsgált rendszerek és a PULSE összevetése](images/dolgozat_osszehasonlitas.png){#abra:osszehasonlitas}

Az első tervezéskor abból indultam ki, hogy a fogyasztói alkalmazásoknak
nincs orvosi oldaluk. Ez mára nem igaz. A SmartBP klinikusi felületet
indított, a Tidepool pedig automatikusan priorizálja a betegeket. Ez
megerősíti, hogy az otthoni adat orvosi feldolgozása valós igény. A PULSE
ezért nem azzal tér el, hogy van orvosi oldala, hanem a következőkkel.

1. **Egy helyen a mérés, a kérdőív és a jelzés.** A SmartBP leírása vércukorról
   nem szól, a mySugr a vérnyomást is rögzíti [@mysugr-manual], de a vércukorra
   épül, és állapotkérdőívről egyik leírása sem szól. A PULSE a betegnek és
   az orvosnak egy felületen adja a több mérést, a kérdőíveket és a belőlük
   számított közös státuszt. A mérést és a kérdőívet együtt a vizsgált
   rendszerek közül csak a Huma kezeli, az is csak intézményeknek.
2. **Az orvos által beállított, többféle szabály.** Nemcsak egyszeri küszöb,
   hanem időablakos ismétlődés, kérdőív-trend és elmaradt adat is, betegenként
   paraméterezve.
3. **Magyarázható, verziózott riasztás.** Minden riasztásnál látszik, melyik
   szabály melyik verziója, mely adatok alapján jelzett. A vizsgált rendszerek
   nyilvános anyagai ilyet nem írnak le.
4. **Az adathiány önálló jelzés.** Ha nincs friss adat, a státusz Adathiány,
   nem Rendben. A Tidepool szenzorviselési kategóriája hasonló gondolat, ami
   alátámasztja az irányt.

A PULSE demonstrációs rendszer, nem termék. Az összevetés célja nem az, hogy
jobbnak mutassam a meglévőknél, hanem hogy megmutassam, melyik tervezési
kérdésre ad saját választ.
