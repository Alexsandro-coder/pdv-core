import psycopg
from .db import get_connection
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

_SQL_VARIANTES_ATIVAS = """
        SELECT 
        v.sku, 
        p.nome as produto, 
        t.nome as tamanho, 
        c.nome as cor, 
        v.preco, 
        v.estoque_atual 
        FROM variante v 
        JOIN produto p ON v.produto_id = p.id 
        JOIN tamanho t ON v.tamanho_id = t.id 
        JOIN cor c ON v.cor_id = c.id 
        WHERE v.ativo = TRUE AND p.ativo = TRUE
        """

_SQL_BUSCAR_POR_SKU = f"{_SQL_VARIANTES_ATIVAS} AND v.sku = %s"

def listar_variantes_ativas() -> list[dict]:
    """
    Lista todas as variantes ativas no banco de dados.

    Returns:
        list[dict]: Uma lista de dicionários representando as variantes ativas.
    """
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(_SQL_VARIANTES_ATIVAS)
                resultados = cur.fetchall()# fetchall() retorna uma lista vazia se não houver resultados
                logger.info("Consulta concluida: %d variante(s) encontrada(s).", len(resultados))
                return resultados
    except psycopg.Error:
        logger.exception("Erro ao consultar a tabela 'variante'.")
        raise
        
def buscar_por_sku(sku: str) -> dict | None:
    """
    Busca uma variante pelo SKU.
    
    Args:
        sku (str): O SKU da variante a ser buscada.

    Returns:
        dict | None: Um dicionário representando a variante encontrada ou None se não for encontrada.

    """
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(_SQL_BUSCAR_POR_SKU, (sku,))
                resultado = cur.fetchone() # fetchone() retorna None se não houver resultados
                logger.info("Consulta concluida: Variante com SKU '%s' %s.", sku, "encontrada" if resultado else "não encontrada")
                return resultado
    except psycopg.Error:
        logger.exception("Erro ao consultar a tabela 'variante' pelo SKU: %s.", sku)
        raise
