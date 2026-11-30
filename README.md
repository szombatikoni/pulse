# pulse
PULSE — Patient Understanding through Limits, Signals and Evaluation. Chronic care remote patient monitoring with rule-based, explainable alerting.
[Módosított terv](Modositott_terv.docx) · [M1 leadandók](docs/M1/)

## Mérföldkövek

| # | Tartalom | Határidő |
|---|---|---|
| M1 | Feladatkiírás, követelmények, adatmodell, képernyővázlatok, ütemterv | 2026. szept. 27. |
| M2 | Technikai próba: 1 mérés + 1 kérdőív teljes folyamata Dockerrel | 2026. okt. 18. |
| M3 | Szabálymotor + kérdőívmodul verziózással, riasztás-életút, jogosultság, tesztek | 2026. nov. 22. |
| M4 | Kiértékelés mérésekkel, teljes tesztkészlet, CI/CD + demó, dolgozat | 2026. dec. 12. |

## Szakdolgozat 1 – a pótolt leadandók

| Leadandó | Hol található |
|---|---|
| Feladatkiírás | [PULSE_M1.pdf](docs/M1/PULSE_M1.pdf), 1. fejezet (forrás: [01_feladatkiiras.md](docs/M1/01_feladatkiiras.md)) |
| Funkcionális specifikáció | [PULSE_M1.pdf](docs/M1/PULSE_M1.pdf), 2–6. fejezet: követelmények, adatmodell, működési szabályok, folyamatábrák, képernyővázlatok; a use-case ábra a kezdeti dolgozat 3. fejezetében ([images/use_case.png](images/use_case.png)) |
| Kezdeti dolgozat | PDF: [Google Drive-mappa](https://drive.google.com/drive/folders/1P885HulHbnjETtmCZZ-CA2U3vybnIm5e?usp=sharing); forrás: [docs/dolgozat/](docs/dolgozat/) |
| PoC (működő prototípus) | a kód az [`m2` címkénél](https://github.com/szombatikoni/pulse/tree/m2); indítás: lásd lent; bemutató videó: [Google Drive-mappa](https://drive.google.com/drive/folders/1P885HulHbnjETtmCZZ-CA2U3vybnIm5e?usp=sharing); integrációs próba: [integration/](integration/) |

## Indítás Dockerrel

A teljes rendszer (adatbázis, backend, háttérfolyamat, CQL-szolgáltatás,
fejlesztői postafiók, webes felület) két paranccsal indul. Pythont, Node.js-t vagy PostgreSQL-t nem kell telepíteni, ezek a
konténerekben futnak.

### Előfeltételek

- **Docker Desktop** (Windows, macOS) vagy Docker Engine + Compose (Linux):
  https://docs.docker.com/get-docker/
- **Windowson** a Docker Desktop a WSL2-re épül. Ha még nincs telepítve, egy
  rendszergazdai PowerShellben: `wsl --install --no-distribution`, majd
  újraindítás.
- A Docker Desktop fusson (a tálcán a bálna ikon, „Engine running").

### Indítás

```bash
# A fejlesztés a develop ágon halad; a main az utolsó lezárt mérföldkő állapota
git clone --branch develop https://github.com/szombatikoni/pulse.git
cd pulse

# Az image-ek felépítése és a konténerek indítása a háttérben
# (az első indítás a letöltések miatt néhány percig tart)
docker compose up --build -d

# Mesterséges demóadatok (méréstípusok, felhasználók, összerendelések,
# szabályok, mérések, a „Közérzet" kérdőív kitöltésekkel); ismételten is futtatható
docker compose exec api python -m seed
```

Ezután:

| Mi | Cím |
|---|---|
| Webes felület | http://localhost:8080 |
| API-dokumentáció (Swagger) | http://localhost:8000/api/docs |
| Fejlesztői postafiók (Mailpit) | http://localhost:8025 |

Új riasztásnál a beteghez rendelt orvosok e-mailt kapnak. A leveleket a
Mailpit fogja el, valódi címre semmi nem megy ki; a levél a riasztás után
nagyjából fél percen belül érkezik meg. Közvetlenül a seed után a postafiók
üres.

### Demófiókok

Mind mesterséges; a közös jelszó: **`pulse-demo-2026`**. A nyilvános
demókörnyezetben ez csak az orvos- és betegfiókokra érvényes: ott az admin fiók
jelszavát a szerveren kell megadni (`DEMO_ADMIN_PASSWORD`), és nem nyilvános
(lásd Telepítés / demókörnyezet).

| Szerepkör | E-mail | Megjegyzés |
|---|---|---|
| Orvos | `dr.kovacs@pulse.example` | négy beteg, mindegyik más státuszban |
| Orvos | `dr.nagy@pulse.example` | Tóth Mária kezelőorvosa |
| Beteg | `varga.bela@pulse.example` | Súlyos: egy mérése 180 Hgmm felett |
| Beteg | `szabo.janos@pulse.example` | Figyelem: három 140/90 feletti mérés egy héten belül, és a kérdőíve a figyelmeztető sávban |
| Beteg | `kiss.ilona@pulse.example` | Adathiány: a múlt heti kérdőívkitöltése elmaradt |
| Beteg | `molnar.katalin@pulse.example` | Rendben |
| Beteg | `toth.maria@pulse.example` | Adathiány: az előírt esti pulzusmérést és a heti kérdőívet még nem teljesítette (Nagy doktor betege) |
| Admin | `admin@pulse.example` | felhasználók, orvos–beteg összerendelések, a méréstípusok rögzíthető tartománya; betegadatot nem lát |

A mérések időpontjai a seed futtatásához képest relatívak (az utolsó mérés
a legutóbbi reggel 7:30-as, magyar idő szerint). **A demó a seed napján
mutatja a fenti státuszokat.** Másnap 10 órától, a napi vérnyomásmérés
határidejétől a Rendben lévő beteg is Adathiányba kerül, mert az aznapi mérése
hiányzik. A seed ismételt futtatása a meglévő adatokat nem frissíti, ezért
bemutató előtt érdemes tisztán újrakezdeni: `docker compose down -v`, majd
újra az indítás és a seed.

### Leállítás

```bash
docker compose down        # leállítás, az adatok megmaradnak
docker compose down -v     # leállítás ÉS az adatbázis törlése (tiszta újrakezdés)
```

### Beállítások (nem kötelező)

Az alapértékek helyi kipróbálásra valók. Eltérő jelszóhoz vagy aláírókulcshoz
másold a `.env.example` fájlt `.env` néven, és írd át. A compose
automatikusan beolvassa. Nyilvános környezetben a `JWT_SECRET_KEY`-t
kötelező lecserélni. Az e-mail-küldés üres `SMTP_HOST=` értékkel kapcsolható
ki; a riasztás ilyenkor is létrejön, a levél küldés nélkül vár.

A portok (8080, 8000, 8025, 5432) csak a saját gépről érhetők el. Ha valamelyik
foglalt (például fut már egy PostgreSQL az 5432-esen), a `docker-compose.yml`
`ports:` sorában írható át.

## Fejlesztés

| Feladat | Parancs (a megadott mappában) |
|---|---|
| Csak az adatbázis indítása | `docker compose up -d db` (gyökér) |
| Backend helyben (Python 3.12, [uv](https://docs.astral.sh/uv/)) | `uv sync`, majd `uv run uvicorn app.main:app --reload` (`backend/`) |
| Backend-tesztek | `uv run pytest` (`backend/`; futó adatbázis kell) |
| Frontend helyben (Node.js 24) | `npm install`, majd `npm run dev` → http://localhost:5173 (`frontend/`) |
| Kódellenőrzés | `uv run ruff check .` (`backend/`), `npm run lint` (`frontend/`) |
| Böngészős folyamatteszt ([Playwright](https://playwright.dev/)) | `npm ci`, `npx playwright install chromium`, majd `npx playwright test` (`e2e/`; lásd lent) |

A CI (GitHub Actions) a `develop` és a `main` ágra kerülő minden változtatásnál
ugyanezeket futtatja, a CQL-szolgáltatás tesztjeivel együtt: `.github/workflows/ci.yml`.

### Böngészős folyamatteszt

Az `e2e/` tesztek a fő folyamatokat a felületen viszik végig: a beteg mér és
kérdőívet tölt ki, az orvos a listán és az adatlapon látja a jelzést, idegen
beteg adatlapját pedig nem nyithatja meg; emellett a szabályverziókat, a
riasztás életútját, a mérésjavítást, a követési tervet, a kérdőívszerkesztőt,
a NICE-kiértékelés paneljét, az admin felületet (létrehozás, összerendelés,
letiltás), az orvosi megjegyzést és a lejárt munkamenet utáni helyben
újrabelépést is ellenőrzik. Futó rendszert és **frissen seedelt**
adatbázist vár, és **módosítja az adatokat**. Hogy a saját demóadataid
megmaradjanak, külön példányon érdemes futtatni (a fő példány leállítása után,
mert ugyanazokat a portokat használja):

```bash
docker compose -p pulse-e2e up --build -d --wait
docker compose -p pulse-e2e exec api python -m seed
cd e2e && npx playwright test && cd ..
docker compose -p pulse-e2e down -v   # a tesztpéldány és az adatbázisa törlése
```

## Telepítés / demókörnyezet

A nyilvános demó egy Ubuntu-szerveren fut, Docker Compose-zal:
https://pulse.146-190-229-102.sslip.io (az sslip.io a nevet a szerver IP-címére
oldja fel).

- **Felépítés:** ugyanaz a hat szolgáltatás, mint helyben, és előttük a
  [Caddy](https://caddyserver.com/), amely Let's Encrypt-tanúsítványt kér, és
  egyedüliként nyit portot (80, 443). A kérés útja: böngésző → Caddy → a
  frontend nginx-e → az `/api/` útvonal az API-hoz. Az adatbázis, a
  CQL-szolgáltatás és a Mailpit kívülről nem érhető el.
- **Fájlok:** [`deploy/docker-compose.prod.yml`](deploy/docker-compose.prod.yml)
  (a szerveren `/opt/pulse/docker-compose.yml`), [`deploy/Caddyfile`](deploy/Caddyfile),
  [`deploy/valtozat.sh`](deploy/valtozat.sh) (a futó változat nyilvántartása),
  a titkok mintája: [`deploy/.env.example`](deploy/.env.example).
- **Image-ek:** a szerveren nincs build. A GitHub Actions építi őket, és a
  GHCR-be tölti (`ghcr.io/szombatikoni/pulse-api`, `-frontend`, `-cql`), a
  commit teljes, 40 karakteres SHA-jával címkézve; a `latest` a legutóbb
  sikeresen kitelepített változat.
- **Futó változat:** sikeres kitelepítés után a szerveren a `deployed-tag` a
  futó, a `previous-tag` az előző változat SHA-ja, és a `valtozat.sh` által írt
  `docker-compose.override.yml` miatt a kézi `docker compose` parancsok is a
  futó változat image-eit használják. A szerveren e kettő image-ei maradnak meg.
- **GHCR-hozzáférés:** a workflow által létrehozott csomagok privátak is
  lehetnek. A workflow ezt kezeli; kézi letöltéshez (`docker compose pull`) a
  szerveren előbb `docker login ghcr.io` kell egy `read:packages` jogú
  tokennel, utána `docker logout ghcr.io`. Ehelyett a három csomag a GitHubon
  nyilvánossá is tehető (Package settings → Change visibility).

### Első beállítás

1. A szerveren a `deploy` felhasználóval hozd létre az `/opt/pulse/.env` fájlt a
   `deploy/.env.example` alapján (`chmod 600`). Kötelező: `PULSE_HOST`,
   `POSTGRES_PASSWORD`, `JWT_SECRET_KEY`, `DEMO_ADMIN_PASSWORD`; a mintában a
   három titok üres, és ha bármelyik hiányzik vagy üres, a compose nem indul el. Az adatbázis-jelszó
   csak betűt és számot tartalmazzon (`openssl rand -hex 32`).
2. A GitHubon (Settings → Secrets and variables → Actions) három repó-titok kell:
   - `DEPLOY_SSH_KEY`: a `deploy` felhasználó erre a célra készült privát kulcsa;
   - `DEPLOY_HOST`: a szerver IP-címe;
   - `DEPLOY_KNOWN_HOSTS`: a szerver host-kulcsa, például
     `ssh-keyscan -t ed25519 146.190.229.102` kimenete, miután az ujjlenyomatát a
     szerver konzolján (`ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`) összevetetted.

### Kitelepítés

A [`.github/workflows/deploy.yml`](.github/workflows/deploy.yml) akkor fut, amikor
a CI egy `main` ágra történt push után sikeresen lefutott; piros CI után nincs
kitelepítés. Kézzel is indítható az Actions fülön a `main` ágról; ilyenkor a
`main` aktuális commitja kerül ki, a CI megvárása nélkül. A GitHub a workflow-t
a `main` ágon lévő példányából futtatja, ezért az első automatikus kitelepítés
a fájl `main`-be kerülése után indul.

Lépései: az image-ek építése és feltöltése; a szerveren a compose-fájl, a
Caddyfile és a `valtozat.sh` feltöltése; az image-ek letöltése;
`docker compose up -d --wait` (az API induláskor lefuttatja a migrációkat,
`alembic upgrade head`); végül a nyilvános `/api/health` ellenőrzése. Ha ez
sikerül, a workflow rögzíti a futó változatot (a compose-fájlt és a
Caddyfile-t is, mint bevált példányt), és törli a régi image-eket. Ha a
feltöltés, a letöltés, az indítás vagy a nyilvános ellenőrzés elbukik (vagy a
futás közben megszakad), a workflow visszaindítja a legutóbb rögzített
változatot a bevált fájlokkal (a naplóban „VISSZAÁLLÁS"), a job pedig piros
marad. Az építés hibája a szerverhez nem nyúl; a rögzítés hibája után nincs
automatikus visszaállás; a takarítás hibája a kitelepítést nem teszi pirossá.
Az első kitelepítésnél nincs mire visszaállni.

Ha az új változat migrációja lefutott, és csak utána bukott el valami (például
az állapot-ellenőrzés), az adatbázis előrébb jár, mint a régi image: a régi
API ilyenkor nem indul el, a visszaállás is elbukik. Ekkor kézzel kell
dönteni: javítás és új kitelepítés, vagy az adatbázis visszaléptetése (lásd
lent), vagy tiszta újrakezdés.

### Demóadat

Az első kitelepítés után, a szerveren:

```bash
cd /opt/pulse
docker compose exec api python -m seed
```

Az admin fiók (`admin@pulse.example`) jelszava itt a `DEMO_ADMIN_PASSWORD`
értéke, nem a közzétett közös jelszó; a seed ki sem írja. Az orvos- és
betegfiókok a közös demójelszóval lépnek be. A változó csak az admin fiók
létrehozásakor számít: a seed meglévő fiók jelszavát nem írja át, ezért
utólagos cseréjéhez az adatbázist újra kell kezdeni (lásd alább).

A demó ugyanúgy a seed napján mutatja a leírt státuszokat, mint helyben. Tiszta
újrakezdés csak az adatbázis törlésével (a tanúsítvány kötete megmarad, így a
Caddy nem kér újat). A futó változat image-ei a szerveren vannak, ezért ehhez
nem kell GHCR-belépés:

```bash
cd /opt/pulse
docker compose down
docker volume rm pulse-demo_pgdata
docker compose up -d --wait
docker compose exec api python -m seed
```

### Mailpit SSH-alagúton

A Mailpit felülete nincs kitéve a hálózatra. A saját gépről:

```bash
# A Mailpit konténer belső címe a szerveren
ssh deploy@146.190.229.102 "docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' pulse-demo-mailpit-1"
# Alagút erre a címre (a kiírt IP-vel), majd a böngészőben: http://localhost:8025
ssh -N -L 8025:<a-kiírt-IP>:8025 deploy@146.190.229.102
```

### Visszaállás korábbi változatra

Az előző változat image-ei a szerveren vannak, ezért erre belépés nélkül lehet
visszaállni. A címke mindig a teljes, 40 karakteres commit SHA (a rövid
alakot a szkript nem fogadja el). A szerveren:

```bash
cd /opt/pulse
cimke=$(cat previous-tag)     # vagy egy korábbi commit teljes SHA-ja
PULSE_TAG=$cimke docker compose up -d --wait
sh valtozat.sh rogzit $cimke  # ettől kezdve a kézi parancsok is ezt használják
```

Régebbi változatnál az image-eket előbb le kell tölteni
(`PULSE_TAG=$cimke docker compose pull`); privát csomagoknál ehhez előbb
`docker login ghcr.io` kell (lásd fent). A következő automatikus kitelepítés
ettől függetlenül a saját commitját telepíti. A szerveren a compose-fájl és a
Caddyfile a legutóbbi kitelepítésé; a legutóbb rögzített változattal bevált
példányuk `docker-compose.yml.bevalt` és `Caddyfile.bevalt` néven megvan.

A migrációk csak előre futnak: ha a korábbi változat óta új migráció került
be, a régi API nem indul el. Ilyenkor a visszaállás előtt, még a futó újabb
image-dzsel kell az adatbázist visszaléptetni
(`docker compose exec api alembic downgrade <revízió>`), vagy tisztán
újrakezdeni.

## Integrációs próba (CQL + FHIR)

Az `integration/` mappa egy önálló próba: egy mesterséges beteg FHIR R4
adatcsomagján lefuttatja a NICE NG136 otthoni vérnyomásmérés-összesítéséből
készült, ELM-re lefordított CQL-szabályt a `cql-execution` motorral, és az
eredményt egy a motortól független kézi számítással veti össze (a fordítás
külön lépésként megismételhető). Csak Docker kell hozzá;
a leírás és a parancsok: [integration/README.md](integration/README.md).

A követési terv, a szabályok és a riasztás FHIR R4 erőforrásokra
(PlanDefinition, Library, CarePlan) való leképezésének terve, táblázattal és
példával: [integration/FHIR_lekepezes.md](integration/FHIR_lekepezes.md).
Ez terv, nem megvalósítás.

## Kódrendszerek

A méréstípusok jelentését LOINC-kód, a mértékegységet UCUM-kód rögzíti.

This material contains content from LOINC (http://loinc.org). LOINC is
copyright © 1995+, Regenstrief Institute, Inc. and the Logical Observation
Identifiers Names and Codes (LOINC) Committee and is available at no cost
under the license at http://loinc.org/license. LOINC® is a registered United
States trademark of Regenstrief Institute, Inc.

## Fontos megjegyzés

Demonstrációs célú szakdolgozati rendszer, amely kizárólag mesterséges
(szintetikus) adatokkal működik. Nem orvostechnikai eszköz, és nem helyettesíti
az orvosi döntést.
