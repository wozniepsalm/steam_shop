"""Steam Shop with chat for buying games"""

from datetime import datetime
from pathlib import Path

from lark import Lark, LarkError, Tree
from sqlalchemy import ForeignKey, String, UniqueConstraint, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship
# ORM (Object relational mapping) pozwala opisać tabele z bazy jako klase a wiersz jako obiekt tej klasy

#============Configi===============================================================================


PROJECT_ROOT = Path(__file__).resolve().parent # file to ścieka do pliku.py, path zamienia ja na obiekt sciezki, resolve zamienia na pełną ścieżkę, parent to nadrzedny folder w którym leży plik
DATABASE_PATH = PROJECT_ROOT / "local" / "steam_shop.db"
DATABASE_URL = f"sqlite:///{DATABASE_PATH}" # to adres do bazy danych, sqlite:/// to  rodzaj bazy SQLite, potem jest ścieżka do pliku bazy danych
ADMIN_USERNAME = "admin"
GRAMMAR_PATH = PROJECT_ROOT / "grammar.lark"

COMMANDS_TEXT = """Commands:
games - list all games in the shop
buy <title> - buy a game with this title
library - see your balance and purchased games
top up <amount> - add money to your wallet (whole PLN)
exit - leave the shop
Admin only commands:
add game <title>, <genre>, <price> - add a new game
remove game <title> - remove a game
add user <username> - add a new user
remove user <username> - remove a user"""


#=============Modele============================================================================


class Base(DeclarativeBase): #dzieki tej klasie mam wspólny rejestr wszystkich modeli i wszystkie dziedzicza po tej klasie
    """Parent class for all models in database"""



class User(Base):
    """Store account with wallet balance in grosze."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    balance: Mapped[int] = mapped_column(default=0)
    is_admin: Mapped[bool] = mapped_column(default=False)

    # tutaj lista bo jeden uzytkownik ma wiele zakupów, cascade all i delete orphan usuwają zakupy wraz z usunięciem uzytkownika
    purchases: Mapped[list["Purchase"]] = relationship(
        back_populates="user", cascade="all, delete-orphan")



class Game(Base):
    """Game available in the store."""

    __tablename__ = "games"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(100), unique=True)
    genre: Mapped[str] = mapped_column(String(50))
    price: Mapped[int] = mapped_column()

    purchases: Mapped[list["Purchase"]] = relationship(  # nie kolumna tylko skrót do powiazanych wierszy z innych tabeli
        back_populates="game", cascade="all, delete-orphan")



class Purchase(Base):
    """A single game bought by a single user."""

    __tablename__ = "purchases"
    
    __table_args__ = (UniqueConstraint("user_id", "game_id"),) # unique constraint wymusza unikalność kombinacji kolumn user_id i game_id (ta sama para tylko raz ale kombinacje wiele razy)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id"))
    price_paid: Mapped[int] = mapped_column()
    purchased_at: Mapped[datetime] = mapped_column(default=datetime.now)
    
    user: Mapped["User"] = relationship(back_populates="purchases") # relationship to nie kolejna kolumna a skrót by łączyć informacje z tabel by się same uzupełniały
    game: Mapped["Game"] = relationship(back_populates="purchases") # back_populates łączy obie strony tabel ze sobą


#=======Baza Danych=======================================================================================


engine = create_engine(DATABASE_URL) # Engine to obiekt, który wie, gdzie jest baza i jak z nią rozmawiać.


def init_db() -> None: # przygotowuje baze, baze tworzy przy starcie programu
    """Create database tables if they don't exist."""
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True) # DATABASE_PATH.parent to folder, w którym leży plik bazy, czyli local/. .mkdir tworzy ten folder, bo SQLite nie stworzy pliku w folderze, który nie istnieje. parents=True tworzy też brakujące foldery nadrzędne. exist_ok=True robi że nie ma błędu, jeśli folder już istnieje
    Base.metadata.create_all(engine) # Base.metadata to rejestr opisów wszystkich tabel, create_all tworzy w bazie tabele, których jeszcze nie ma. Istniejących nie rusza i nie kasuje danych.


#======== Logika i działanie całego czatu ========================================================================================


class ShopError(Exception): 
    """Error with a message for the user."""


# ==== tworzenie uzytkownika, logowanie, znajdowanie gry, kupowanie gry, doładowanie konta


def get_or_create_user(session: Session, username: str) -> User: # Funkcja dostaje sesję z zewnątrz zamiast tworzyć ją sama. Dzięki temu jedna sesja może obsłużyć wiele operacji
    """Give the user or create it"""
    username = username.strip() # usuwa spacje z początku i końca nazwy uzytkownika
    if not username: # pusty jest traktowany jako false 
        raise ShopError("Username cannot be empty.")
# sprawdzam czy jest taki uzytkownik jak jest podany, session scalar wybiera z bazy uzytkownika jaki jest podawany i go zwraca albo wyrzuca None jesli nie istnieje
    user = session.scalar(select(User).where(User.username == username))
    if user is None: #  i jeśli nie istnieje taki uzytkownik to go tworzy
        user = User(username=username, is_admin=username == ADMIN_USERNAME) # tworzy obiekt User w pamieci, ale nie zapisuje go w bazie
        session.add(user) # dodaje obiekt do sesji
        session.commit() # zapisanie w pliku bazy i ma id
    return user



def list_games(session: Session) -> list[Game]:
    """Return a list of all games in the shop."""
    return list(session.scalars(select(Game))) # scalars wykonuje zapytanie i zwraca wiele wynikow jako obiekty game



