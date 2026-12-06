# Steam shop 
Chat bot for the game shop inspired by Steam.

## Author
Maja Woźniak

## Running
uv sync \
uv run steam_shop.py

# Notes for me
## Wymagania przełożone na Steam
1. Panel admina: użytkownicy	Admin dodaje i usuwa konta graczy
2. Panel admina: produkty:	Admin dodaje i usuwa gry (tytuł, cena, gatunek)
3. Użytkownik podaje nazwę:	Na starcie: Podaj swój nick:
4. Zadanie specyficzne dla projektu:	Przeglądanie sklepu, kupowanie gier, doładowanie portfela, przeglądanie swojej biblioteki
5. Proste zapytania przez CFG	Polecenia typu kup Wiedźmin 3, pokaż gry RPG, doładuj 50 są rozpoznawane przez gramatykę
6. Gdy CFG sobie nie radzi, wypisuje ze nie rozumie pytania	Np. „poleć mi coś podobnego do Wiedźmina”.
7. Stan zapisany w bazie:	SQLite: użytkownicy, gry, zakupy i saldo zostają po zamknięciu programu
8. Weryfikacja poprawności: 	Nie można kupić tej samej gry dwa razy, kupić za mało pieniędzy ani kupić gry, której nie ma

## Session / Mapped / sqlite project root / scalar
### Session
* Sesja to rozmowa programu z bazą danych, sesja trzyma zmiany w pamięci i zapisuje je do pliku gdy robie commit
* session.scalar jakby wybiera z bazy dane ?
* funkcje dostają session po to by w main() powstała jedna sesja na całe uruchomienie programu 
* with Session(engine) as session: tworzy sesje i ją sama zayka po wyjściu z bloku wit. Engine mówi sesji gdzie lezy baza.

### Mapped
* Mówi sqlalchemy ze ten atrybut klasy to kolumna w tabeli i jakiego jest typu
* Robi trzy rzeczy:
1. Tworzenie tabel: z Mapped[int], Mapped[str] itd. create_all wie, jakie kolumny i typy założyć w SQLite. Bez Mapped atrybut byłby zwykłą zmienną klasy i nie trafiłby do bazy.
2. Typ w Pythonie: user.balance to od razu int, a game.title to str. Działa wtedy user.balance -= game.price bez ręcznego przerabiania danych z bazy.
3. Sprawdzanie przez mypy: mypy zna typ każdego pola, więc wyłapie np. dodawanie tekstu do salda.
* Jest podpowiedzią o tym co się znajduje w kolumnie którą wybieramy
* Jezeli mamy username: Mapped[str] = mapped_column(String(50), unique=True)
to podpowiadamy ze ta kolumna (username w tabeli users) przechowuje tekst a później mapped column mówi nam o ustawieniach dokładniejszych tej kolumny

### SQLite i PROJECT_ROOT
* sqlite to zwykły plik na dysku, dlatego dane przetrwają miedzy uruchomieniami programu bo leza w pliku a nie w pamęci.
* project_root to folder w ktorym lezy steam_shop.py tzn. korzeń projektu

### scalar / scalars
* metody wysyłają zapytania do bazy i zwracaja gotowe obiekty 
* wybierają mi poprostu rzeczy których szukam

---

## CFG i parser Larsk
* __CFG__ to gramatyka bezkontekstowa czyli zestaw reguł które opisuja jak wygladaja polecenia 
* __Lark__ to biblioteka która na podstawie tych reguł sprawdza tekst uzytkownika i rozbiera go na części i tworzy drzewo
* __Parsowanie__ czyli to samo co lark to jest nazwa procesu wykonywanego przez ta biblioteke - sprawdzenie, czy tekst pasuje do reguł gramatyki, i rozłożenie go na części, z którymi program może pracować
* __Terminale__ to nazwy pisane WIELKIMI LITERAMI czyli pojedynczy kawalek tekstu
* __lalr__ to prosty algorytm parsowania 
---
* TITLE: /\S.*/ \
(\S) nie zaczyna się od znaku spacji, \
(.*) oznacza ze cokolwiek do końca linii dzięki czemu mozna mieć znaki polskie
* FIELD: /[^,\s][^,]*/ \
[^,\s] nie jest przecinkiem ani spacja \
[^,]* później dowolne znaki oprócz przecinka  
* PRICE: /\d+(\.\d{1,2})?/ \
określam zapis ceny czyli: \
(\d) to jedna cyfra 0-9 d jak digit \
(+) to co stoi przed plus jest raz lub więcej razy czyli conajmniej jedna cyfra 1, 55, 134 \
(\.) . to dowlny znak więc z "\" to mówymi o zwykłej kropce \
(\d{1,2}) mówi od 1 do maks 2 razy czyli grosze to moze być 5 albo 99 \
(?) to co stoi przed znakiem jest opcjonalne czyli moze być raz albo wcale

### Pytania przykładowe 
* Dlaczego cena jest w groszach? \
Pieniądze są w bazie jako int w groszach bo float jest nie dokładny i źle by obsługiwał ceny jak 59.99 a mega często gry tak kosztują, kasa na złote jest przeliczana pry wyświetlaniu
* 






