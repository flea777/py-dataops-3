# ETL E-commerce — Pipeline Batch com Dados Fake

Pipeline ETL em lote simulando processamento de dados de e-commerce.

## Tecnologias
- Python 3.11+
- Faker
- pandas
- DuckDB

## Estrutura

```
etl-ecommerce/
├── data/
│   └── raw/               ← CSVs gerados (não versionados)
├── app/
│   ├── generate_data.py   ← geração dos dados fake
│   └── etl_pipeline.py    ← extração, transformação e carga
├── ecommerce.duckdb        ← banco local (não versionado)
├── requirements.txt
├── .gitignore
└── README.md
```

## Como executar

```bash
# 1. Criar e ativar ambiente virtual
python -m venv .venv
source .venv/bin/activate   # Linux/Mac
.venv\Scripts\activate      # Windows

# 2. Instalar dependências
pip install -r requirements.txt

# 3. Gerar os dados fake
python app/generate_data.py

# 4. Executar o pipeline ETL
python app/etl_pipeline.py
```

## Dados gerados
| Arquivo | Registros |
|---|---|
| customers.csv | 3.000 |
| products.csv | 300 |
| orders.csv | 10.000 |
| order_items.csv | 20.000 |

## Tabelas no DuckDB
| Tabela | Tipo |
|---|---|
| raw_customers / raw_products / raw_orders / raw_order_items | Brutas |
| treated_orders | Tratada e consolidada |
| analytics_orders | Analítica final (sem cancelados) |

## Consultas respondidas
1. Faturamento total por mês
2. Faturamento por categoria
3. Quantidade de pedidos por estado
4. Ticket médio por cliente
5. Top 10 produtos mais vendidos
