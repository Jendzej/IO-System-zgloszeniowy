-- =====================================================================
-- Dane startowe (słowniki): role, statusy, priorytety, kategorie
-- =====================================================================

INSERT INTO roles (code, label) VALUES
    ('zglaszajacy', 'Zgłaszający'),
    ('wsparcie',    'Pracownik wsparcia'),
    ('koordynator', 'Koordynator wsparcia');

-- Kody statusów są stałe (używa ich logika aplikacji),
-- etykiety i opisy można zmieniać.
INSERT INTO ticket_statuses (code, label, description, sort_order, is_final, color) VALUES
    ('new',         'Nowe',                      'Zgłoszenie zarejestrowane, oczekuje na przydzielenie przez koordynatora.', 10, FALSE, '#2563eb'),
    ('assigned',    'Przydzielone',              'Koordynator przydzielił zgłoszenie pracownikowi wsparcia.',               20, FALSE, '#7c3aed'),
    ('in_progress', 'W realizacji',              'Pracownik wsparcia pracuje nad zgłoszeniem.',                              30, FALSE, '#d97706'),
    ('waiting',     'Oczekuje na zgłaszającego', 'Pracownik wsparcia poprosił zgłaszającego o uzupełnienie informacji.',     40, FALSE, '#db2777'),
    ('resolved',    'Rozwiązane',                'Problem rozwiązany, rozwiązanie zapisane. Oczekuje na zamknięcie.',        50, FALSE, '#16a34a'),
    ('closed',      'Zamknięte',                 'Zgłoszenie zamknięte.',                                                    60, TRUE,  '#475569');

INSERT INTO priorities (code, label, sort_order, response_time_hours, resolution_time_hours, color) VALUES
    ('low',      'Niski',     10, 16, 80, '#64748b'),
    ('normal',   'Normalny',  20,  8, 24, '#2563eb'),
    ('high',     'Wysoki',    30,  2,  8, '#d97706'),
    ('critical', 'Krytyczny', 40,  1,  4, '#dc2626');

-- ---------------------------------------------------------------------
-- Kategorie (dopasowane do firmy 150–300 osób z własnym działem IT)
-- ---------------------------------------------------------------------
INSERT INTO categories (id, parent_id, name, description, default_priority_code, sort_order) VALUES
    (1, NULL, 'Sprzęt komputerowy',      'Komputery, peryferia, drukarki, telefony służbowe', 'normal', 10),
    (2, NULL, 'Oprogramowanie',          'Systemy operacyjne, aplikacje biurowe i biznesowe', 'normal', 20),
    (3, NULL, 'Konta i uprawnienia',     'Dostępy, hasła, konta nowych i odchodzących pracowników', 'normal', 30),
    (4, NULL, 'Sieć i internet',         'Połączenie sieciowe, Wi-Fi, VPN', 'high', 40),
    (5, NULL, 'Poczta i komunikacja',    'E-mail, kalendarz, Teams, telefonia', 'normal', 50),
    (6, NULL, 'Bezpieczeństwo',          'Incydenty bezpieczeństwa, phishing, złośliwe oprogramowanie', 'high', 60),
    (7, NULL, 'Pliki i dane',            'Dyski sieciowe, OneDrive/SharePoint, kopie zapasowe', 'normal', 70),
    (8, NULL, 'Inne',                    'Pytania, konsultacje i sprawy nieujęte w innych kategoriach', 'low', 80);

-- jawne id kategorii głównych nie przesuwają sekwencji – ustawiamy ją ręcznie
SELECT setval('categories_id_seq', 8);

