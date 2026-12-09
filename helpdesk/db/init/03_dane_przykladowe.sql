-- =====================================================================
-- Dane przykładowe: użytkownicy we wszystkich rolach i zgłoszenia
-- w różnych statusach (daty względne wobec chwili inicjalizacji bazy).
-- =====================================================================

-- ---------------------------------------------------------------------
-- Użytkownicy (logowanie kodem/linkiem z e-maila – brak haseł)
-- ---------------------------------------------------------------------
INSERT INTO users (id, email, full_name, department, job_title, role_code) VALUES
    -- Dział IT: koordynator + 4 pracowników wsparcia
    (1,  'marek.kowalczyk@firma.pl',     'Marek Kowalczyk',     'Dział IT',     'Koordynator wsparcia IT', 'koordynator'),
    (2,  'piotr.zielinski@firma.pl',     'Piotr Zieliński',     'Dział IT',     'Specjalista ds. wsparcia IT', 'wsparcie'),
    (3,  'agnieszka.wojcik@firma.pl',    'Agnieszka Wójcik',    'Dział IT',     'Specjalista ds. wsparcia IT', 'wsparcie'),
    (4,  'tomasz.kaminski@firma.pl',     'Tomasz Kamiński',     'Dział IT',     'Specjalista ds. wsparcia IT', 'wsparcie'),
    (5,  'ewa.lewandowska@firma.pl',     'Ewa Lewandowska',     'Dział IT',     'Specjalista ds. wsparcia IT', 'wsparcie'),
    -- Zgłaszający
    (6,  'jan.kowalski@firma.pl',        'Jan Kowalski',        'Księgowość',   'Księgowy', 'zglaszajacy'),
    (7,  'anna.nowak@firma.pl',          'Anna Nowak',          'Sprzedaż',     'Przedstawiciel handlowy', 'zglaszajacy'),
    (8,  'michal.wisniewski@firma.pl',   'Michał Wiśniewski',   'Logistyka',    'Magazynier', 'zglaszajacy'),
    (9,  'magdalena.dabrowska@firma.pl', 'Magdalena Dąbrowska', 'Kadry i płace', 'Specjalista ds. kadr', 'zglaszajacy'),
    -- Przełożeni – w danych przykładowych występują jako OBSERWATORZY zgłoszeń
    (10, 'barbara.mazur@firma.pl',       'Barbara Mazur',       'Księgowość',   'Kierownik działu księgowości', 'zglaszajacy'),
    (11, 'krzysztof.szymanski@firma.pl', 'Krzysztof Szymański', 'Sprzedaż',     'Dyrektor sprzedaży', 'zglaszajacy');

SELECT setval('users_id_seq', 11);

-- Pomocnicza funkcja: id podkategorii po nazwie
CREATE FUNCTION pg_temp.sub(n TEXT) RETURNS INT AS $$
    SELECT id FROM categories WHERE parent_id IS NOT NULL AND name = n
$$ LANGUAGE sql;

-- ---------------------------------------------------------------------
-- Zgłoszenia
-- ---------------------------------------------------------------------
INSERT INTO tickets (id, title, description, reporter_id, assignee_id, category_id, priority_code, status_code, source,
                     resolution, resolved_at, close_requested_at, closed_at, closed_by_id, close_reason,
                     last_reporter_activity_at, created_at, updated_at) VALUES
-- 1. NOWE – nieprzydzielone (do przydzielenia przez koordynatora)
(1, 'Drukarka na 2. piętrze nie drukuje',
    'Od rana drukarka HP w pokoju 214 nie drukuje. Zadania wiszą w kolejce, na wyświetlaczu komunikat "Błąd 49.4C02". Restart nie pomógł.',
    6, NULL, pg_temp.sub('Drukarki i skanery'), 'normal', 'new', 'web',
    NULL, NULL, NULL, NULL, NULL, NULL,
    now() - interval '2 hours', now() - interval '2 hours', now() - interval '2 hours'),

