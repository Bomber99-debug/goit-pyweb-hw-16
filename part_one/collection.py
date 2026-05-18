import configparser
import json
from pathlib import Path
from typing import Any

from mongoengine import CASCADE, Document, ListField, ReferenceField, StringField, connect

BASE_DIR = Path(__file__).parent

CONFIG_FILE = BASE_DIR / "config.ini"
AUTHORS_FILE = BASE_DIR / "authors.json"
QUOTES_FILE = BASE_DIR / "quotes.json"


def get_mongo_uri() -> tuple[str, str]:
    """Зчитує налаштування MongoDB з config.ini."""
    config = configparser.ConfigParser()
    config.read(CONFIG_FILE)

    user = config.get("DEV_DB", "USER")
    password = config.get("DEV_DB", "PASSWORD")
    db_name = config.get("DEV_DB", "DB_NAME")
    host = config.get("DEV_DB", "HOST")
    app_name = config.get("DEV_DB", "APP_NAME")

    uri = f"mongodb+srv://{user}:{password}@{host}/?appName={app_name}"

    return db_name, uri


db, mongo_uri = get_mongo_uri()
connect(db=db, host=mongo_uri)


class Author(Document):
    fullname = StringField(max_length=150, required=True)
    born_date = StringField(max_length=50, required=True)
    born_location = StringField(max_length=100, required=True)
    description = StringField()


class Quote(Document):
    author = ReferenceField(Author, required=True, reverse_delete_rule=CASCADE)
    tags = ListField(StringField(max_length=30))
    quote = StringField()


def read_json_file(file_path: Path) -> list[dict[str, Any]]:
    """Зчитує JSON-файл і повертає список словників."""
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def load_authors(authors_data: list[dict[str, Any]]) -> dict[str, Author]:
    """Зберігає авторів у MongoDB і повертає словник для швидкого пошуку."""
    authors: dict[str, Author] = {}

    for author_data in authors_data:
        author = Author(
            fullname=author_data["fullname"],
            born_date=author_data["born_date"],
            born_location=author_data["born_location"],
            description=author_data["description"],
        )
        author.save()

        authors[author.fullname] = author

    return authors


def load_quotes(
    quotes_data: list[dict[str, Any]],
    authors: dict[str, Author],
) -> None:
    """Зберігає цитати, прив'язуючи їх до автора через ReferenceField."""
    for quote_data in quotes_data:
        author_name = quote_data["author"]

        if author_name not in authors:
            continue

        quote = Quote(
            author=authors[author_name],
            tags=quote_data["tags"],
            quote=quote_data["quote"],
        )
        quote.save()


def main() -> None:
    authors_data = read_json_file(AUTHORS_FILE)
    quotes_data = read_json_file(QUOTES_FILE)

    authors = load_authors(authors_data)
    load_quotes(quotes_data, authors)


if __name__ == "__main__":
    main()