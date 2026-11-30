"""Alkalmazásbeállítások környezeti változókból (és helyben opcionálisan .env fájlból)."""

from zoneinfo import ZoneInfo

from pydantic import PositiveFloat, PositiveInt
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Helyi fejlesztéskor a docker-compose adatbázisára mutat. Szándékosan
    # 127.0.0.1 és nem localhost: a compose csak IPv4-en, a saját gépen teszi
    # elérhetővé a portot, a localhost viszont előbb IPv6-on (::1) próbálkozna,
    # és időtúllépésig várna.
    database_url: str = "postgresql+psycopg://pulse:pulse@127.0.0.1:5432/pulse"

    # A tokenek aláírókulcsa. Az alapérték CSAK helyi fejlesztésre való; a
    # demókörnyezetben a JWT_SECRET_KEY környezeti változóval kell felülírni.
    jwt_secret_key: str = "dev-only-insecure-secret-change-me-0123456789"
    # A bejelentkezés (access token) érvényessége percben.
    access_token_expire_minutes: int = 60

    # Előírás nélkül meddig számít frissnek a beteg legutóbbi adata (napban);
    # utána a státusz Adathiány (07_mukodesi_szabalyok.md, 1. rész).
    # Rendszerszintű beállítás, nem betegenkénti érték.
    data_freshness_days: int = 7

    # A rendszer időzónája (a hallgató döntése, 2026-10-12): minden beteg helyi
    # ideje ebből számítódik — a mérés helyi napja (M3: alkalmak) és a FHIR-export
    # időeltolása. Az adatbázis az időpontokat időzónával (UTC-ben) tárolja.
    timezone: str = "Europe/Budapest"

    # A háttérfolyamat (worker) két alkalom-ellenőrzése közti idő másodpercben
    # (OCCURRENCE_CHECK_INTERVAL_SECONDS). Alapból óránként (a hallgató döntése,
    # 2026-10-30): a határidők napi léptékűek, a pontosságot az idempotencia és
    # az „ellenőrzés most" végpont adja, nem az ütem. A demóhoz és a
    # teljesítményméréshez állítható.
    occurrence_check_interval_seconds: PositiveInt = 3600

    # A CQL-szolgáltatás (M3, K2) címe és a hívás időtúllépése másodpercben
    # (CQL_SERVICE_URL, CQL_TIMEOUT_SECONDS). Az alapcím a compose belső hálózata;
    # a szolgáltatás portot nem nyit a gép felé. Ha nem érhető el, csak a NICE-
    # kiértékelés végpontja ad hibát (503), a riasztás és a státusz nem függ tőle.
    cql_service_url: str = "http://cql:8080"
    cql_timeout_seconds: PositiveFloat = 5.0

    # Az orvosnak szóló e-mail-értesítés (M3, A9). SMTP_HOST üres = a küldés ki
    # van kapcsolva: a kézbesítési sorok küldés nélkül várakoznak (pl. a pytest
    # és a helyi futtatás alapból így megy). A compose a Mailpitre irányítja,
    # amely valódi címre nem továbbít.
    smtp_host: str = ""
    smtp_port: PositiveInt = 1025
    # A feladó címe (MAIL_FROM).
    mail_from: str = "pulse@pulse.example"
    # A felület címe a levélbeli hivatkozáshoz (APP_BASE_URL); az alapérték a
    # compose frontendje a saját gépen.
    app_base_url: str = "http://127.0.0.1:8080"
    # A háttérfolyamat kézbesítő körei közti idő másodpercben
    # (DELIVERY_INTERVAL_SECONDS): ennyi időnként ébred, és küldi a várakozó
    # leveleket; az alkalom-ellenőrzés a saját ütemében marad.
    delivery_interval_seconds: PositiveFloat = 30.0

    # A seed (python -m seed) admin fiókjának jelszava (DEMO_ADMIN_PASSWORD).
    # Üresen (alapból) az admin is a közös demójelszót kapja, mint az orvos- és
    # betegfiókok; a nyilvános demóban a szerver .env fájlja adja meg, így az
    # admin jelszava nem nyilvános. Csak az admin fiók létrehozásakor számít,
    # meglévő fiók jelszavát a seed nem írja át.
    demo_admin_password: str = ""

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.timezone)


settings = Settings()