-- 2. NOWE – utworzone z e-maila wysłanego na helpdesk@firma.pl
(2, 'Nie mogę zalogować się do CRM',
    E'Dzień dobry, od wczoraj przy logowaniu do CRM dostaję komunikat "Nieprawidłowa licencja użytkownika". Mam dziś spotkania z klientami i potrzebuję dostępu do ofert.\n\nAnna Nowak',
    7, NULL, pg_temp.sub('System CRM'), 'normal', 'new', 'email',
    NULL, NULL, NULL, NULL, NULL, NULL,
    now() - interval '35 minutes', now() - interval '35 minutes', now() - interval '35 minutes'),

-- 3. PRZYDZIELONE
(3, 'Wymiana uszkodzonej stacji dokującej',
    'Stacja dokująca przestała ładować laptopa i nie wykrywa drugiego monitora. Proszę o wymianę.',
    8, 2, pg_temp.sub('Monitor i akcesoria'), 'low', 'assigned', 'web',
    NULL, NULL, NULL, NULL, NULL, NULL,
    now() - interval '1 day', now() - interval '1 day', now() - interval '20 hours'),

-- 4. W REALIZACJI – z obserwatorem (kierownik księgowości)
(4, 'Błąd przy księgowaniu faktur w systemie ERP',
    'Podczas księgowania faktur zakupowych pojawia się błąd "Okres obrachunkowy zamknięty", mimo że okres grudniowy jest otwarty. Dotyczy to całego zespołu księgowości – blokuje zamknięcie miesiąca.',
    6, 3, pg_temp.sub('System ERP'), 'high', 'in_progress', 'web',
    NULL, NULL, NULL, NULL, NULL, NULL,
    now() - interval '1 day 2 hours', now() - interval '2 days', now() - interval '1 day'),

-- 5. OCZEKUJE NA ZGŁASZAJĄCEGO – z obserwatorem (dyrektor sprzedaży)
(5, 'VPN rozłącza się co kilka minut',
    'Pracując zdalnie z domu tracę połączenie VPN co 5–10 minut. Muszę się ciągle logować od nowa.',
    7, 4, pg_temp.sub('VPN / praca zdalna'), 'high', 'waiting', 'web',
    NULL, NULL, NULL, NULL, NULL, NULL,
    now() - interval '3 days', now() - interval '3 days', now() - interval '2 days'),

-- 6. ROZWIĄZANE niedawno – zgłaszający może zamknąć; pracownik wsparcia jeszcze NIE
--    (brak prośby, nie minął okres braku aktywności)
(6, 'Konto dla nowej pracownicy działu kadr',
    'Od poniedziałku dołącza do nas Katarzyna Pawlak (specjalista ds. płac). Proszę o konto, skrzynkę e-mail, dostęp do systemu kadrowo-płacowego i laptop.',
    9, 5, pg_temp.sub('Nowy pracownik (onboarding)'), 'normal', 'resolved', 'web',
    'Utworzono konto k.pawlak, skrzynkę e-mail, nadano uprawnienia do modułu płac w ERP. Laptop przygotowany – do odbioru w pokoju 105 (Dział IT).',
    now() - interval '1 day', NULL, NULL, NULL, NULL,
    now() - interval '4 days', now() - interval '5 days', now() - interval '1 day'),

-- 7. ROZWIĄZANE dawno, zgłaszający nieaktywny – pracownik wsparcia może zamknąć BEZ potwierdzenia
(7, 'Excel zawiesza się przy otwieraniu dużych plików',
    'Przy otwieraniu raportu stanów magazynowych (ok. 40 MB) Excel przestaje odpowiadać.',
    8, 2, pg_temp.sub('Pakiet biurowy (Microsoft 365)'), 'normal', 'resolved', 'web',
    'Zainstalowano 64-bitową wersję Microsoft 365 i zwiększono pamięć RAM do 16 GB. Plik otwiera się w ok. 10 s.',
    now() - interval '9 days', NULL, NULL, NULL, NULL,
    now() - interval '12 days', now() - interval '14 days', now() - interval '9 days'),

