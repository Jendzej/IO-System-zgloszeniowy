# System zgłoszeń IT

Wewnętrzny helpdesk dla firmy zatrudniającej 150–300 osób, z działem IT złożonym z czterech pracowników wsparcia i koordynatora. Wymagania pochodzą z pliku `System zgloszen.md`.

## Uruchomienie

```bash
docker compose up --build
```

Plik `.env` nie jest potrzebny, bo `docker-compose.yml` ma wartości domyślne. Żeby zmienić porty albo reguły, skopiuj `.env.example` do `.env`.

| Usługa | Adres |
|---|---|
| Aplikacja (frontend React) | http://localhost:8080 |
| Mailpit (skrzynki pocztowe, kody logowania) | http://localhost:8026 |
| API (Swagger) | http://localhost:8001/api/docs |
| PostgreSQL | `localhost:5433`, baza/użytkownik/hasło: `helpdesk` |

Reset bazy do danych startowych: `docker compose down -v && docker compose up --build`.

> Porty na hoście są nietypowe (5433, 8001, 8026, 1026), żeby nie kolidowały z lokalnym PostgreSQL i innymi projektami. Jeżeli któryś jest zajęty, zmień go w `.env` (np. `DB_PORT=15432`). Zmieniając port Mailpit, ustaw też `MAILPIT_PUBLIC_URL`, a zmieniając port frontendu, ustaw `FRONTEND_URL`.

## Logowanie (bez haseł)

