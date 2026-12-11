import pytest
from pdv_core import db

_LIMPEZA_DE_DADOS = """
    TRUNCATE TABLE item_venda, venda
    RESTART IDENTITY CASCADE;
    UPDATE variante SET estoque_atual = 10, ativo = True;
    """

@pytest.fixture
def db_conn():
    """Fornece uma conexão limpa com o PostgreSQL, isolando cada caso de teste."""
    conn = db.get_connection()

    try:
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(_LIMPEZA_DE_DADOS)
        yield conn

    finally:
        conn.close()    

