import psycopg
from .db import get_connection
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def listar_variantes_ativas() -> list[dict]:
    """
    Lista todas as variantes ativas no banco de dados.

    Returns:
        list[dict]: Uma lista de dicionários representando as variantes ativas.
    """
    consultar_sql = """SELECT 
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
        WHERE v.ativo = TRUE AND p.ativo = TRUE"""

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(consultar_sql)
                resultados = cur.fetchall()# fetchall() retorna uma lista vazia se não houver resultados
                logger.info("Consulta concluida: %d variante(s) encontrada(s).", len(resultados))
                return resultados
    except psycopg.Error:
        logger.exception("Erro ao consultar a tabela 'variante'.")
        raise
    # uv run python -c "from pdv_core.catalogo import listar_variantes_ativas; print(listar_variantes_ativas())"
        
def buscar_por_sku(sku: str) -> dict | None:
    """
    Busca uma variante pelo SKU.
    
    Args:
        sku (str): O SKU da variante a ser buscada.

    Returns:
        dict | None: Um dicionário representando a variante encontrada ou None se não for encontrada.

    """
    consultar_sql = """SELECT 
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
        WHERE v.ativo = TRUE AND p.ativo = TRUE AND v.sku = %s"""

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(consultar_sql, (sku,))
                resultado = cur.fetchone() # fetchone() retorna None se não houver resultados
                logger.info("Consulta concluida: Variante com SKU '%s' %s.", sku, "encontrada" if resultado else "não encontrada")
                return resultado
    except psycopg.Error:
        logger.exception("Erro ao consultar a tabela 'variante' pelo SKU: %s.", sku)
        raise
    # uv run python -c "from pdv_core.catalogo import listar_variantes_ativas, buscar_por_sku; print(len(listar_variantes_ativas())); print(buscar_por_sku('CAM-BAS-P-BR')); print(buscar_por_sku('INEXISTENTE'))"
