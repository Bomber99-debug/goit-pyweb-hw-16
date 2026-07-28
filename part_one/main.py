import os
import sys
from collections.abc import Callable

import redis
from redis_lru import RedisLRU

from collection import Author, Quote

redis_client = redis.StrictRedis(host="localhost", port=6379, password="")
cache = RedisLRU(redis_client, max_size=10)


def parse_command(user_input: str) -> tuple[str, str]:
    """Розбирає команду формату 'command: value'."""
    if ":" not in user_input:
        raise ValueError("Некоректна команда. Очікуваний формат: команда: значення")

    command, value = user_input.split(":", maxsplit=1)

    return command.strip().lower(), value.strip()


@cache
def find_quotes_by_author_name(fullname: str) -> list[str]:
    """Шукає всі цитати автора за повним або скороченим ім'ям."""
    author = Author.objects(fullname__iregex=fullname).first()

    if author is None:
        return [f"За ім'ям '{fullname}' нікого не знайдено."]

    quotes = Quote.objects(author=author)
    return [quote.quote for quote in quotes]


@cache
def find_quotes_by_tag(tag: str) -> list[str]:
    """Шукає цитати за одним тегом або його частиною."""
    quotes = Quote.objects(tags__iregex=tag)
    return [quote.quote for quote in quotes]


def find_quotes_by_tags(tags: str) -> list[str]:
    """Шукає цитати, які містять хоча б один із переданих тегів."""
    prepared_tags = "".join(tags.split()).split(",")

    quotes = Quote.objects(tags__in=prepared_tags)
    return [quote.quote for quote in quotes]


def print_quotes(quotes: list[str]) -> None:
    """Виводить знайдені цитати або повідомлення про порожній результат."""
    if not quotes:
        print("Нічого не знайдено.")
        return

    for quote in quotes:
        print(quote)


def main() -> None:
    commands: dict[str, Callable[[str], list[str]]] = {
        "name": find_quotes_by_author_name,
        "tag": find_quotes_by_tag,
        "tags": find_quotes_by_tags,
    }

    try:
        while True:
            user_input = input(">>> ").strip()

            if user_input == "exit":
                break

            try:
                command, value = parse_command(user_input)
            except ValueError as error:
                print(error)
                continue

            if command not in commands:
                print(f"Команду '{command}' не реалізовано.")
                continue

            result = commands[command](value)
            print_quotes(result)

    except KeyboardInterrupt:
        try:
            sys.exit(0)
        except SystemExit:
            os._exit(0)


if __name__ == "__main__":
    main()