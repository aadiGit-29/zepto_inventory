import mysql.connector
import random
from datetime import datetime, timedelta

DB_CONFIG = dict(
    host='localhost',
    user='YOUR_MYSQL_USERNAME',
    password='YOUR_MYSQL_PASSWORD',
    database='zepto_inventory',
    charset='utf8mb4'
)

def seed_sales():
    conn = mysql.connector.connect(**DB_CONFIG)
    cur = conn.cursor(dictionary=True)

    # Get admin user
    cur.execute("SELECT id FROM users LIMIT 1")
    user = cur.fetchone()
    user_id = user['id'] if user else 1

    # Get first 40 products with stock
    cur.execute("SELECT id, name, selling_price, available_quantity FROM products LIMIT 40")
    products = cur.fetchall()
    
    if not products:
        print("No products found.")
        return

    print(f"Seeding sales for {len(products)} products...")

    total_sales = 0
    now = datetime.now()

    # Generate 150 random sales orders over the past 140 days
    for _ in range(150):
        days_ago = random.randint(0, 140)
        sale_date = now - timedelta(days=days_ago, hours=random.randint(0, 8), minutes=random.randint(0, 59))
        
        # Pick 1 to 4 random products for this sale
        num_items = random.randint(1, 4)
        sale_products = random.sample(products, num_items)
        
        total_amount = 0
        items_to_insert = []
        
        for p in sale_products:
            qty = random.randint(1, 5)
            price = float(p['selling_price'])
            total_amount += qty * price
            items_to_insert.append((p['id'], qty, price))
        
        # Insert Sales Order
        cur.execute(
            "INSERT INTO sales_orders (sold_by, sale_date, customer_name, total_amount, notes) VALUES (%s, %s, %s, %s, %s)",
            (user_id, sale_date, f"Walk-in Customer {random.randint(100, 999)}", total_amount, "Seeded sale")
        )
        so_id = cur.lastrowid
        
        # Insert items
        for pid, qty, price in items_to_insert:
            cur.execute(
                "INSERT INTO sales_order_items (sales_order_id, product_id, quantity, unit_price) VALUES (%s, %s, %s, %s)",
                (so_id, pid, qty, price)
            )
            
        total_sales += 1

    conn.commit()
    cur.close()
    conn.close()
    print(f"Successfully generated {total_sales} random sales orders over the past ~5 months.")

if __name__ == '__main__':
    seed_sales()
