# Przypadki użycia – System zgłoszeń IT

---

**UC1: Logowanie do systemu**

**Atrybuty**:

- **Główny aktor**: Użytkownik (Zgłaszający, Pracownik wsparcia, Koordynator wsparcia, Obserwator)
- **Priorytet**: Wysoki
- **Źródło**: Kierownik działu IT

**Główny scenariusz**:

1. Użytkownik pragnie zalogować się do systemu.
2. Użytkownik podaje swój służbowy adres e-mail.
3. System generuje jednorazowy kod i link logowania i wysyła je na podany adres e-mail.
4. Użytkownik wpisuje otrzymany kod.
5. System weryfikuje kod, rozpoczyna sesję i wyświetla listę zgłoszeń dostępnych dla użytkownika.

**Rozszerzenia**:

3.A. Podany adres nie należy do aktywnego użytkownika
3.A.1. System wyświetla ten sam ogólny komunikat co przy poprawnym adresie i nie wysyła wiadomości (nie ujawnia, czy konto istnieje).

4.A. Użytkownik klika link logowania zamiast wpisywać kod
4.A.1. System weryfikuje link (przejście do 5.).

5.A. Kod jest nieprawidłowy lub wygasł
5.A.1. System informuje o błędnym lub wygasłym kodzie i prosi o ponowne wpisanie kodu (powrót do 4.).

5.B. Przekroczono dopuszczalną liczbę prób
5.B.1. System unieważnia kod i prosi o wygenerowanie nowego (powrót do 2.).

---

**UC2: Tworzenie zgłoszenia przez formularz**

**Atrybuty**:

- **Główny aktor**: Zgłaszający
- **Priorytet**: Wysoki
- **Źródło**: Jędrzej Runowicz

**Główny scenariusz**:

1. Zgłaszający pragnie zgłosić problem informatyczny.
2. Zgłaszający wpisuje tytuł i opis problemu oraz wybiera kategorię.
3. System nadaje zgłoszeniu numer, ustala domyślny priorytet na podstawie kategorii, nadaje status „Nowe” i zapisuje zgłoszenie.
4. System wysyła zgłaszającemu potwierdzenie przyjęcia, a koordynatorom wsparcia powiadomienie o nowym zgłoszeniu.

**Rozszerzenia**:

3.A. Zgłaszający nie wypełnił tytułu lub opisu
3.A.1. System wskazuje brakujące pola i prosi o ich uzupełnienie (powrót do 2.).

3.B. Wybrana kategoria nie istnieje lub jest nieaktywna
3.B.1. System informuje o błędnej kategorii i prosi o wybranie innej (powrót do 2.).

---

**UC3: Tworzenie zgłoszenia przez e-mail**

**Atrybuty**:

- **Główny aktor**: Zgłaszający
- **Priorytet**: Średni
- **Źródło**: Pracownicy działów biznesowych

**Główny scenariusz**:

1. Zgłaszający pragnie zgłosić problem bez logowania do systemu.
2. Zgłaszający wysyła wiadomość e-mail na adres helpdesku; temat wiadomości staje się tytułem, treść – opisem.
3. System odbiera wiadomość, rozpoznaje nadawcę i tworzy zgłoszenie w kategorii domyślnej ze statusem „Nowe”.
4. System wysyła zgłaszającemu potwierdzenie z numerem zgłoszenia, a koordynatorom powiadomienie o nowym zgłoszeniu.

**Rozszerzenia**:

3.A. Nadawca nie jest zarejestrowanym pracownikiem firmy
3.A.1. System nie tworzy zgłoszenia i odsyła informację o odrzuceniu wiadomości.

3.B. Temat wiadomości zawiera numer istniejącego zgłoszenia (np. [ZG-12])
3.B.1. System dodaje treść wiadomości jako komentarz do tego zgłoszenia (zob. UC5).

3.C. Wiadomość została już wcześniej przetworzona
3.C.1. System pomija wiadomość.

---

**UC4: Przeglądanie listy zgłoszeń**

