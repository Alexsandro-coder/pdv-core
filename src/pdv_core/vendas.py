import psycopg
import logging
from decimal import Decimal

logger = logging.getLogger(__name__)

_SQL_BLOQUEAR_VARIANTE = """
    SELECT
    v.id,
    v.preco,
    v.estoque_atual,
    v.ativo
    FROM variante v
    WHERE v.sku = %s
    FOR UPDATE
    """
_SQL_INSERIR_VENDA = """
    INSERT INTO venda (forma_pagamento, valor_total, status)
    VALUES (%s, %s, %s)
    RETURNING id, data_hora, forma_pagamento, valor_total, status
    """
_SQL_INSERIR_ITEM_VENDA = """
    INSERT INTO item_venda (venda_id, variante_id, quantidade, preco_unitario)
    VALUES (%s, %s, %s, %s)
    """
_SQL_BAIXAR_ESTOQUE = """
    UPDATE variante
    SET estoque_atual = estoque_atual - %s
    WHERE id = %s
    """

class ErroVenda(Exception):
    """Classe de exceção personalizada para erros relacionados a vendas."""
    pass

def registrar_venda(conn: psycopg.Connection, forma_pagamento: str, itens: list[dict]) -> dict:
    """
    Registra uma venda no banco de dados, incluindo a inserção da venda, dos itens da venda e a atualização do estoque das variantes.

    Args:
        conn (psycopg.Connection): Conexão com o banco de dados.
        forma_pagamento (str): Forma de pagamento da venda.
        itens (list[dict]): Lista de itens da venda, onde cada item é um dicionário contendo 'sku' e 'quantidade'.

    Returns:
        dict: Um dicionário representando a venda registrada.
    Raises:
        ErroVenda: Se ocorrer algum erro durante o processo de registro da venda.
    """
    if not forma_pagamento or not forma_pagamento.strip():
        raise ErroVenda("Forma de pagamento não pode ser vazia.")

    if not itens:
        raise ErroVenda("A lista de itens não pode estar vazia.")

    itens_processados: dict[str, int] = {}

    for item in itens:
        sku = item.get("sku", "").strip()
        quantidade = item.get("quantidade", 0)
        if not sku or quantidade <= 0:
            raise ErroVenda(f"Item inválido: {item}. SKU não pode ser vazio e quantidade deve ser maior que zero.")
        itens_processados[sku] = itens_processados.get(sku, 0) + quantidade

    itens_ordenados = sorted(itens_processados.items())

    try:
        with conn.transaction():
            with conn.cursor() as cur:
                valor_total = Decimal("0.00")
                itens_validados: list[dict] = []

                for sku, quantidade in itens_ordenados:
                    cur.execute(_SQL_BLOQUEAR_VARIANTE, (sku,))
                    variante = cur.fetchone()
                    if variante is None:
                        raise ErroVenda(f"SKU '{sku}' não encontrado.")
                    if not variante["ativo"]:
                        raise ErroVenda(f"SKU '{sku}' está inativo.")
                    if variante["estoque_atual"] < quantidade:
                        raise ErroVenda(f"Estoque insuficiente para SKU '{sku}': disponível {variante['estoque_atual']}, solicitado {quantidade}.")
                    
                    subtotal = variante["preco"] * quantidade
                    valor_total += subtotal
                    itens_validados.append({
                                            "variante_id": variante["id"], 
                                            "sku": sku, 
                                            "quantidade": quantidade, 
                                            "preco_unitario": variante["preco"],
                                            "subtotal": subtotal
                                        })
                    
                cur.execute(_SQL_INSERIR_VENDA, (forma_pagamento.strip(), valor_total, "CONCLUIDA"))
                venda = cur.fetchone()

                for item in itens_validados:
                    cur.execute(_SQL_INSERIR_ITEM_VENDA, (venda["id"], item["variante_id"], item["quantidade"], item["preco_unitario"]))
                    cur.execute(_SQL_BAIXAR_ESTOQUE, (item["quantidade"], item["variante_id"]))

        logger.info("Venda %d registrada com sucesso. Total: %s", venda["id"], venda["valor_total"])
        venda["itens"] = itens_validados
        return venda
        
    except psycopg.Error:
        logger.exception("Erro no banco de dados ao registrar a venda.")
        raise 