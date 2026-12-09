from decimal import Decimal
from pdv_core.vendas import registrar_venda, ErroVenda
from pdv_core.catalogo import buscar_por_sku
from pdv_core.db import get_connection
import pytest
import threading
from concurrent.futures import ThreadPoolExecutor

def test_registrar_venda_com_sucesso(db_conn):
    sku = "CAM-BAS-P-BR"
    consulta = buscar_por_sku(sku)
    preco_unidade = consulta["preco"]
    itens = [{"sku":sku,"quantidade": 2}]
    venda = registrar_venda(db_conn, "pix", itens )
    consulta_depois = buscar_por_sku(sku)
    estoque_atual = consulta_depois["estoque_atual"]

    assert venda["id"] > 0 
    assert venda["status"] == "CONCLUIDA"
    assert venda["valor_total"] == preco_unidade * 2
    assert estoque_atual == 8

def test_registrar_venda_estoque_insuficiente_faz_rollback(db_conn):

    sku1 = "CAM-BAS-GG-AZ"
    sku2 = "CAM-BAS-P-BR"

    itens = [{"sku":sku1,"quantidade": 2},{"sku":sku2,"quantidade": 15}]

    with pytest.raises(ErroVenda):
        registrar_venda(db_conn, "pix", itens )

    consulta_sku1 = buscar_por_sku(sku1)
    consulta_sku2 = buscar_por_sku(sku2)
    estoque_atual_sku1 = consulta_sku1["estoque_atual"]
    estoque_atual_sku2 = consulta_sku2["estoque_atual"]
    
    assert estoque_atual_sku1 == 10
    assert estoque_atual_sku2 == 10

@pytest.mark.parametrize("forma_pagamento, itens",
                          [
                            ("", [{"sku": "CAM-BAS-GG-AZ", "quantidade": 2}]),
                            ("pix", []),
                            ("pix", [{"sku": "CAM-BAS-GG-AZ", "quantidade": 0}]),
                            ("pix", [{"sku": "SKU-FANTASMA", "quantidade": 1}]),
                          ],
                          ids = [
                                "pagamento_vazio", 
                                 "carrinho_vazio", 
                                 "quantidade_zero", 
                                 "sku_inexistente"
                                 ]
                          )

def test_registrar_venda_entradas_invalidas(db_conn, forma_pagamento, itens):
    with pytest.raises(ErroVenda):
        registrar_venda(db_conn, forma_pagamento, itens)

def test_concorrencia_venda_mesmo_estoque(db_conn):
    sku = "CAM-BAS-GG-AZ"
    itens = [{"sku": sku, "quantidade": 6}]
    barreira = threading.Barrier(2) # padrão de largada segurando a primeira pra ambas dipararem juntas
    sucesso = []
    falhas = []

    def tentar_comprar():
        with get_connection() as conn:
            barreira.wait()
            try:
                venda = registrar_venda(conn, "pix", itens)
                sucesso.append(venda)
            except ErroVenda as erro:
                falhas.append(erro)

    with ThreadPoolExecutor(max_workers=2) as executor: # dispara tentar compra 2x
        futuros = [executor.submit(tentar_comprar) for _ in range(2)]
        for futuro in futuros:
            futuro.result()

    consulta = buscar_por_sku(sku)
    estoque_atual = consulta["estoque_atual"]

    assert len(sucesso) == 1
    assert len(falhas) == 1
    assert estoque_atual == 4
        