-- 8. ROZWIĄZANE + prośba zgłaszającego o zamknięcie – pracownik wsparcia może zamknąć
(8, 'Brak dźwięku w Teams podczas spotkań',
    'Na spotkaniach w Teams nie słyszę rozmówców, choć w innych aplikacjach dźwięk działa.',
    7, 3, pg_temp.sub('Teams / wideokonferencje'), 'normal', 'resolved', 'web',
    'Zaktualizowano sterownik karty dźwiękowej i ustawiono słuchawki jako domyślne urządzenie w Teams.',
    now() - interval '2 days', now() - interval '1 day', NULL, NULL, NULL,
    now() - interval '1 day', now() - interval '4 days', now() - interval '1 day'),

-- 9. ZAMKNIĘTE przez zgłaszającego
(9, 'Zablokowane konto po urlopie',
    'Po powrocie z urlopu nie mogę zalogować się do komputera – konto zablokowane.',
    6, 2, pg_temp.sub('Reset hasła / blokada konta'), 'high', 'closed', 'web',
    'Odblokowano konto w Active Directory i wymuszono zmianę hasła przy logowaniu.',
    now() - interval '6 days', NULL, now() - interval '5 days', 6, 'zglaszajacy',
    now() - interval '5 days', now() - interval '7 days', now() - interval '5 days'),

-- 10. ZAMKNIĘTE przez pracownika wsparcia z powodu braku aktywności zgłaszającego
(10, 'Podejrzany e-mail z fakturą do zapłaty',
    'Dostałam e-mail od nieznanego nadawcy z załącznikiem "faktura_pilne.zip". Nie otwierałam załącznika.',
    9, 4, pg_temp.sub('Podejrzana wiadomość / phishing'), 'high', 'closed', 'web',
    'Wiadomość potwierdzona jako phishing. Nadawca zablokowany na bramce pocztowej, wiadomość usunięta ze wszystkich skrzynek.',
    now() - interval '12 days', NULL, now() - interval '2 days', 4, 'brak_aktywnosci',
    now() - interval '13 days', now() - interval '13 days', now() - interval '2 days'),

-- 11. W REALIZACJI – krytyczne
(11, 'Podejrzenie wirusa na komputerze w magazynie',
    'Komputer przy stanowisku wydań wyświetla okienka z reklamami, a pliki na pulpicie mają dziwne rozszerzenia.',
    8, 4, pg_temp.sub('Wirus / złośliwe oprogramowanie'), 'critical', 'in_progress', 'web',
    NULL, NULL, NULL, NULL, NULL, NULL,
    now() - interval '3 hours', now() - interval '3 hours', now() - interval '2 hours');

SELECT setval('tickets_id_seq', 11);

-- ---------------------------------------------------------------------
-- Obserwatorzy
-- ---------------------------------------------------------------------
INSERT INTO ticket_observers (ticket_id, user_id, added_by_id, added_at) VALUES
    (4, 10, 6, now() - interval '2 days'),     -- Barbara Mazur obserwuje zgłoszenie Jana Kowalskiego (ERP)
    (9, 10, 6, now() - interval '7 days'),     -- ...oraz zamknięte zgłoszenie o blokadzie konta
    (5, 11, 7, now() - interval '3 days'),     -- Krzysztof Szymański obserwuje zgłoszenie Anny Nowak (VPN)
    (8, 11, 7, now() - interval '4 days');     -- ...oraz zgłoszenie o Teams

