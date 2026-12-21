import logging
from contextlib import nullcontext  # permite reutilizar uma conexão que já veio de fora
from decimal import Decimal

import psycopg

from pdv_core.db import get_connection

logger = logging.getLogger(__name__)


class ErroCadastro(Exception):
    """Exceção de domínio para erros de validação ou integridade no cadastro."""


def cadastrar_produto(
    nome: str,
    categoria_id: int,
    descricao: str | None = None,
    conn: psycopg.Connection | None = None,
) -> int:
    """
    Cadastra um novo produto no banco de dados.

    Args:
        nome (str): Nome do produto.
        categoria_id (int): ID da categoria do produto.
        descricao (str | None): Descrição opcional do produto.
        conn (psycopg.Connection | None): Conexão opcional já aberta.
            Se omitida, abre e fecha uma conexão própria.

    Returns:
        int: ID do produto cadastrado.
    """
    nome = nome.strip()
    if not nome:
        raise ErroCadastro("O nome do produto não pode ser vazio.")

    gerenciar_conexao = conn is None
    controle = nullcontext(conn) if conn is not None else get_connection()

    with controle as conexao:
        try:
            with conexao.cursor() as cur:
                cur.execute(
                    """
                        INSERT INTO produto (nome, categoria_id, descricao)
                        VALUES (%s, %s, %s)
                        RETURNING id
                        """,
                    (nome, categoria_id, descricao),
                )
                produto_id = cur.fetchone()[0]  # Pega o ID do produto recém-inserido
                if gerenciar_conexao:
                    conexao.commit()  # Confirma a transação se a conexão foi criada aqui
                logger.info("Produto cadastrado com sucesso: ID %d", produto_id)
                return produto_id

        except psycopg.errors.UniqueViolation as exc:
            if gerenciar_conexao:
                conexao.rollback()  # Reverte a transação se a conexão foi criada aqui
            logger.error("Erro ao cadastrar produto: nome '%s' já existe.", nome)
            raise ErroCadastro(f"Produto com nome '{nome}' já existe.") from exc

        except psycopg.errors.ForeignKeyViolation as exc:
            if gerenciar_conexao:
                conexao.rollback()  # Reverte a transação se a conexão foi criada aqui
            logger.error(
                "Erro ao cadastrar produto: categoria_id '%d' não existe.", categoria_id
            )
            raise ErroCadastro(
                f"Categoria com ID '{categoria_id}' não existe."
            ) from exc


def cadastrar_variante(
    produto_id: int,
    tamanho_id: int,
    cor_id: int,
    sku: str,
    preco: Decimal,
    estoque_atual: int = 0,
    conn: psycopg.Connection | None = None,
) -> int:
    """
    Cadastra uma nova variante de produto no banco de dados.

    Args:
        produto_id (int): ID do produto ao qual a variante pertence.
        tamanho_id (int): ID do tamanho da variante.
        cor_id (int): ID da cor da variante.
        sku (str): SKU único da variante.
        preco (Decimal): Preço da variante.
        estoque_atual (int): Estoque inicial da variante. Padrão é 0.
        conn (psycopg.Connection | None): Conexão opcional já aberta.
            Se omitida, abre e fecha uma conexão própria.

    Returns:
        int: ID da variante cadastrada.
    """
    sku = sku.strip().upper()
    if not sku:
        raise ErroCadastro("O SKU da variante não pode ser vazio.")
    if not isinstance(preco, Decimal):
        raise ErroCadastro("O preço unitário da variante deve ser do tipo Decimal.")
    if preco <= Decimal("0.00"):
        raise ErroCadastro("O preço unitário da variante deve ser maior que zero.")
    if estoque_atual < 0:
        raise ErroCadastro("O estoque atual da variante não pode ser negativo.")

    gerenciar_conexao = conn is None
    controle = nullcontext(conn) if conn is not None else get_connection()

    with controle as conexao:
        try:
            with conexao.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO variante (produto_id, tamanho_id, cor_id, sku, preco, estoque_atual)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (produto_id, tamanho_id, cor_id, sku, preco, estoque_atual),
                )
                variante_id = cur.fetchone()[0]  # Pega o ID da variante recém-inserida
                if gerenciar_conexao:
                    conexao.commit()  # Confirma a transação se a conexão foi criada aqui
                logger.info("Variante cadastrada com sucesso: ID %d", variante_id)
                return variante_id

        except psycopg.errors.UniqueViolation as exc:
            if gerenciar_conexao:
                conexao.rollback()  # Reverte a transação se a conexão foi criada aqui
            if exc.diag.constraint_name == "unica_variante":
                logger.error(
                    "Erro ao cadastrar variante: combinação já existe "
                    "(produto_id=%d, tamanho_id=%d, cor_id=%d).",
                    produto_id,
                    tamanho_id,
                    cor_id,
                )
                raise ErroCadastro(
                    "Já existe uma variante para essa combinação de produto, tamanho e cor."
                ) from exc

            logger.error("Erro ao cadastrar variante: SKU '%s' já existe.", sku)
            raise ErroCadastro(f"Variante com SKU '{sku}' já existe.") from exc

        except psycopg.errors.ForeignKeyViolation as exc:
            if gerenciar_conexao:
                conexao.rollback()  # Reverte a transação se a conexão foi criada aqui
            logger.error(
                "Erro ao cadastrar variante: produto_id '%d', tamanho_id '%d' ou cor_id '%d' não existem.",
                produto_id,
                tamanho_id,
                cor_id,
            )
            raise ErroCadastro(
                f"Produto ID '{produto_id}', Tamanho ID '{tamanho_id}' ou Cor ID '{cor_id}' não existem."
            ) from exc
