# PDV Core

[![Testes Automatizados](https://github.com/Alexsandro-coder/pdv-core/actions/workflows/tests.yml/badge.svg)](https://github.com/Alexsandro-coder/pdv-core/actions/workflows/tests.yml)

Núcleo transacional de Ponto de Venda (PDV) e controle de estoque desenvolvido em **Python** e **PostgreSQL**, projetado com foco em integridade financeira, controle de concorrência sob alta disputa e testes automatizados de integração.

---

## Decisões de Arquitetura e Engenharia

* **Bloqueio Pessimista (`FOR UPDATE`):** Durante o fechamento de uma venda, as linhas das variantes consultadas no estoque são bloqueadas no PostgreSQL até o fim da transação. Isso impede condições de corrida (*race conditions*) e garante que dois caixas simultâneos nunca vendam a mesma última unidade.
* **Prevenção de *Deadlock* por Ordenação Determinística:** Antes de adquirir os bloqueios no banco, os itens do carrinho são ordenados alfabeticamente pelo `SKU`. Ao garantir que todas as transações bloqueiem recursos na mesma ordem, elimina-se o risco de *deadlock* cruzado entre transações concorrentes.
* **Atomicidade Transacional (`COMMIT` / `ROLLBACK`):** A baixa de estoque, o registro da venda e a gravação dos itens ocorrem em uma única unidade atômica. Qualquer falha de validação ou saldo insuficiente em um item intermediário reverte integralmente a operação.
* **Injeção Opcional de Conexão (`contextlib.nullcontext`):** As consultas de catálogo (`catalogo.py`) aceitam opcionalmente uma conexão `psycopg.Connection` externa (`conn: psycopg.Connection | None = None`), permitindo operar de forma autônoma (abrindo e fechando a própria conexão) ou participar de transações maiores sem encerrar a conexão antes do `COMMIT`.
* **Precisão Financeira e Segurança:** Cálculos monetários utilizam `decimal.Decimal` (eliminando erros de ponto flutuante) e todas as consultas SQL empregam parâmetros (`%s`) via `psycopg` para prevenção contra *SQL Injection*.
* **Núcleo Genérico (`src/pdv_core/`):** O motor de vendas e estoque opera estritamente sobre identificadores únicos (`SKU`), quantidades inteiras e valores monetários (`Decimal`). Ele não possui acoplamento com regras específicas de vestuário, podendo atender outros segmentos de varejo sem alterar a lógica de bloqueio ou transação.
* **Configuração de Domínio — Loja de Roupas (`schema/`):** As tabelas `categoria`, `cor`, `tamanho`, `produto` e `variante` (bem como os dados de `schema/seed.sql`, como `CAL-JEANS-G-VM`) estruturam um catálogo de confecção com grade de tamanhos e cores para demonstrar o funcionamento prático do sistema.

---

## Stack Tecnológica

* **Linguagem:** Python 3.14+
* **Banco de Dados:** PostgreSQL 16 (`psycopg` 3 com `dict_row`)
* **Gerenciamento de Pacotes e Ambiente:** `uv`
* **Testes e Qualidade:** `pytest`, `threading.Barrier`, `ThreadPoolExecutor`
* **CI/CD:** GitHub Actions com container de serviço PostgreSQL
* **Infraestrutura Local:** Docker e Docker Compose (`postgres:16-alpine`)

---

## Estrutura do Projeto

```text
pdv-core/
├── .github/
│   └── workflows/
│       └── tests.yml        # Pipeline CI executando pytest contra PostgreSQL 16
├── schema/
│   ├── schema.sql           # DDL das tabelas, chaves estrangeiras e restrições UNIQUE
│   └── seed.sql             # Carga inicial idempotente de categorias, produtos e SKUs
├── src/
│   └── pdv_core/
│       ├── __init__.py
│       ├── db.py            # Gerenciamento de conexão via DATABASE_URL
│       ├── catalogo.py      # Consultas ordenadas de produtos e variantes por SKU
│       └── vendas.py        # Motor transacional de vendas e controle de concorrência
├── tests/
│   ├── conftest.py          # Fixtures de isolamento e limpeza transacional entre testes
│   ├── test_catalogo.py     # Testes de integração de listagem e busca por SKU
│   └── test_vendas.py       # Testes de fluxo feliz, rollback, borda e concorrência
├── .env.example             # Modelo de variáveis de ambiente
├── docker-compose.yml       # Serviço PostgreSQL 16 para desenvolvimento e testes locais
└── pyproject.toml           # Metadados e dependências do projeto
```

---

## Como Executar Localmente

### 1. Pré-requisitos

* Python 3.14 ou superior
* [uv](https://docs.astral.sh/uv/) instalado
* Docker e Docker Compose (ou uma instância local ativa do PostgreSQL 16)

### 2. Instalação e Configuração

```bash
# Clonar o repositório
git clone https://github.com/Alexsandro-coder/pdv-core.git
cd pdv-core

# Sincronizar dependências e ambiente virtual
uv sync

# Subir o container PostgreSQL 16 em segundo plano
docker compose up -d

# Configurar variável de conexão com o banco
cp .env.example .env
```

Edite o arquivo `.env` informando a URL do seu banco PostgreSQL local:

```env
DATABASE_URL=postgresql://usuario:senha@localhost:5432/pdv_db
```

### 3. Criar Tabelas e Popular Dados Iniciais

```bash
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f schema/schema.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f schema/seed.sql
```

---

## Suíte de Testes Automatizados e CI

A suíte de integração valida o comportamento real contra o PostgreSQL (sem *mocks* de banco de dados), isolando o estado entre execuções via *fixtures* no `conftest.py`:

### Módulo de Vendas (`tests/test_vendas.py`)

1. **Fluxo principal de venda:** baixa exata de estoque, cálculo do valor total com `Decimal` e persistência do cabeçalho e itens da venda.
2. **Atomicidade e `ROLLBACK`:** tentativa de venda com múltiplos itens onde o segundo item excede o estoque disponível, comprovando a reversão completa do primeiro item.
3. **Validação parametrizada de entradas (`@pytest.mark.parametrize`):** rejeição de forma de pagamento vazia, carrinho vazio, quantidade zerada e SKU inexistente.
4. **Bloqueio de variante inativa:** tentativa de registrar venda com SKU desativado (`ativo = FALSE`), validando a exceção `ErroVenda` e garantindo que nenhuma venda é gravada ou tem estoque alterado.
5. **Simulação de concorrência real (`threading.Barrier`):** duas *threads* sincronizadas no mesmo milissegundo disputando 6 unidades cada de um SKU com 10 unidades disponíveis, provando que apenas uma transação conclui e o saldo final permanece consistente em 4 unidades.

### Módulo de Catálogo (`tests/test_catalogo.py`)

6. **Listagem ativa ordenada:** retorno determinístico (`ORDER BY`) de todas as variantes ativas cadastradas no banco, com asserção explícita da ordenação por produto, tamanho e cor.
7. **Filtragem de itens inativos:** omissão automática de variantes com `ativo = FALSE` na listagem do catálogo.
8. **Consulta detalhada por SKU:** recuperação completa de dados da variante ativa (produto, tamanho, cor, estoque atual e preço em `Decimal`).
9. **Consulta de SKU inexistente ou inativo:** retorno seguro de `None` tanto para códigos inexistentes quanto para variantes desativadas.

Para executar a suíte localmente:

```bash
uv run pytest -v

```

A cada `push` ou `pull_request` na branch `main`, o **GitHub Actions** sobe automaticamente um container PostgreSQL limpo, aplica `schema.sql` e `seed.sql` e executa toda a suíte.

---

## Rastreabilidade das Regras de Negócio (`RN-01` a `RN-11`)

| ID | Regra de Negócio | Comportamento Esperado | Status | Teste Automatizado / Módulo |
| :--- | :--- | :--- | :--- | :--- |
| **RN-01** | Venda não aceita variante sem estoque suficiente | Venda recusada e estoque intacto | **Coberto** | `test_registrar_venda_estoque_insuficiente_faz_rollback` / `test_concorrencia_venda_mesmo_estoque` |
| **RN-02** | Venda baixa o estoque de cada variante vendida | `estoque_final = estoque_inicial - quantidade` | **Coberto** | `test_registrar_venda_sucesso` |
| **RN-03** | Cancelamento devolve o estoque de cada variante | Estoque retorna ao valor anterior à venda | **Planejado** | Módulo de cancelamento de venda |
| **RN-04** | Cancelamento não ocorre duas vezes na mesma venda | Segunda tentativa de cancelamento é recusada | **Planejado** | Módulo de cancelamento de venda |
| **RN-05** | Total da venda é a soma dos itens menos o desconto | Total gravado bate exatamente com o cálculo (`Decimal`) | **Parcial** | `test_registrar_venda_sucesso` (soma validada; desconto planejado) |
| **RN-06** | Desconto não pode deixar o total negativo | Desconto maior que a soma dos itens é recusado | **Planejado** | Regras de desconto em `vendas.py` |
| **RN-07** | Variante inativa não entra em venda nova | Venda contendo variante inativa é recusada e catálogo oculta inativos | **Coberto** | `test_registrar_venda_variante_inativa_recusa_venda` (`test_vendas.py`) / `test_listar_variantes_ativas_nao_retorna_inativa` (`test_catalogo.py`) |
| **RN-08** | Variante inativa mantém o histórico de vendas | Relatórios e vendas anteriores permanecem íntegros | **Planejado** | Testes de integridade histórica |
| **RN-09** | Tamanho e cor fora da lista são recusados | Cadastro barrado por chave estrangeira / restrição | **Planejado** | Módulo de cadastro (`cadastro.py`) |
| **RN-10** | Venda é atômica (tudo ou nada) | Falha intermediária executa `ROLLBACK` sem venda parcial | **Coberto** | `test_registrar_venda_estoque_insuficiente_faz_rollback` |
| **RN-11** | Venda sem itens não é permitida | Tentativa de registrar carrinho vazio é recusada | **Coberto** | `test_registrar_venda_entradas_invalidas` |