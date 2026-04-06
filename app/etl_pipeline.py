from __future__ import annotations

import duckdb
import pandas as pd
from pathlib import Path

RAW_DIR = Path("data/raw")
DB_PATH = "ecommerce.duckdb"


# ─────────────────────────────────────────
# EXTRAÇÃO
# ─────────────────────────────────────────

def extract() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    print("=== EXTRAÇÃO ===")

    customers = pd.read_csv(RAW_DIR / "customers.csv")
    products = pd.read_csv(RAW_DIR / "products.csv")
    orders = pd.read_csv(RAW_DIR / "orders.csv")
    order_items = pd.read_csv(RAW_DIR / "order_items.csv")

    print(f"  customers:   {len(customers):>6} registros")
    print(f"  products:    {len(products):>6} registros")
    print(f"  orders:      {len(orders):>6} registros")
    print(f"  order_items: {len(order_items):>6} registros")

    return customers, products, orders, order_items


# ─────────────────────────────────────────
# TRANSFORMAÇÃO
# ─────────────────────────────────────────

def transform(
    customers: pd.DataFrame,
    products: pd.DataFrame,
    orders: pd.DataFrame,
    order_items: pd.DataFrame,
) -> pd.DataFrame:
    print("\n=== TRANSFORMAÇÃO ===")

    # Ajuste de tipos
    customers["signup_date"] = pd.to_datetime(customers["signup_date"])
    orders["order_date"] = pd.to_datetime(orders["order_date"])
    order_items["quantity"] = order_items["quantity"].astype(int)
    order_items["unit_price"] = order_items["unit_price"].astype(float)
    products["price"] = products["price"].astype(float)

    # Remoção de nulos
    before = len(order_items)
    order_items = order_items.dropna()
    orders = orders.dropna()
    customers = customers.dropna()
    products = products.dropna()
    print(f"  Nulos removidos: {before - len(order_items)} linhas em order_items")

    # Cálculo de valor total por item
    order_items["total_price"] = order_items["quantity"] * order_items["unit_price"]
    print("  Coluna total_price calculada em order_items")

    # Junção entre tabelas → base consolidada
    df = (
        order_items
        .merge(orders, on="order_id", how="left")
        .merge(customers, on="customer_id", how="left")
        .merge(products, on="product_id", how="left")
    )

    # Colunas derivadas úteis para análise
    df["order_year_month"] = df["order_date"].dt.to_period("M").astype(str)

    print(f"  Base consolidada: {len(df)} registros, {df.shape[1]} colunas")

    return df, customers, products, orders, order_items


# ─────────────────────────────────────────
# CARGA
# ─────────────────────────────────────────

def load(
    df_consolidated: pd.DataFrame,
    customers: pd.DataFrame,
    products: pd.DataFrame,
    orders: pd.DataFrame,
    order_items: pd.DataFrame,
) -> duckdb.DuckDBPyConnection:
    print("\n=== CARGA ===")

    con = duckdb.connect(DB_PATH)

    # Tabelas brutas
    con.execute("DROP TABLE IF EXISTS raw_customers")
    con.execute("DROP TABLE IF EXISTS raw_products")
    con.execute("DROP TABLE IF EXISTS raw_orders")
    con.execute("DROP TABLE IF EXISTS raw_order_items")

    con.execute("CREATE TABLE raw_customers AS SELECT * FROM customers")
    con.execute("CREATE TABLE raw_products AS SELECT * FROM products")
    con.execute("CREATE TABLE raw_orders AS SELECT * FROM orders")
    con.execute("CREATE TABLE raw_order_items AS SELECT * FROM order_items")
    print("  Tabelas brutas criadas: raw_customers, raw_products, raw_orders, raw_order_items")

    # Tabela tratada
    con.execute("DROP TABLE IF EXISTS treated_orders")
    con.execute("CREATE TABLE treated_orders AS SELECT * FROM df_consolidated")
    print("  Tabela tratada criada: treated_orders")

    # Tabela analítica final
    con.execute("DROP TABLE IF EXISTS analytics_orders")
    con.execute("""
        CREATE TABLE analytics_orders AS
        SELECT
            order_id,
            customer_id,
            customer_name,
            state,
            city,
            order_date,
            order_year_month,
            status,
            product_id,
            product_name,
            category,
            quantity,
            unit_price,
            total_price
        FROM treated_orders
        WHERE status != 'cancelled'
    """)
    print("  Tabela analítica criada: analytics_orders (pedidos não cancelados)")

    return con


# ─────────────────────────────────────────
# CONSULTAS ANALÍTICAS
# ─────────────────────────────────────────

def run_queries(con: duckdb.DuckDBPyConnection) -> None:
    print("\n=== CONSULTAS ANALÍTICAS ===\n")

    print("── 1. Faturamento total por mês ──────────────────────────")
    result = con.execute("""
        SELECT
            order_year_month AS mes,
            ROUND(SUM(total_price), 2) AS faturamento_total
        FROM analytics_orders
        GROUP BY mes
        ORDER BY mes
    """).df()
    print(result.to_string(index=False))

    print("\n── 2. Faturamento por categoria ──────────────────────────")
    result = con.execute("""
        SELECT
            category AS categoria,
            ROUND(SUM(total_price), 2) AS faturamento_total,
            COUNT(*) AS total_itens
        FROM analytics_orders
        GROUP BY categoria
        ORDER BY faturamento_total DESC
    """).df()
    print(result.to_string(index=False))

    print("\n── 3. Quantidade de pedidos por estado ───────────────────")
    result = con.execute("""
        SELECT
            state AS estado,
            COUNT(DISTINCT order_id) AS total_pedidos
        FROM analytics_orders
        GROUP BY estado
        ORDER BY total_pedidos DESC
    """).df()
    print(result.to_string(index=False))

    print("\n── 4. Ticket médio por cliente (top 20) ──────────────────")
    result = con.execute("""
        SELECT
            customer_id,
            customer_name,
            COUNT(DISTINCT order_id) AS total_pedidos,
            ROUND(SUM(total_price) / COUNT(DISTINCT order_id), 2) AS ticket_medio
        FROM analytics_orders
        GROUP BY customer_id, customer_name
        ORDER BY ticket_medio DESC
        LIMIT 20
    """).df()
    print(result.to_string(index=False))

    print("\n── 5. Top 10 produtos mais vendidos ──────────────────────")
    result = con.execute("""
        SELECT
            product_id,
            product_name,
            category,
            SUM(quantity) AS total_vendido,
            ROUND(SUM(total_price), 2) AS receita_total
        FROM analytics_orders
        GROUP BY product_id, product_name, category
        ORDER BY total_vendido DESC
        LIMIT 10
    """).df()
    print(result.to_string(index=False))

    print(f"\nBanco salvo em: {DB_PATH}")


# ─────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────

def main() -> None:
    customers, products, orders, order_items = extract()
    df_consolidated, customers, products, orders, order_items = transform(
        customers, products, orders, order_items
    )
    con = load(df_consolidated, customers, products, orders, order_items)
    run_queries(con)
    con.close()
    print("\nPipeline ETL concluído com sucesso!")


if __name__ == "__main__":
    main()
