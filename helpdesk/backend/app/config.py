"""Konfiguracja aplikacji – wartości czytane ze zmiennych środowiskowych (.env)."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- Baza danych ---
    database_url: str = "postgresql+psycopg://helpdesk:helpdesk@db:5432/helpdesk"

    # --- Bezpieczeństwo / logowanie ---
    jwt_secret: str = "zmien-mnie-na-dlugi-losowy-ciag"
    jwt_expire_hours: int = 12
    login_code_ttl_minutes: int = 15
    login_code_max_attempts: int = 5

    # --- Adresy ---
    frontend_url: str = "http://localhost:8080"
    # publiczny adres interfejsu Mailpit (wyświetlany na stronie logowania)
    mailpit_public_url: str = "http://localhost:8026"

    # --- Poczta (Mailpit) ---
    smtp_host: str = "mailpit"
    smtp_port: int = 1025
    helpdesk_email: str = "helpdesk@firma.pl"
    helpdesk_name: str = "Helpdesk IT"
    mailpit_api_url: str = "http://mailpit:8025"
    inbound_enabled: bool = True
    inbound_poll_seconds: int = 20
    # kategoria (podkategoria) przypisywana zgłoszeniom utworzonym z e-maila
    inbound_default_category: str = "Inne"

    # --- Reguły biznesowe (założenia – patrz README) ---
    # Po ilu dniach braku aktywności zgłaszającego od rozwiązania zgłoszenia
    # pracownik wsparcia może je zamknąć bez potwierdzenia.
    inactivity_days: int = 5
    # Czy odpowiedź zgłaszającego na zgłoszenie "Oczekuje na zgłaszającego"
    # automatycznie przywraca status "W realizacji".
    auto_resume_on_reporter_reply: bool = True
    # Czy pracownicy wsparcia mogą przeglądać (tylko odczyt) zgłoszenia
    # nieprzydzielone im. Domyślnie widzą wyłącznie swoje.
    agents_see_all_tickets: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
