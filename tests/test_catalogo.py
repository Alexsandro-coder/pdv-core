from decimal import Decimal
from pdv_core.catalogo import buscar_por_sku, listar_variantes_ativas

def test_listar_variantes_ativas_retornar_catalogo(db_conn):
    variantes = listar_variantes_ativas()
    chaves_ordenacao = [
        (item["produto"], item["tamanho"], item["cor"])
        for item in variantes
    ]

    assert chaves_ordenacao == sorted(chaves_ordenacao)
    assert isinstance(variantes, list)
    assert len(variantes) > 0
    assert set(variantes[0].keys()) == {"sku", "produto", "tamanho", "cor", "preco", "estoque_atual"}
    assert isinstance(variantes[0]["preco"], Decimal)


def test_catalogo_item_inativo(db_conn):
    desativar_item = """
    UPDATE variante 
    SET ativo = False 
    WHERE sku = 'CAL-JEANS-G-VM';
"""
    with db_conn.transaction():
        with db_conn.cursor() as cur:
            cur.execute(desativar_item)
            assert cur.rowcount == 1

    variantes = listar_variantes_ativas()
    skus_retornados = [item["sku"] for item in variantes]

    assert "CAL-JEANS-G-VM" not in skus_retornados

def test_retornar_dados_variante(db_conn):
    sku = "CAL-JEANS-G-VM"
    consulta = buscar_por_sku(sku)

    assert consulta is not None
    assert consulta["sku"] == sku
    assert consulta["produto"] == "Calça Jeans"
    assert consulta["tamanho"] == "G"
    assert consulta["cor"] == "vermelho"
    assert consulta["preco"] == Decimal('79.90')
    assert consulta["estoque_atual"] == 10

def test_buscar_por_sku_inexistente_ou_inativo_retorna_none(db_conn):
    sku_fantasma = "SKU_FANTASMA"
    sku_ativo = "CAL-JEANS-G-VM"
    desativar_item = f"""
        UPDATE variante 
        SET ativo = False 
        WHERE sku = %s;
    """
    with db_conn.transaction():
            with db_conn.cursor() as cur:
                cur.execute(desativar_item, (sku_ativo,))
                assert cur.rowcount == 1

    consulta = buscar_por_sku(sku_fantasma)
    assert consulta is None
    consulta = buscar_por_sku(sku_ativo)
    assert consulta is None