**Atrybuty**:

- **Główny aktor**: Użytkownik
- **Priorytet**: Wysoki
- **Źródło**: Koordynator wsparcia

**Główny scenariusz**:

1. Użytkownik pragnie przejrzeć zgłoszenia.
2. System wyświetla listę zgłoszeń, do których użytkownik ma dostęp (zgłaszający – własne i obserwowane, pracownik wsparcia – przydzielone, koordynator – wszystkie).
3. Użytkownik filtruje listę (np. po statusie, priorytecie, kategorii) lub wyszukuje frazę.
4. System wyświetla przefiltrowaną listę.
5. Użytkownik wybiera zgłoszenie.
6. System wyświetla szczegóły zgłoszenia: opis, komentarze i historię zmian.

**Rozszerzenia**:

4.A. Żadne zgłoszenie nie spełnia kryteriów
4.A.1. System informuje o braku wyników i proponuje zmianę filtrów (powrót do 3.).

6.A. Użytkownik próbuje otworzyć zgłoszenie, do którego nie ma dostępu (np. przez adres URL)
6.A.1. System informuje, że zgłoszenie nie istnieje lub brak do niego dostępu.

---

**UC5: Dodawanie komentarza do zgłoszenia**

**Atrybuty**:

- **Główny aktor**: Zgłaszający
- **Priorytet**: Wysoki
- **Źródło**: Kierownik działu IT

**Główny scenariusz**:

1. Zgłaszający pragnie uzupełnić informacje w zgłoszeniu.
2. Zgłaszający wpisuje treść komentarza.
3. System zapisuje komentarz w zgłoszeniu i odnotowuje aktywność zgłaszającego.
4. System powiadamia e-mailem przydzielonego pracownika wsparcia i obserwatorów.

**Rozszerzenia**:

3.A. Treść komentarza jest pusta
3.A.1. System prosi o wpisanie treści (powrót do 2.).

3.B. Zgłoszenie jest zamknięte
3.B.1. System blokuje dodanie komentarza i informuje o zamknięciu zgłoszenia.

3.C. Zgłoszenie ma status „Oczekuje na zgłaszającego”
3.C.1. System zapisuje komentarz i przywraca status „W realizacji” (przejście do 4.).

---

**UC6: Przydzielanie zgłoszenia pracownikowi wsparcia**

**Atrybuty**:

- **Główny aktor**: Koordynator wsparcia
- **Priorytet**: Wysoki
- **Źródło**: Jędrzej Runowicz

**Główny scenariusz**:

1. Koordynator pragnie przekazać zgłoszenie do realizacji.
2. Koordynator otwiera zgłoszenie i wybiera pracownika wsparcia z listy.
3. System przypisuje zgłoszenie pracownikowi, zmienia status na „Przydzielone” i zapisuje zdarzenie w historii.
4. System powiadamia e-mailem pracownika wsparcia i zgłaszającego.

**Rozszerzenia**:

3.A. Wybrana osoba nie jest aktywnym pracownikiem wsparcia
3.A.1. System informuje o błędzie i prosi o wybranie innej osoby (powrót do 2.).

3.B. Zgłoszenie jest zamknięte
3.B.1. System blokuje przydzielenie i informuje o zamknięciu zgłoszenia.

3.C. Zgłoszenie było już przydzielone innemu pracownikowi
3.C.1. System zmienia osobę przydzieloną bez zmiany statusu i powiadamia obu pracowników (przejście do 4.).

---

**UC7: Zmiana priorytetu zgłoszenia**

**Atrybuty**:

- **Główny aktor**: Koordynator wsparcia
- **Priorytet**: Średni
- **Źródło**: Koordynator wsparcia

**Główny scenariusz**:

1. Koordynator pragnie zmienić priorytet zgłoszenia.
2. Koordynator wybiera nowy priorytet.
3. System zapisuje priorytet, przelicza oczekiwany czas reakcji i rozwiązania oraz zapisuje zdarzenie w historii.
4. System powiadamia przydzielonego pracownika wsparcia.

