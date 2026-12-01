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


