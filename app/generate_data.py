from __future__ import annotations

import csv
import random
from pathlib import Path
from datetime import datetime, timedelta
from faker import Faker

fake = Faker("pt_BR")
random.seed(42)
Faker.seed(42)

RAW_DIR = Path("data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)

NUM_CUSTOMERS = 3000
NUM_PRODUCTS = 300
NUM_ORDERS = 10000
NUM_ORDER_ITEMS = 20000

CATEGORIES = ["Eletrônicos", "Livros", "Moda", "Casa", "Esportes", "Beleza", "Brinquedos", "Alimentos"]
STATUSES = ["delivered", "processing", "cancelled", "returned", "shipped"]


def generate_customers() -> list[dict]:
    print("Gerando customers.csv...")
    customers = []
    for i in range(1, NUM_CUSTOMERS + 1):
        customers.append({
            "customer_id": i,
            "customer_name": fake.name(),
            "city": fake.city(),
            "state": fake.estado_sigla(),
            "signup_date": fake.date_between(start_date="-3y", end_date="today").strftime("%Y-%m-%d"),
        })

    with open(RAW_DIR / "customers.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=customers[0].keys())
        writer.writeheader()
        writer.writerows(customers)

    print(f"  {len(customers)} registros gerados.")
    return customers


def generate_products() -> list[dict]:
    print("Gerando products.csv...")
    products = []
    for i in range(1, NUM_PRODUCTS + 1):
        category = random.choice(CATEGORIES)
        products.append({
            "product_id": i,
            "product_name": fake.catch_phrase(),
            "category": category,
            "price": round(random.uniform(9.90, 4999.90), 2),
        })

    with open(RAW_DIR / "products.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=products[0].keys())
        writer.writeheader()
        writer.writerows(products)

    print(f"  {len(products)} registros gerados.")
    return products


def generate_orders(customer_ids: list[int]) -> list[dict]:
    print("Gerando orders.csv...")
    orders = []
    for i in range(1, NUM_ORDERS + 1):
        orders.append({
            "order_id": i,
            "customer_id": random.choice(customer_ids),
            "order_date": fake.date_between(start_date="-2y", end_date="today").strftime("%Y-%m-%d"),
            "status": random.choice(STATUSES),
        })

    with open(RAW_DIR / "orders.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=orders[0].keys())
        writer.writeheader()
        writer.writerows(orders)

    print(f"  {len(orders)} registros gerados.")
    return orders


def generate_order_items(order_ids: list[int], product_ids: list[int], products: list[dict]) -> list[dict]:
    print("Gerando order_items.csv...")
    price_map = {p["product_id"]: p["price"] for p in products}
    items = []
    for i in range(1, NUM_ORDER_ITEMS + 1):
        product_id = random.choice(product_ids)
        items.append({
            "order_item_id": i,
            "order_id": random.choice(order_ids),
            "product_id": product_id,
            "quantity": random.randint(1, 10),
            "unit_price": price_map[product_id],
        })

    with open(RAW_DIR / "order_items.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=items[0].keys())
        writer.writeheader()
        writer.writerows(items)

    print(f"  {len(items)} registros gerados.")
    return items


def main() -> None:
    print("=== Geração de dados fake ===\n")
    customers = generate_customers()
    products = generate_products()
    orders = generate_orders([c["customer_id"] for c in customers])
    generate_order_items(
        [o["order_id"] for o in orders],
        [p["product_id"] for p in products],
        products,
    )
    print("\nTodos os arquivos gerados em data/raw/")


if __name__ == "__main__":
    main()