def find_game(session: Session, title: str) -> Game:
    """Return the game with the given title"""
    for game in list_games(session):
        if game.title.lower() == title.strip().lower():
            return game
    raise ShopError(f"Game '{title}' does not exist.")


def buy_game(session: Session, user: User, title: str) -> Purchase: # dostaje sesje zalogowanego uzytkownika i wybiera mi te rzeczy wpisane
    """Buying the game with the given title for the given user."""
    game = find_game(session, title)

    already_bought = session.scalar(
        select(Purchase).where(Purchase.user_id == user.id, Purchase.game_id == game.id)
    )
    if already_bought is not None:
        raise ShopError(f"You already bought '{game.title}'.")

    if user.balance < game.price:
        raise ShopError(f"Not enough money in your account to buy '{game.title}'.")

    user.balance -= game.price # odejmuje cene od salda 
    purchase = Purchase(user=user, game=game, price_paid=game.price) # tworzy zakup w pamieci, dzieki relationship podaje obiekty i sqlalchemy uzupelni reszte sam
    session.add(purchase) # dodaje zakup do sesji
    session.commit() # jeden comit by zabranie pieniedzy i kupno zrobilo sie naraz 
    return purchase



def top_up(session: Session, user: User, amount: int) -> None:
    """Adding the money to the user's wallet in grosze """
    if amount <= 0:
        raise ShopError("You have to add more than 0 to your wallet")
    user.balance += amount
    session.commit()



# ==== dodawanie gry, usuwanie gry, usuwanie uzytkownika

def add_game(session: Session, title: str, genre: str, price: int) -> None:
    """Adding new game to the steam"""
    title = title.strip()
    if not title:
        raise ShopError("Game title cannot be empty.")
    if price < 0:
        raise ShopError("Game price cannot be negative.")
    for game in list_games(session):
        if game.title.lower() == title.lower():
            raise ShopError(f"Game '{title}' is already on the steam")
    session.add(Game(title=title, genre=genre.strip(), price=price))
    session.commit()



def remove_game(session: Session, title: str) -> None:
    """Removing game from the steam"""
    game = find_game(session, title)
    session.delete(game)
    session.commit()



def remove_user(session: Session, username: str) -> None:
    """Removing user."""
    user = session.scalar(select(User).where(User.username == username.strip()))
    if user is None:
        raise ShopError(f"User '{username}' does not exist.")
    if user.is_admin:
        raise ShopError("Cannot delete admin.")
    session.delete(user)
    session.commit()



def handle_admin_command(session: Session, user: User, tree: Tree) -> None:
    """Running an admin command from the parsed tree."""
    if not user.is_admin: 
        raise ShopError ("Only admin can run this command.")
    if tree.data == "add_game":
        title = str(tree.children[0])
        genre = str(tree.children[1])
        price = round(float(str(tree.children[2]))*100)
        add_game(session, title, genre, price)
        print(f"Game '{title.strip()}' added.")
    elif tree.data == "remove_game":
        remove_game(session, str(tree.children[0]))
        print("Game removed.")
    elif tree.data == "add_user":
        new_user = get_or_create_user(session, str(tree.children[0]))
        print(f"User '{new_user.username}' added.")
    elif tree.data == "remove_user":
        remove_user(session, str(tree.children[0]))
        print("User removed.")



#========Main===================================================================


def main() -> None:
    """Main function to run steam shop"""
    init_db() # najpierw tworzy baze a poźniej wita sie z uzytkownikiem
    print("Welcome to the Steam Shop chat.")
    parser = Lark(GRAMMAR_PATH.read_text(encoding="utf-8"), parser="lalr")
    with Session(engine) as session: # tworzy sesje z baza danych, sesja to obiekt który wie jak rozmawiać z baza danych.
        username = input("Enter username: ")
        try:
            user = get_or_create_user(session, username)
        except ShopError as error:
            print(error)
            return 
        print(f"Hi, {user.username}! Type 'show commands' to see commands or 'exit' to leave.")
        while True:
            command = input("> ").strip()
            try:
                tree = parser.parse(command) # sprawdza polecenie z gramatyka i zwraca drzewo parsowania
            except LarkError:
                print("Don't know this command. Try again 'show commands' or 'exit'.")
                continue
            if tree.data == "exit": 
                print("Bye!")
                break
            if tree.data == "show_commands": # które polecenie rozpoznano
                print(COMMANDS_TEXT)
                continue
            if tree.data == "games":
                for game in list_games(session):
                    print(f"{game.title} ({game.genre}) : {game.price / 100:.2f} PLN")
                continue
            if tree.data == "library":
                print(f"Your balance: {user.balance / 100:.2f} PLN")
                for purchase in user.purchases:
                    print(purchase.game.title)
                continue
            try: # wspólny try zeby nie było za duzo rozgałęzień
                if tree.data == "buy": 
                    purchase = buy_game(session, user, str(tree.children[0]))
                    print(f"You bought '{purchase.game.title}'.")
                elif tree.data == "top_up":
                    top_up(session, user, int(str(tree.children[0]))*100) 
                    print(f"Balance: {user.balance / 100:.2f} PLN")
                else:
                    handle_admin_command(session, user, tree)
            except ShopError as error:
                print(error) # print error obsługuje wszystkie przypadki z modeli i wypisuje odpowiedni raise w zaleności od sytuacji
if __name__ == "__main__":
    main()