**Rozszerzenia**:

3.A. Wybrany priorytet jest taki sam jak obecny
3.A.1. System nie wprowadza zmian.

3.B. Zgłoszenie jest zamknięte
3.B.1. System blokuje zmianę i informuje o zamknięciu zgłoszenia.

---

**UC8: Zmiana kategorii zgłoszenia**

**Atrybuty**:

- **Główny aktor**: Koordynator wsparcia
- **Priorytet**: Niski
- **Źródło**: Koordynator wsparcia

**Główny scenariusz**:

1. Koordynator stwierdza, że zgłoszenie zostało źle skategoryzowane.
2. Koordynator wybiera właściwą kategorię.
3. System zapisuje nową kategorię i odnotowuje zmianę w historii zgłoszenia.

**Rozszerzenia**:

3.A. Wybrana kategoria jest nieaktywna
3.A.1. System informuje o błędzie i prosi o wybranie innej kategorii (powrót do 2.).

3.B. Zgłoszenie jest zamknięte
3.B.1. System blokuje zmianę i informuje o zamknięciu zgłoszenia.

---

**UC9: Aktualizacja statusu zgłoszenia**

**Atrybuty**:

- **Główny aktor**: Pracownik wsparcia
- **Priorytet**: Wysoki
- **Źródło**: Pracownicy działu IT

**Główny scenariusz**:

1. Pracownik wsparcia rozpoczyna pracę nad przydzielonym zgłoszeniem.
2. Pracownik wsparcia wybiera nowy status spośród dozwolonych (np. „W realizacji”).
3. System zmienia status, zapisuje zdarzenie w historii i powiadamia zgłaszającego oraz obserwatorów.

**Rozszerzenia**:

2.A. Pracownik potrzebuje dodatkowych informacji od zgłaszającego
2.A.1. Pracownik wybiera status „Oczekuje na zgłaszającego” i wpisuje pytanie.
2.A.2. System zapisuje pytanie jako komentarz i zmienia status (przejście do 3.).

3.A. Wybrane przejście statusu jest niedozwolone (np. z „Przydzielone” na „Nowe”)
3.A.1. System odrzuca zmianę i informuje o dozwolonych statusach (powrót do 2.).

3.B. Pracownik nie jest przydzielony do zgłoszenia
3.B.1. System blokuje zmianę statusu.

---

**UC10: Dodawanie notatki wewnętrznej**

**Atrybuty**:

- **Główny aktor**: Pracownik wsparcia
- **Priorytet**: Średni
- **Źródło**: Pracownicy działu IT

**Główny scenariusz**:

1. Pracownik wsparcia pragnie zapisać informację przeznaczoną wyłącznie dla działu IT.
2. Pracownik wpisuje treść i zaznacza opcję „notatka wewnętrzna”.
3. System zapisuje notatkę widoczną tylko dla pracowników wsparcia i koordynatorów.

**Rozszerzenia**:

3.A. Treść notatki jest pusta
3.A.1. System prosi o wpisanie treści (powrót do 2.).

3.B. Zgłoszenie jest zamknięte
3.B.1. System blokuje dodanie notatki.

---

**UC11: Rozwiązanie zgłoszenia**

**Atrybuty**:

- **Główny aktor**: Pracownik wsparcia
- **Priorytet**: Wysoki
- **Źródło**: Kierownik działu IT

**Główny scenariusz**:

1. Pracownik wsparcia usunął problem i pragnie oznaczyć zgłoszenie jako rozwiązane.
2. Pracownik wpisuje opis rozwiązania.
3. System zapisuje rozwiązanie, zmienia status na „Rozwiązane” i zapamiętuje datę rozwiązania.
4. System powiadamia zgłaszającego z prośbą o potwierdzenie i zamknięcie zgłoszenia oraz informuje obserwatorów.

**Rozszerzenia**:

3.A. Opis rozwiązania jest pusty
3.A.1. System prosi o wpisanie opisu rozwiązania (powrót do 2.).

3.B. Zgłoszenie ma status, z którego nie można go rozwiązać (np. „Nowe”, „Zamknięte”)
3.B.1. System blokuje operację i informuje o przyczynie.

---

**UC12: Zamknięcie zgłoszenia przez zgłaszającego**

**Atrybuty**:

- **Główny aktor**: Zgłaszający
- **Priorytet**: Wysoki
- **Źródło**: Kierownik działu IT

**Główny scenariusz**:

1. Zgłaszający potwierdza, że problem został rozwiązany.
2. Zgłaszający wybiera opcję zamknięcia zgłoszenia i opcjonalnie dodaje komentarz.
3. System zmienia status na „Zamknięte” z powodem „zamknięte przez zgłaszającego” i zapisuje zdarzenie w historii.
4. System powiadamia przydzielonego pracownika wsparcia i obserwatorów.

**Rozszerzenia**:

2.A. Zgłaszający woli, by zamknięcia dokonał pracownik wsparcia
2.A.1. Zgłaszający wybiera opcję „Poproś o zamknięcie”.
2.A.2. System odnotowuje prośbę i powiadamia przydzielonego pracownika wsparcia (zob. UC13).

3.A. Zgłoszenie nie ma statusu „Rozwiązane” lub brak zapisanego rozwiązania
3.A.1. System blokuje zamknięcie i informuje, że zamknąć można tylko zgłoszenie rozwiązane.

---

**UC13: Zamknięcie zgłoszenia przez pracownika wsparcia**

**Atrybuty**:

- **Główny aktor**: Pracownik wsparcia
- **Priorytet**: Średni
- **Źródło**: Kierownik działu IT

**Główny scenariusz**:

1. Pracownik wsparcia pragnie zamknąć rozwiązane zgłoszenie, o którego zamknięcie poprosił zgłaszający.
2. Pracownik wybiera opcję zamknięcia.
3. System sprawdza, że zgłoszenie jest rozwiązane i istnieje prośba zgłaszającego.
4. System zmienia status na „Zamknięte” z powodem „na prośbę zgłaszającego” i powiadamia zgłaszającego oraz obserwatorów.

**Rozszerzenia**:

3.A. Brak prośby zgłaszającego, ale od rozwiązania minęło co najmniej 5 dni bez jego aktywności
3.A.1. System pozwala zamknąć zgłoszenie z powodem „brak aktywności zgłaszającego” (przejście do 4.).

3.B. Brak prośby zgłaszającego i nie minął wymagany okres braku aktywności
3.B.1. System blokuje zamknięcie i podaje datę, od której będzie ono możliwe.

3.C. Zgłoszenie nie ma statusu „Rozwiązane”
3.C.1. System blokuje zamknięcie i informuje o przyczynie.

---

**UC14: Ponowne otwarcie zgłoszenia**

**Atrybuty**:

- **Główny aktor**: Zgłaszający
- **Priorytet**: Średni
- **Źródło**: Pracownicy działów biznesowych

**Główny scenariusz**:

1. Zgłaszający stwierdza, że mimo rozwiązania problem nadal występuje.
2. Zgłaszający wybiera opcję „Problem nadal występuje” i opisuje, co nie działa.
3. System zapisuje komentarz, anuluje datę rozwiązania i przywraca status „W realizacji”.
4. System powiadamia przydzielonego pracownika wsparcia i obserwatorów.

**Rozszerzenia**:

3.A. Zgłaszający nie opisał problemu
3.A.1. System prosi o opisanie, co nadal nie działa (powrót do 2.).

3.B. Zgłoszenie nie ma przydzielonego pracownika
3.B.1. System przywraca status „Nowe” i powiadamia koordynatorów (przejście do 4.).

3.C. Zgłoszenie jest już zamknięte
3.C.1. System blokuje ponowne otwarcie i proponuje utworzenie nowego zgłoszenia (zob. UC2).

---