-- ---------------------------------------------------------------------
-- Komentarze
-- ---------------------------------------------------------------------
INSERT INTO comments (ticket_id, author_id, body, is_internal, created_at) VALUES
    (3, 2, 'Mamy na stanie zapasową stację. Przyniosę ją jutro rano.', FALSE, now() - interval '20 hours'),

    (4, 3, 'Sprawdzam konfigurację okresów obrachunkowych. Czy błąd występuje dla wszystkich rejestrów VAT, czy tylko dla zakupów krajowych?', FALSE, now() - interval '1 day 6 hours'),
    (4, 6, 'Dla wszystkich rejestrów zakupowych. Sprzedaż księguje się poprawnie.', FALSE, now() - interval '1 day 2 hours'),
    (4, 3, 'Prawdopodobnie błędna data blokady w module FK po ostatniej aktualizacji. Kontakt z dostawcą ERP – zgłoszenie serwisowe SR-88213.', TRUE, now() - interval '1 day'),

    (5, 4, 'Proszę podać model routera domowego i wersję klienta VPN (Pomoc → O programie). Czy problem występuje też przy połączeniu przez hotspot z telefonu?', FALSE, now() - interval '2 days'),

    (6, 5, 'Konto i sprzęt przygotowane. Szczegóły w rozwiązaniu.', FALSE, now() - interval '1 day'),

    (7, 2, 'Po zmianach proszę sprawdzić działanie i dać znać, czy można zamknąć zgłoszenie.', FALSE, now() - interval '9 days'),

    (8, 3, 'Proszę sprawdzić na najbliższym spotkaniu.', FALSE, now() - interval '2 days'),
    (8, 7, 'Działa, dziękuję! Można zamknąć.', FALSE, now() - interval '1 day'),

    (9, 6, 'Dziękuję, wszystko działa.', FALSE, now() - interval '5 days'),

    (11, 4, 'Komputer odłączony od sieci. Uruchamiam skanowanie offline.', FALSE, now() - interval '2 hours'),
    (11, 1, 'Sprawdźcie, czy inne stanowiska w magazynie nie mają podobnych objawów.', TRUE, now() - interval '2 hours');