1. Na stronie http://localhost:8080 wpisz adres e-mail konta testowego.
2. W Mailpit (http://localhost:8026) otwórz wiadomość „Kod logowania: ……”.
3. Wpisz 6-cyfrowy kod albo kliknij link z wiadomości.

Kod i link są jednorazowe, ważne 15 minut. Dozwolone jest 5 prób wpisania kodu.

## Konta testowe

| Rola | Imię i nazwisko | E-mail |
|---|---|---|
| Koordynator wsparcia | Marek Kowalczyk | marek.kowalczyk@firma.pl |
| Pracownik wsparcia | Piotr Zieliński | piotr.zielinski@firma.pl |
| Pracownik wsparcia | Agnieszka Wójcik | agnieszka.wojcik@firma.pl |
| Pracownik wsparcia | Tomasz Kamiński | tomasz.kaminski@firma.pl |
| Pracownik wsparcia | Ewa Lewandowska | ewa.lewandowska@firma.pl |
| Zgłaszający (Księgowość) | Jan Kowalski | jan.kowalski@firma.pl |
| Zgłaszający (Sprzedaż) | Anna Nowak | anna.nowak@firma.pl |
| Zgłaszający (Logistyka) | Michał Wiśniewski | michal.wisniewski@firma.pl |
| Zgłaszający (Kadry) | Magdalena Dąbrowska | magdalena.dabrowska@firma.pl |
| **Obserwator**: kierownik księgowości, obserwuje ZG-4 i ZG-9 | Barbara Mazur | barbara.mazur@firma.pl |
| **Obserwator**: dyrektor sprzedaży, obserwuje ZG-5 i ZG-8 | Krzysztof Szymański | krzysztof.szymanski@firma.pl |

## Zgłoszenia przykładowe – scenariusze do sprawdzenia

| Nr | Status | Co sprawdzić | Zaloguj jako |
|---|---|---|---|
| ZG-1 | Nowe (nieprzydzielone) | Przydzielenie pracownikowi i ustalenie priorytetu | koordynator |
| ZG-2 | Nowe, utworzone e-mailem | Kolejka koordynatora | koordynator |
| ZG-3 | Przydzielone | „Rozpocznij realizację”, zapis rozwiązania | piotr.zielinski |
| ZG-4 | W realizacji, z obserwatorem i notatką wewnętrzną | Obserwator ma tylko odczyt i nie widzi notatki wewnętrznej | barbara.mazur |
| ZG-5 | Oczekuje na zgłaszającego | Odpowiedź zgłaszającego wraca zgłoszenie do statusu „W realizacji” | anna.nowak |
| ZG-6 | Rozwiązane wczoraj | Zgłaszający może zamknąć. Pracownik wsparcia **nie może** zamknąć, bo nie było prośby, a od rozwiązania minęło mniej niż 5 dni | magdalena.dabrowska / ewa.lewandowska |
| ZG-7 | Rozwiązane 9 dni temu, zgłaszający nieaktywny | Pracownik wsparcia zamyka **bez potwierdzenia** z powodu braku aktywności | piotr.zielinski |
| ZG-8 | Rozwiązane, zgłaszający poprosił o zamknięcie | Pracownik wsparcia zamyka **na prośbę zgłaszającego** | agnieszka.wojcik |
| ZG-9 | Zamknięte przez zgłaszającego | Historia i brak możliwości edycji | jan.kowalski / barbara.mazur |
| ZG-10 | Zamknięte z powodu braku aktywności | Powód zamknięcia w historii | magdalena.dabrowska |
| ZG-11 | W realizacji, priorytet krytyczny | Notatka wewnętrzna koordynatora | tomasz.kaminski |

### Poczta helpdesku (helpdesk@firma.pl)

Mailpit przechwytuje całą pocztę SMTP. Backend co 15 s pyta API Mailpit o wiadomości zaadresowane do `helpdesk@firma.pl` i obsługuje je tak:

- wiadomość od pracownika, bez znacznika w temacie, tworzy **nowe zgłoszenie** w kategorii „Inne › Inne”;
- wiadomość ze znacznikiem `[ZG-<nr>]` w temacie dodaje **komentarz** do zgłoszenia. Dotyczy to zgłaszającego, przydzielonego pracownika i koordynatora;
- wiadomość od obserwatora, do zamkniętego zgłoszenia albo od nieznanego nadawcy jest odrzucana, a nadawca dostaje odpowiedź z wyjaśnieniem.

Interfejs Mailpit nie ma funkcji „Napisz”, dlatego do wysyłki służy skrypt:

```bash
./scripts/wyslij-do-helpdesku.sh jan.kowalski@firma.pl "Nie działa mysz" "Mysz bezprzewodowa nie reaguje."
./scripts/wyslij-do-helpdesku.sh anna.nowak@firma.pl "Re: [ZG-5] VPN" "Router: TP-Link Archer C6, klient VPN 4.2"
```

Można też użyć dowolnego klienta SMTP na `localhost:1026`.

Wszystkie powiadomienia system wysyła z adresu `helpdesk@firma.pl`. Każdy uczestnik ma w Mailpit swoją skrzynkę, którą można filtrować po adresacie. Powiadomienia dotyczą:
- przyjęcia zgłoszenia (zgłaszający) i nowego zgłoszenia (koordynator);
- przydziału (pracownik, zgłaszający, obserwatorzy);
- zmiany priorytetu, odpowiedzi, prośby o informacje i zmiany statusu;
- rozwiązania, prośby o zamknięcie i zamknięcia;
- udostępnienia zgłoszenia obserwatorowi.

## Stos technologiczny

| Warstwa | Technologia | Uzasadnienie |
|---|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, psycopg 3 | Typowane API, automatyczna dokumentacja OpenAPI i mało kodu szablonowego |
| Frontend | React 18 + Vite, React Router; nginx serwuje aplikację i przekazuje `/api` do backendu | Jedna domena, więc nie trzeba konfigurować CORS. Brak ciężkich bibliotek UI |
| Baza | PostgreSQL 16; schemat i dane tworzą skrypty SQL w `db/init` | Skrypty łatwo przejrzeć i są uruchamiane automatycznie przy pierwszym starcie |
| Poczta | Mailpit | SMTP do wysyłki, API do odbioru poczty helpdesku, interfejs do odczytu kodów logowania |
| Autoryzacja | Kod lub link jednorazowy wysyłany e-mailem, sesja w JWT (HS256) | Bez haseł. Kody są przechowywane jako HMAC-SHA256 |

## Struktura projektu

```
helpdesk/
├── docker-compose.yml
├── .env.example
├── db/init/
│   ├── 01_schema.sql            # tabele, klucze, indeksy
│   ├── 02_dane_startowe.sql     # role, statusy, priorytety, kategorie
│   └── 03_dane_przykladowe.sql  # użytkownicy, zgłoszenia, komentarze, historia
├── backend/
│   ├── Dockerfile, requirements.txt
│   └── app/
│       ├── main.py              # aplikacja, start odbioru poczty
│       ├── config.py            # konfiguracja (zmienne środowiskowe)
│       ├── models.py            # modele ORM + stałe ról/statusów
│       ├── permissions.py       # JEDYNE źródło reguł uprawnień
│       ├── security.py          # JWT, kody logowania
│       ├── schemas.py           # walidacja wejścia
│       ├── routers/             # auth, tickets, meta (słowniki, statystyki)
│       └── services/
│           ├── workflow.py      # proces obsługi zgłoszenia + historia
│           ├── mailer.py        # wysyłka i szablony e-maili
│           └── inbound.py       # odbiór poczty helpdesk@firma.pl
├── frontend/
│   ├── Dockerfile, nginx.conf, package.json, vite.config.js
│   └── src/ (pages: logowanie, lista, nowe zgłoszenie, szczegóły, panel koordynatora)
└── scripts/wyslij-do-helpdesku.sh
```

## Model danych

- **users**: pracownicy. Pole `role_code` przyjmuje wartość `zglaszajacy`, `wsparcie` albo `koordynator`.
- **tickets**: zgłoszenia. Każde ma zgłaszającego, opcjonalnie przydzielonego pracownika, kategorię, priorytet i status. Przechowuje też rozwiązanie, `resolved_at`, `close_requested_at`, `closed_at`, `closed_by`, `close_reason` oraz `last_reporter_activity_at`.
- **ticket_observers** (N:M zgłoszenie–użytkownik): udostępnienia do odczytu.
- **comments**: odpowiedzi. Komentarz z `is_internal` to notatka widoczna tylko dla działu IT.
- **ticket_events**: pełna historia: utworzenie, statusy, przydziały, priorytety, kategorie, rozwiązanie, prośba o zamknięcie, obserwatorzy.
- **categories**: dwa poziomy (`parent_id`), każda kategoria ma domyślny priorytet.
- **ticket_statuses**, **priorities**, **roles**: słowniki. Kody są stałe, etykiety można edytować w bazie.
- **login_tokens**: jednorazowe kody i linki logowania.
- **inbound_emails**: wiadomości już przetworzone z helpdesku, dzięki czemu każda jest obsłużona tylko raz.

**Statusy:** Nowe → Przydzielone → W realizacji ⇄ Oczekuje na zgłaszającego → Rozwiązane → Zamknięte. Z „Rozwiązane” można wrócić do „W realizacji”, gdy zgłaszający zgłosi, że problem nadal występuje.

**Priorytety** (docelowy czas reakcji / rozwiązania): Niski 16 h / 80 h, Normalny 8 h / 24 h, Wysoki 2 h / 8 h, Krytyczny 1 h / 4 h.

**Kategorie i podkategorie:**
- Sprzęt komputerowy: komputer/laptop, monitor i akcesoria, drukarki i skanery, telefon służbowy, zamówienie sprzętu.
- Oprogramowanie: system operacyjny, Microsoft 365, instalacja, ERP, CRM, inne aplikacje.
- Konta i uprawnienia: reset hasła, onboarding, offboarding, dostęp do zasobów, MFA.
- Sieć i internet: brak dostępu, Wi-Fi, VPN, wolna sieć.
- Poczta i komunikacja: e-mail, kalendarz, Teams, VoIP.
- Bezpieczeństwo: phishing, wirus, utrata sprzętu, wyciek danych.
- Pliki i dane: dyski sieciowe, OneDrive/SharePoint, odzyskiwanie danych.
- Inne: pytanie, inne.

## Uprawnienia

| Operacja | Zgłaszający | Obserwator | Pracownik wsparcia | Koordynator |
|---|---|---|---|---|
| Widzi zgłoszenia | własne | tylko udostępnione mu | przydzielone mu | wszystkie |
| Tworzenie zgłoszenia (WWW lub e-mail) | ✔ | – | – | – |
| Komentarz / uzupełnienie informacji | ✔ | ✘ | ✔ (przydzielone) | ✔ |
| Notatka wewnętrzna | – | – | ✔ | ✔ |
| Dodanie lub usunięcie obserwatora | ✔ | ✘ | – | – |
| Przydział, priorytet, kategoria | – | ✘ | – | ✔ |
| Zmiana statusu, zapis rozwiązania | – | ✘ | ✔ (przydzielone) | – |
| Zamknięcie rozwiązanego zgłoszenia | ✔ | ✘ | na prośbę zgłaszającego **lub** po N dniach jego braku aktywności | – |
| Prośba o zamknięcie, ponowne otwarcie („nadal występuje”) | ✔ | ✘ | – | – |

Obserwatorem może zostać tylko pracownik z rolą „zgłaszający”, np. przełożony. Ta sama osoba może być zgłaszającym we własnych zgłoszeniach i obserwatorem w cudzych. Dostęp do cudzego zgłoszenia kończy się odpowiedzią 404, żeby nie ujawniać, że zgłoszenie istnieje.

## Przyjęte założenia (konfigurowalne)

| Kwestia otwarta w specyfikacji | Założenie | Konfiguracja |
|---|---|---|
| Po jakim czasie braku aktywności pracownik może zamknąć zgłoszenie | **5 dni** od rozwiązania lub od ostatniej aktywności zgłaszającego (liczy się późniejsza data). Aktywność to komentarz, prośba, ponowne otwarcie albo dodanie obserwatora | `INACTIVITY_DAYS` |
| Nazwy statusów | Nowe, Przydzielone, W realizacji, Oczekuje na zgłaszającego, Rozwiązane, Zamknięte | tabela `ticket_statuses` (etykiety, kolory) |
| Czy obserwator to osobna rola | Nie. To rola kontekstowa w ramach konkretnego zgłoszenia | – |
| Co zamyka pracownik | Tylko zgłoszenie „Rozwiązane” z zapisanym rozwiązaniem. Prośbę o zamknięcie można wysłać na każdym etapie, ale pracownik i tak musi najpierw zapisać rozwiązanie | – |
| Czy koordynator zamyka zgłoszenia | Nie, bo specyfikacja wymienia tylko zgłaszającego i pracownika wsparcia | – |
| Odpowiedź na „Oczekuje na zgłaszającego” | Automatycznie przywraca status „W realizacji” | `AUTO_RESUME_ON_REPORTER_REPLY` |
| Czy pracownicy wsparcia widzą cudze zgłoszenia | Nie, widzą tylko przydzielone im | `AGENTS_SEE_ALL_TICKETS=true` daje podgląd wszystkich zgłoszeń tylko do odczytu |
| Priorytet nowego zgłoszenia | Domyślny priorytet kategorii, który potem ustala koordynator | tabela `categories` |
| Zgłoszenia z e-maila | Trafiają do podkategorii „Inne”, a koordynator może zmienić kategorię | `INBOUND_DEFAULT_CATEGORY` |
| Ważność kodu logowania | 15 minut, 5 prób | `LOGIN_CODE_TTL_MINUTES`, `LOGIN_CODE_MAX_ATTEMPTS` |
