import os
from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row

load_dotenv()


def get_connection() -> psycopg.Connection:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("Variável DATABASE_URL não encontrada no ambiente ou arquivo .env")
    return psycopg.connect(database_url, row_factory=dict_row)