INSERT INTO categories (parent_id, name, description, default_priority_code, sort_order) VALUES
    -- Sprzęt komputerowy
    (1, 'Komputer / laptop',                 'Awaria, wolne działanie, uszkodzenie komputera', 'normal', 10),
    (1, 'Monitor i akcesoria',               'Monitor, klawiatura, mysz, stacja dokująca, słuchawki', 'low', 20),
    (1, 'Drukarki i skanery',                'Drukowanie, skanowanie, toner, zacięcia papieru', 'normal', 30),
    (1, 'Telefon komórkowy służbowy',        'Smartfon służbowy, karta SIM', 'normal', 40),
    (1, 'Zamówienie nowego sprzętu',         'Wniosek o nowy lub dodatkowy sprzęt', 'low', 50),
    -- Oprogramowanie
    (2, 'System operacyjny',                 'Windows/macOS, aktualizacje, błędy systemu', 'normal', 10),
    (2, 'Pakiet biurowy (Microsoft 365)',    'Word, Excel, PowerPoint, Outlook – działanie aplikacji', 'normal', 20),
    (2, 'Instalacja oprogramowania',         'Prośba o instalację lub aktualizację programu', 'low', 30),
    (2, 'System ERP',                        'Księgowość, magazyn, fakturowanie', 'high', 40),
    (2, 'System CRM',                        'Obsługa klientów i sprzedaży', 'normal', 50),
    (2, 'Inne aplikacje',                    'Pozostałe programy', 'normal', 60),
    -- Konta i uprawnienia
    (3, 'Reset hasła / blokada konta',       'Zapomniane hasło, zablokowane konto', 'high', 10),
    (3, 'Nowy pracownik (onboarding)',       'Utworzenie kont, sprzętu i dostępów dla nowej osoby', 'normal', 20),
    (3, 'Odejście pracownika (offboarding)', 'Blokada kont, zwrot sprzętu', 'normal', 30),
    (3, 'Dostęp do zasobów i systemów',      'Uprawnienia do folderów, aplikacji, grup', 'normal', 40),
    (3, 'Uwierzytelnianie wieloskładnikowe (MFA)', 'Nowy telefon, problemy z aplikacją uwierzytelniającą', 'high', 50),
    -- Sieć i internet
    (4, 'Brak dostępu do internetu',         'Brak połączenia przewodowego', 'high', 10),
    (4, 'Wi-Fi',                             'Sieć bezprzewodowa w biurze', 'normal', 20),
    (4, 'VPN / praca zdalna',                'Połączenie z siecią firmową spoza biura', 'high', 30),
    (4, 'Wolne działanie sieci',             'Niska przepustowość, przerwy w połączeniu', 'normal', 40),
    -- Poczta i komunikacja
    (5, 'Poczta e-mail',                     'Wysyłanie i odbieranie poczty, skrzynki współdzielone', 'normal', 10),
    (5, 'Kalendarz i sale konferencyjne',    'Spotkania, rezerwacje sal', 'low', 20),
    (5, 'Teams / wideokonferencje',          'Spotkania online, czat, kamera, mikrofon', 'normal', 30),
    (5, 'Telefonia stacjonarna (VoIP)',      'Telefony biurkowe, centrala', 'normal', 40),
    -- Bezpieczeństwo
    (6, 'Podejrzana wiadomość / phishing',   'Zgłoszenie podejrzanego e-maila lub linku', 'high', 10),
    (6, 'Wirus / złośliwe oprogramowanie',   'Podejrzenie infekcji komputera', 'critical', 20),
    (6, 'Utrata lub kradzież sprzętu',       'Zgubiony lub skradziony laptop/telefon', 'critical', 30),
    (6, 'Wyciek lub naruszenie danych',      'Podejrzenie nieuprawnionego dostępu do danych', 'critical', 40),
    -- Pliki i dane
    (7, 'Dyski sieciowe i udziały',          'Dostęp do folderów współdzielonych', 'normal', 10),
    (7, 'OneDrive / SharePoint',             'Synchronizacja, udostępnianie plików', 'normal', 20),
    (7, 'Odzyskiwanie danych / kopie zapasowe', 'Przywrócenie usuniętych plików', 'high', 30),
    -- Inne
    (8, 'Pytanie / konsultacja',             'Pytanie do działu IT', 'low', 10),
    (8, 'Inne',                              'Sprawy nieujęte w innych kategoriach', 'low', 20);

SELECT setval('categories_id_seq', (SELECT MAX(id) FROM categories));