**UC15: Dodawanie obserwatora do zgłoszenia**

**Atrybuty**:

- **Główny aktor**: Zgłaszający
- **Priorytet**: Średni
- **Źródło**: Kierownicy działów biznesowych

**Główny scenariusz**:

1. Zgłaszający pragnie udostępnić zgłoszenie innej osobie (np. przełożonemu).
2. Zgłaszający wyszukuje użytkownika w katalogu pracowników lub wpisuje jego adres e-mail.
3. System dodaje użytkownika jako obserwatora z prawem wyłącznie do odczytu i zapisuje zdarzenie w historii.
4. System wysyła obserwatorowi e-mail z informacją o udostępnieniu i linkiem do zgłoszenia.

**Rozszerzenia**:

3.A. Nie znaleziono aktywnego użytkownika o podanym adresie
3.A.1. System informuje o błędzie i prosi o podanie innego adresu (powrót do 2.).

3.B. Zgłaszający wskazał samego siebie lub osobę już obserwującą
3.B.1. System informuje o błędzie (powrót do 2.).

3.C. Wskazana osoba jest pracownikiem działu IT
3.C.1. System informuje, że pracownicy IT mają dostęp z racji pełnionej roli i nie dodaje się ich jako obserwatorów (powrót do 2.).

3.D. Zgłoszenie jest zamknięte
3.D.1. System blokuje dodanie obserwatora.

---

**UC16: Usuwanie obserwatora ze zgłoszenia**

**Atrybuty**:

- **Główny aktor**: Zgłaszający
- **Priorytet**: Niski
- **Źródło**: Kierownicy działów biznesowych

**Główny scenariusz**:

1. Zgłaszający pragnie cofnąć dostęp obserwatora do zgłoszenia.
2. Zgłaszający wybiera obserwatora z listy i potwierdza usunięcie.
3. System usuwa obserwatora, zapisuje zdarzenie w historii, a zgłoszenie znika z listy zgłoszeń tej osoby.

**Rozszerzenia**:

3.A. Wskazany użytkownik nie obserwuje już zgłoszenia
3.A.1. System informuje o błędzie i odświeża listę obserwatorów.

---

**UC17: Śledzenie zgłoszenia przez obserwatora**

**Atrybuty**:

- **Główny aktor**: Obserwator
- **Priorytet**: Niski
- **Źródło**: Kierownicy działów biznesowych

**Główny scenariusz**:

1. Obserwator otrzymuje e-mail o zmianie w udostępnionym mu zgłoszeniu.
2. Obserwator otwiera zgłoszenie za pomocą linku.
3. System wyświetla treść zgłoszenia, odpowiedzi i historię statusów w trybie tylko do odczytu (bez notatek wewnętrznych).

**Rozszerzenia**:

2.A. Obserwator nie jest zalogowany
2.A.1. System prosi o zalogowanie (zob. UC1), po czym wyświetla zgłoszenie (przejście do 3.).

3.A. Obserwator został usunięty ze zgłoszenia
3.A.1. System informuje, że zgłoszenie nie istnieje lub brak do niego dostępu.

---

**UC18: Przeglądanie statystyk działu IT**

**Atrybuty**:

- **Główny aktor**: Koordynator wsparcia
- **Priorytet**: Niski
- **Źródło**: Kierownik działu IT

**Główny scenariusz**:

1. Koordynator pragnie sprawdzić stan realizacji zgłoszeń.
2. Koordynator otwiera panel statystyk.
3. System wyświetla liczbę zgłoszeń według statusów, priorytetów i pracowników wsparcia oraz zgłoszenia nieprzydzielone i przekraczające czas reakcji.
4. Koordynator wybiera interesującą go grupę zgłoszeń.
5. System wyświetla listę zgłoszeń z tej grupy (zob. UC4).

**Rozszerzenia**:

3.A. W systemie nie ma jeszcze żadnych zgłoszeń
3.A.1. System wyświetla puste zestawienie z odpowiednim komunikatem.
