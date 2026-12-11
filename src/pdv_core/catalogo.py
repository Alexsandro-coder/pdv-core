from contextlib import nullcontext
import logging
import psycopg
from .db import get_connection

logger = logging.getLogger(__name__)

_SQL_BASE_VARIANTES = """
    SELECT 
        v.sku, 
        p.nome AS produto, 
        t.nome AS tamanho, 
        c.nome AS cor, 
        v.preco, 
        v.estoque_atual 
    FROM variante v 
    JOIN produto p ON v.produto_id = p.id 
    JOIN tamanho t ON v.tamanho_id = t.id 
    JOIN cor c ON v.cor_id = c.id 
    WHERE v.ativo = TRUE AND p.ativo = TRUE
"""

_SQL_VARIANTES_ATIVAS = f"{_SQL_BASE_VARIANTES} ORDER BY p.nome, t.nome, c.nome"
_SQL_BUSCAR_POR_SKU = f"{_SQL_BASE_VARIANTES} AND v.sku = %s"


def listar_variantes_ativas(conn: psycopg.Connection | None = None) -> list[dict]:
    """
    Lista todas as variantes ativas no banco de dados ordenadas por produto, tamanho e cor.

    Args:
        conn (psycopg.Connection | None): Conexão opcional já aberta.
            Se omitida, abre e fecha uma conexão própria.

    Returns:
        list[dict]: Uma lista de dicionários representando as variantes ativas.
    """
    gerenciador_conn = nullcontext(conn) if conn is not None else get_connection()
    try:
        with gerenciador_conn as conexao:
            with conexao.cursor() as cur:
                cur.execute(_SQL_VARIANTES_ATIVAS)
                resultados = cur.fetchall()
                logger.info("Consulta concluida: %d variante(s) encontrada(s).", len(resultados))
                return resultados
    except psycopg.Error:
        logger.exception("Erro ao consultar a tabela 'variante'.")
        raise


def buscar_por_sku(sku: str, conn: psycopg.Connection | None = None) -> dict | None:
    """
    Busca uma variante ativa pelo SKU.

    Args:
        sku (str): O SKU da variante a ser buscada.
        conn (psycopg.Connection | None): Conexão opcional já aberta.
            Se omitida, abre e fecha uma conexão própria.

    Returns:
        dict | None: Um dicionário representando a variante encontrada ou None se não for encontrada.
    """
    gerenciador_conn = nullcontext(conn) if conn is not None else get_connection()
    try:
        with gerenciador_conn as conexao:
            with conexao.cursor() as cur:
                cur.execute(_SQL_BUSCAR_POR_SKU, (sku,))
                resultado = cur.fetchone()
                logger.info(
                    "Consulta concluida: Variante com SKU '%s' %s.",
                    sku,
                    "encontrada" if resultado else "não encontrada",
                )
                return resultado
    except psycopg.Error:
        logger.exception("Erro ao consultar a tabela 'variante' pelo SKU: %s.", sku)
        raise
