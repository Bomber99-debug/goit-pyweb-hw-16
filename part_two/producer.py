import configparser
from pathlib import Path
from random import randint

import pika
from faker import Faker
from pika import BlockingConnection
from pika.adapters.blocking_connection import BlockingChannel

from models import Task

fake = Faker("uk_UA")

BASE_DIR = Path(__file__).parent
CONFIG_FILE = BASE_DIR / "config.ini"

EXCHANGE_NAME = "Mailing"
EMAIL_QUEUE_NAME = "mail_mailing"
SMS_QUEUE_NAME = "phone_mailing"


def get_pika_connect() -> tuple[str, int, pika.PlainCredentials, str]:
    """Зчитує параметри підключення до RabbitMQ з config.ini."""
    config = configparser.ConfigParser()
    config.read(CONFIG_FILE)

    username = config.get("DEV_PIKA_DB", "USERNAME")
    password = config.get("DEV_PIKA_DB", "PASSWORD")
    host = config.get("DEV_PIKA_DB", "HOST")
    port = config.getint("DEV_PIKA_DB", "PORT")
    virtual_host = config.get("DEV_PIKA_DB", "VIRTUAL_HOST")

    credentials = pika.PlainCredentials(username, password)

    return host, port, credentials, virtual_host


def get_contact_method() -> str:
    method = randint(0, 1)

    if method == 0:
        return "email"

    return "sms"


def create_channel() -> tuple[BlockingConnection, BlockingChannel]:
    """Створює підключення, канал, exchange та потрібні черги."""
    host, port, credentials, virtual_host = get_pika_connect()
    connection = pika.BlockingConnection(
        pika.ConnectionParameters(
            host=host,
            port=port,
            credentials=credentials,
            virtual_host=virtual_host,
        )
    )

    channel = connection.channel()
    channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type="direct")

    channel.queue_declare(queue=EMAIL_QUEUE_NAME, durable=True)
    channel.queue_declare(queue=SMS_QUEUE_NAME, durable=True)

    channel.queue_bind(
        exchange=EXCHANGE_NAME,
        queue=EMAIL_QUEUE_NAME,
        routing_key=EMAIL_QUEUE_NAME,
    )
    channel.queue_bind(
        exchange=EXCHANGE_NAME,
        queue=SMS_QUEUE_NAME,
        routing_key=SMS_QUEUE_NAME,
    )

    return connection, channel


def publish_task(
    channel: BlockingChannel,
    routing_key: str,
    task: Task,
) -> None:
    channel.basic_publish(
        exchange=EXCHANGE_NAME,
        routing_key=routing_key,
        body=str(task.id).encode(),
        properties=pika.BasicProperties(
            delivery_mode=pika.spec.PERSISTENT_DELIVERY_MODE,
        ),
    )


def create_tasks(count: int) -> None:
    connection, channel = create_channel()

    for _ in range(count):
        contact_method = get_contact_method()

        task = Task(
            consumer="Noname",
            preferred_contact_method=contact_method,
            fullname=fake.full_name(),
            mail=fake.email(),
            phone=fake.phone_number(),
        ).save()

        if contact_method == "email":
            publish_task(channel, EMAIL_QUEUE_NAME, task)
        else:
            publish_task(channel, SMS_QUEUE_NAME, task)

    connection.close()


def main() -> None:
    create_tasks(1000)


if __name__ == "__main__":
    main()