-- ---------------------------------------------------------------------
-- Historia zmian
-- ---------------------------------------------------------------------
INSERT INTO ticket_events (ticket_id, actor_id, event_type, old_value, new_value, note, created_at) VALUES
    (1, 6, 'created', NULL, 'new', NULL, now() - interval '2 hours'),
    (2, 7, 'created', NULL, 'new', 'Utworzone z wiadomości e-mail', now() - interval '35 minutes'),

    (3, 8, 'created',  NULL, 'new', NULL, now() - interval '1 day'),
    (3, 1, 'assigned', NULL, 'Piotr Zieliński', NULL, now() - interval '22 hours'),
    (3, 1, 'priority', 'normal', 'low', NULL, now() - interval '22 hours'),
    (3, 1, 'status',   'new', 'assigned', NULL, now() - interval '22 hours'),

    (4, 6, 'created',  NULL, 'new', NULL, now() - interval '2 days'),
    (4, 6, 'observer_added', NULL, 'Barbara Mazur', NULL, now() - interval '2 days'),
    (4, 1, 'assigned', NULL, 'Agnieszka Wójcik', NULL, now() - interval '1 day 23 hours'),
    (4, 1, 'status',   'new', 'assigned', NULL, now() - interval '1 day 23 hours'),
    (4, 3, 'status',   'assigned', 'in_progress', NULL, now() - interval '1 day 8 hours'),

    (5, 7, 'created',  NULL, 'new', NULL, now() - interval '3 days'),
    (5, 7, 'observer_added', NULL, 'Krzysztof Szymański', NULL, now() - interval '3 days'),
    (5, 1, 'assigned', NULL, 'Tomasz Kamiński', NULL, now() - interval '2 days 22 hours'),
    (5, 1, 'priority', 'normal', 'high', NULL, now() - interval '2 days 22 hours'),
    (5, 1, 'status',   'new', 'assigned', NULL, now() - interval '2 days 22 hours'),
    (5, 4, 'status',   'assigned', 'in_progress', NULL, now() - interval '2 days 5 hours'),
    (5, 4, 'status',   'in_progress', 'waiting', NULL, now() - interval '2 days'),

    (6, 9, 'created',  NULL, 'new', NULL, now() - interval '5 days'),
    (6, 1, 'assigned', NULL, 'Ewa Lewandowska', NULL, now() - interval '5 days'),
    (6, 1, 'status',   'new', 'assigned', NULL, now() - interval '5 days'),
    (6, 5, 'status',   'assigned', 'in_progress', NULL, now() - interval '4 days'),
    (6, 5, 'status',   'in_progress', 'resolved', NULL, now() - interval '1 day'),

    (7, 8, 'created',  NULL, 'new', NULL, now() - interval '14 days'),
    (7, 1, 'assigned', NULL, 'Piotr Zieliński', NULL, now() - interval '14 days'),
    (7, 1, 'status',   'new', 'assigned', NULL, now() - interval '14 days'),
    (7, 2, 'status',   'assigned', 'in_progress', NULL, now() - interval '13 days'),
    (7, 2, 'status',   'in_progress', 'resolved', NULL, now() - interval '9 days'),

    (8, 7, 'created',  NULL, 'new', NULL, now() - interval '4 days'),
    (8, 7, 'observer_added', NULL, 'Krzysztof Szymański', NULL, now() - interval '4 days'),
    (8, 1, 'assigned', NULL, 'Agnieszka Wójcik', NULL, now() - interval '4 days'),
    (8, 1, 'status',   'new', 'assigned', NULL, now() - interval '4 days'),
    (8, 3, 'status',   'assigned', 'in_progress', NULL, now() - interval '3 days'),
    (8, 3, 'status',   'in_progress', 'resolved', NULL, now() - interval '2 days'),
    (8, 7, 'close_requested', NULL, NULL, NULL, now() - interval '1 day'),

    (9, 6, 'created',  NULL, 'new', NULL, now() - interval '7 days'),
    (9, 6, 'observer_added', NULL, 'Barbara Mazur', NULL, now() - interval '7 days'),
    (9, 1, 'assigned', NULL, 'Piotr Zieliński', NULL, now() - interval '7 days'),
    (9, 1, 'priority', 'normal', 'high', NULL, now() - interval '7 days'),
    (9, 1, 'status',   'new', 'assigned', NULL, now() - interval '7 days'),
    (9, 2, 'status',   'assigned', 'resolved', NULL, now() - interval '6 days'),
    (9, 6, 'status',   'resolved', 'closed', 'Zamknięte przez zgłaszającego', now() - interval '5 days'),

    (10, 9, 'created',  NULL, 'new', NULL, now() - interval '13 days'),
    (10, 1, 'assigned', NULL, 'Tomasz Kamiński', NULL, now() - interval '13 days'),
    (10, 1, 'priority', 'normal', 'high', NULL, now() - interval '13 days'),
    (10, 1, 'status',   'new', 'assigned', NULL, now() - interval '13 days'),
    (10, 4, 'status',   'assigned', 'resolved', NULL, now() - interval '12 days'),
    (10, 4, 'status',   'resolved', 'closed', 'Zamknięte bez potwierdzenia – brak aktywności zgłaszającego', now() - interval '2 days'),

    (11, 8, 'created',  NULL, 'new', NULL, now() - interval '3 hours'),
    (11, 1, 'assigned', NULL, 'Tomasz Kamiński', NULL, now() - interval '170 minutes'),
    (11, 1, 'priority', 'high', 'critical', NULL, now() - interval '170 minutes'),
    (11, 1, 'status',   'new', 'assigned', NULL, now() - interval '170 minutes'),
    (11, 4, 'status',   'assigned', 'in_progress', NULL, now() - interval '2 hours');
