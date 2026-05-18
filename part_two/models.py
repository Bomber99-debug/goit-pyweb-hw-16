import configparser
from mongoengine import *

from pathlib import Path

BASE_DIR = Path(__file__).parent

CONFIG_FILE = BASE_DIR / "config.ini"

def get_mongo_uri() -> tuple[str, str]:
    """Зчитує налаштування MongoDB з config.ini."""
    config = configparser.ConfigParser()
    config.read(CONFIG_FILE)

    user = config.get("DEV_MONGO_DB", "USER")
    password = config.get("DEV_MONGO_DB", "PASSWORD")
    db_name = config.get("DEV_MONGO_DB", "DB_NAME")
    host = config.get("DEV_MONGO_DB", "HOST")
    app_name = config.get("DEV_MONGO_DB", "APP_NAME")

    uri = f"mongodb+srv://{user}:{password}@{host}/?appName={app_name}"

    return db_name, uri

db, uri = get_mongo_uri()

connect(db=db, host=uri)

class Task(Document):
    completed = BooleanField(default=False)
    consumer = StringField(max_length=150)
    preferred_contact_method = StringField(max_length=20)
    fullname = StringField(max_length=150)
    mail = StringField(max_length=150)
    phone = StringField(max_length=30)
