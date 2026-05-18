import configparser
import os
import sys
from pathlib import Path
from time import sleep

import pika
from faker import Faker

from models import Task

fake = Faker()

BASE_DIR = Path(__file__).parent
CONFIG_FILE = BASE_DIR / "config.ini"

QUEUE_NAME = "mail_mailing"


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


def send_email(contact: Task) -> None:
    fullname = contact.fullname
    mail = contact.mail

    print(f"Надсилаємо email для {fullname} на {mail}")
    sleep(0.5)
    print("Email надіслано")
    print("-" * 10)


def callback(ch, method, properties, body) -> None:
    contact_id = body.decode()
    task = Task.objects(id=contact_id, completed=False).first()

    if task:
        send_email(task)
        task.update(set__completed=True, set__consumer=fake.user_name())

    ch.basic_ack(delivery_tag=method.delivery_tag)


def main() -> None:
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
    channel.queue_declare(queue=QUEUE_NAME, durable=True)

    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=QUEUE_NAME, on_message_callback=callback)

    print("[*] Очікування повідомлень. Для виходу натисніть CTRL+C")
    channel.start_consuming()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Роботу consumer зупинено")
        try:
            sys.exit(0)
        except SystemExit:
            os._exit(0)
