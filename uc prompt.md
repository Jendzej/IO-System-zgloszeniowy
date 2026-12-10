Stworz kilkanascie przypadkow uzycia w nastepujacej formie:

**UC1: Wystawianie faktury**
**Atrybuty**:
**Główny aktor**: Użytkownik
**Priorytet**: Wysoki
**Źródło**: Łukasz Olek
**Główny scenariusz**:
1. Sprzedawca pragnie wystawić fakturę.
2. Sprzedawca wpisuje pozycje faktury.
3. System podlicza fakturę, nadaje jej nowy numer i zapisuje w rejestrze.
4. Sprzedawca drukuje fakturę.
**Rozszerzenia**:
3.A. Sprzedawca nie dodał żadnej pozycji
3.A.1. System prosi o ponowne
wprowadzenie pozycji (powrót do 2.)


Zalozenia:
Jak już było powiedziane wcześniej - przypadek użycia jest opisem interakcji pomiędzy
użytkownikiem, a systemem informatycznym.
Mogą one występować w różnych formach. Najprostsza to akapit tekstu pisany językiem naturalnym.
Bardziej powszechna jest jednak postać strukturalna.
Każdy przypadek użycia w tej formie składa się z następujących elementów:
Nazwa - wyraża cel przypadku użycia (np. wystawianie faktury, zamówienie książki, dodanie wpisu na
forum)

Identyfikator - unikalny w obrębie danej specyfikacji wymagań, przydaje się podczas dyskusji na temat
wymagań - do odwoływania się do poszczególnych elementów. Dzięki nim można prosto powiedzieć,
że np. w przypadku użycia UC1, w kroku 2 jest błąd.

Główny scenariusz - sekwencja kroków, która musi zostać wykonana do osiągnięcia celu przypadku
użycia (wyrażonego w nazwie). Opisuje najczęstszy przebieg interakcji pomiędzy
głównym aktorem, a systemem.

Do każdego wymagania możemy dołączyć listę atrybutów, np.
-nazwę głównego aktora - użytkownika, który gra główną rolę w danym przypadku użycia
-priorytet tego wymagania z punktu widzenia klienta
-źródło wymagania - osoba, od której pochodzi konkretne wymaganie - taka informacja przydaje się
później, kiedy programiści będą mieli jakieś wątpliwości i dodatkowe pytania - będą w stanie trafić
bezpośrednio do osoby najlepiej poinformowanej.

Nie zawsze jest możliwość wykonania głównego scenariusza. Czasem użytkownik popełni jakiś błąd,
innym razem nie są spełnione pewne warunki, co uniemożliwia przejście dalej. Reakcje na takie
wydarzenia możemy umieścić w rozszerzeniach.
Przykładowo w kroku 3. może się okazać, że sprzedawca nie dodał żadnej pozycji. Dzięki
rozszerzeniom możemy podać sekwencję kroków, która będzie wykonana w takiej sytuacji.

