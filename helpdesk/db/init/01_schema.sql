-- =====================================================================
-- System zgłoszeń IT – schemat bazy danych
-- Wykonywany automatycznie przy pierwszym starcie kontenera PostgreSQL
-- (pusty wolumen). Aby odtworzyć bazę: docker compose down -v
-- =====================================================================

SET client_encoding = 'UTF8';

-- ---------------------------------------------------------------------
-- Słowniki
-- ---------------------------------------------------------------------

-- Role systemowe. Obserwator NIE jest rolą systemową – jest rolą
-- kontekstową wynikającą z wpisu w ticket_observers.
CREATE TABLE roles (
    code        VARCHAR(20) PRIMARY KEY,
    label       VARCHAR(60) NOT NULL
);

-- Statusy zgłoszeń. Kody są stałe (używane w logice), etykiety można
-- dowolnie zmieniać w bazie – interfejs pobiera je z API.
CREATE TABLE ticket_statuses (
    code        VARCHAR(30) PRIMARY KEY,
    label       VARCHAR(60) NOT NULL,
    description TEXT,
    sort_order  INT NOT NULL DEFAULT 0,
    is_final    BOOLEAN NOT NULL DEFAULT FALSE,
    color       VARCHAR(20) NOT NULL DEFAULT '#64748b'
);

CREATE TABLE priorities (
    code                 VARCHAR(20) PRIMARY KEY,
    label                VARCHAR(40) NOT NULL,
    sort_order           INT NOT NULL DEFAULT 0,
    response_time_hours  INT NOT NULL,
    resolution_time_hours INT NOT NULL,
    color                VARCHAR(20) NOT NULL DEFAULT '#64748b'
);

-- Kategorie dwupoziomowe: parent_id IS NULL => kategoria główna,
-- w przeciwnym razie podkategoria.
CREATE TABLE categories (
    id                     SERIAL PRIMARY KEY,
    parent_id              INT REFERENCES categories(id) ON DELETE RESTRICT,
    name                   VARCHAR(120) NOT NULL,
    description            TEXT,
    default_priority_code  VARCHAR(20) REFERENCES priorities(code),
    sort_order             INT NOT NULL DEFAULT 0,
    is_active              BOOLEAN NOT NULL DEFAULT TRUE,
    UNIQUE (parent_id, name)
);

-- ---------------------------------------------------------------------
-- Użytkownicy i logowanie (bez haseł – kody/linki wysyłane e-mailem)
-- ---------------------------------------------------------------------

CREATE TABLE users (
    id             SERIAL PRIMARY KEY,
    email          VARCHAR(255) NOT NULL UNIQUE,
    full_name      VARCHAR(160) NOT NULL,
    department     VARCHAR(120),
    job_title      VARCHAR(120),
    role_code      VARCHAR(20) NOT NULL REFERENCES roles(code),
    is_active      BOOLEAN NOT NULL DEFAULT TRUE,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_login_at  TIMESTAMPTZ
);

CREATE TABLE login_tokens (
    id               SERIAL PRIMARY KEY,
    user_id          INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    code_hash        VARCHAR(128) NOT NULL,
    link_token_hash  VARCHAR(128) NOT NULL UNIQUE,
    expires_at       TIMESTAMPTZ NOT NULL,
    used_at          TIMESTAMPTZ,
    attempts         INT NOT NULL DEFAULT 0,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_login_tokens_user ON login_tokens(user_id);

-- ---------------------------------------------------------------------
-- Zgłoszenia
-- ---------------------------------------------------------------------

CREATE TABLE tickets (
    id                         SERIAL PRIMARY KEY,
    title                      VARCHAR(200) NOT NULL,
    description                TEXT NOT NULL,
    reporter_id                INT NOT NULL REFERENCES users(id),
    assignee_id                INT REFERENCES users(id),
    category_id                INT NOT NULL REFERENCES categories(id),
    priority_code              VARCHAR(20) NOT NULL REFERENCES priorities(code),
    status_code                VARCHAR(30) NOT NULL REFERENCES ticket_statuses(code),
    source                     VARCHAR(10) NOT NULL DEFAULT 'web'
                               CHECK (source IN ('web', 'email')),
    resolution                 TEXT,
    resolved_at                TIMESTAMPTZ,
    close_requested_at         TIMESTAMPTZ,
    closed_at                  TIMESTAMPTZ,
    closed_by_id               INT REFERENCES users(id),
    close_reason               VARCHAR(30)
                               CHECK (close_reason IN ('zglaszajacy', 'prosba_zglaszajacego', 'brak_aktywnosci')),
    last_reporter_activity_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at                 TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at                 TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_tickets_status   ON tickets(status_code);
CREATE INDEX ix_tickets_reporter ON tickets(reporter_id);
CREATE INDEX ix_tickets_assignee ON tickets(assignee_id);

-- Obserwatorzy – wyłącznie prawo odczytu udostępnionego zgłoszenia.
CREATE TABLE ticket_observers (
    ticket_id    INT NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
    user_id      INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    added_by_id  INT NOT NULL REFERENCES users(id),
    added_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (ticket_id, user_id)
);
CREATE INDEX ix_ticket_observers_user ON ticket_observers(user_id);

-- Komentarze / odpowiedzi. is_internal = notatka widoczna tylko dla działu IT.
CREATE TABLE comments (
    id           SERIAL PRIMARY KEY,
    ticket_id    INT NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
    author_id    INT NOT NULL REFERENCES users(id),
    body         TEXT NOT NULL,
    is_internal  BOOLEAN NOT NULL DEFAULT FALSE,
    source       VARCHAR(10) NOT NULL DEFAULT 'web' CHECK (source IN ('web', 'email')),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_comments_ticket ON comments(ticket_id);

-- Historia zmian (statusy, przydziały, priorytety, obserwatorzy...).
CREATE TABLE ticket_events (
    id          SERIAL PRIMARY KEY,
    ticket_id   INT NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
    actor_id    INT REFERENCES users(id),
    event_type  VARCHAR(40) NOT NULL,
    old_value   TEXT,
    new_value   TEXT,
    note        TEXT,
    is_internal BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_ticket_events_ticket ON ticket_events(ticket_id);

-- Wiadomości odebrane na helpdesk@firma.pl (z Mailpit), aby nie
-- przetwarzać tej samej wiadomości dwukrotnie.
CREATE TABLE inbound_emails (
    id            SERIAL PRIMARY KEY,
    mailpit_id    VARCHAR(100) NOT NULL UNIQUE,
    message_id    VARCHAR(300),
    from_email    VARCHAR(255),
    subject       VARCHAR(500),
    ticket_id     INT REFERENCES tickets(id) ON DELETE SET NULL,
    result        VARCHAR(30) NOT NULL,
    processed_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
