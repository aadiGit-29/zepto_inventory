"""
import_data.py — Seeds the database with Zepto CSV data + default admin user
Run once after db_setup.sql has been executed.
"""
import csv, os, sys, math, random
import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash

if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')


# ── Config ──────────────────────────────────────────────────
DB_CONFIG = dict(
    host     = 'localhost',
    user     = 'YOUR_MYSQL_USERNAME',
    password = 'YOUR_MYSQL_PASSWORD',
    database = 'zepto_inventory',
    charset  = 'utf8mb4'
)

CSV_PATH = os.path.join(os.path.dirname(__file__), '..', 'zepto_v2.csv')

# ── Helpers ──────────────────────────────────────────────────
def get_conn():
    return mysql.connector.connect(**DB_CONFIG)


def run(conn, sql, args=(), commit=False):
    cur = conn.cursor(dictionary=True)
    cur.execute(sql, args)
    if commit:
        conn.commit()
        return cur.lastrowid
    return cur.fetchall()


# ── Sample Suppliers ─────────────────────────────────────────
SUPPLIERS = [
    ('FreshMart Distributors',  'Rajesh Kumar',  '+91-9876543210', 'rajesh@freshmart.in',    'Mumbai, Maharashtra'),
    ('GreenLeaf Wholesale',     'Priya Sharma',  '+91-9765432109', 'priya@greenleaf.in',     'Pune, Maharashtra'),
    ('QuickStock Pvt Ltd',      'Amit Patel',    '+91-9654321098', 'amit@quickstock.in',     'Ahmedabad, Gujarat'),
    ('NatureFarm Supplies',     'Sunita Reddy',  '+91-9543210987', 'sunita@naturefarm.in',   'Hyderabad, Telangana'),
    ('AgroFresh Trading Co.',   'Vijay Singh',   '+91-9432109876', 'vijay@agrofresh.in',     'Delhi, NCR'),
    ('SuperValue Goods',        'Meena Joshi',   '+91-9321098765', 'meena@supervalue.in',    'Bengaluru, Karnataka'),
]

# ── Default Users ─────────────────────────────────────────────
USERS = [
    ('admin',   'Admin@123',    'System Administrator', 'admin@zepto-ims.com',    'admin'),
    ('manager', 'Manager@123',  'Store Manager',        'manager@zepto-ims.com',  'manager'),
    ('staff1',  'Staff@123',    'Inventory Staff',      'staff1@zepto-ims.com',   'staff'),
]


def seed():
    print("🔌 Connecting to MySQL…")
    conn = get_conn()
    print("✅ Connected!\n")

    # ── Users ──────────────────────────────────────────────
    print("👤 Creating default users…")
    for username, password, full_name, email, role in USERS:
        try:
            pw_hash = generate_password_hash(password)
            run(conn,
                'INSERT IGNORE INTO users (username, password_hash, full_name, email, role) VALUES (%s,%s,%s,%s,%s)',
                (username, pw_hash, full_name, email, role), commit=True)
            print(f"   ✓ {role.capitalize()}: {username} / {password}")
        except Error as e:
            print(f"   ✗ {username}: {e}")

    # ── Suppliers ──────────────────────────────────────────
    print("\n🚚 Inserting suppliers…")
    sup_ids = {}
    for name, contact, phone, email, addr in SUPPLIERS:
        sid = run(conn,
                  'INSERT IGNORE INTO suppliers (name,contact_name,phone,email,address) VALUES (%s,%s,%s,%s,%s)',
                  (name, contact, phone, email, addr), commit=True)
        row = run(conn, 'SELECT id FROM suppliers WHERE name=%s', (name,))
        if row:
            sup_ids[name] = row[0]['id']
    print(f"   ✓ {len(sup_ids)} suppliers ready")

    # ── Read CSV ───────────────────────────────────────────
    print("\n📂 Reading CSV…")
    if not os.path.exists(CSV_PATH):
        print(f"   ✗ CSV not found at {CSV_PATH}")
        conn.close()
        return

    with open(CSV_PATH, encoding='latin-1') as f:
        reader = csv.DictReader(f)
        rows   = list(reader)
    print(f"   ✓ {len(rows)} rows loaded")

    # ── Categories ─────────────────────────────────────────
    print("\n🏷  Inserting categories…")
    categories = sorted(set(r['Category'].strip() for r in rows if r['Category'].strip()))
    cat_ids = {}
    for cat in categories:
        cid = run(conn, 'INSERT IGNORE INTO categories (name) VALUES (%s)', (cat,), commit=True)
        row = run(conn, 'SELECT id FROM categories WHERE name=%s', (cat,))
        if row:
            cat_ids[cat] = row[0]['id']
    print(f"   ✓ {len(cat_ids)} categories")

    # ── Products ───────────────────────────────────────────
    print("\n📦 Inserting products…")
    sup_list     = list(sup_ids.values())
    inserted     = 0
    skipped      = 0
    seen_names   = set()

    for r in rows:
        cat_name = r['Category'].strip()
        name     = r['name'].strip()
        if not name or not cat_name:
            skipped += 1
            continue

        # de-duplicate by name within same category
        key = f"{cat_name}||{name}"
        if key in seen_names:
            skipped += 1
            continue
        seen_names.add(key)

        cat_id  = cat_ids.get(cat_name)
        if not cat_id:
            skipped += 1
            continue

        try:
            mrp      = float(r.get('mrp') or 0) / 100        # CSV stores paise
            disc     = float(r.get('discountPercent') or 0)
            sell     = float(r.get('discountedSellingPrice') or 0) / 100
            qty_avl  = int(float(r.get('availableQuantity') or 0))
            wt       = float(r.get('weightInGms') or 0)
            qty      = int(float(r.get('quantity') or 1))
            oos      = 1 if str(r.get('outOfStock', 'FALSE')).upper() == 'TRUE' else 0

            # Reorder level — random between 5–20 for realism
            reorder_level = random.randint(5, 20)
            sup_id        = random.choice(sup_list)

            pid = run(conn, '''
                INSERT INTO products
                  (name, category_id, supplier_id, mrp, discount_percent, selling_price,
                   weight_gms, available_quantity, reorder_level, unit, out_of_stock)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON DUPLICATE KEY UPDATE name=name
            ''', (name, cat_id, sup_id, mrp, disc, sell,
                  wt, qty_avl * qty, reorder_level, 'unit', oos), commit=True)
            if pid:
                inserted += 1
        except (ValueError, TypeError) as e:
            skipped += 1
            continue

    print(f"   ✓ {inserted} products inserted, {skipped} skipped")

    # ── Stock movements for initial stock ──────────────────
    print("\n📊 Creating initial stock movements…")
    products = run(conn, 'SELECT id, available_quantity FROM products WHERE available_quantity > 0')
    admin_id = run(conn, 'SELECT id FROM users WHERE username="admin"')
    admin_id = admin_id[0]['id'] if admin_id else 1
    mv_count = 0
    for p in products:
        run(conn, '''
            INSERT IGNORE INTO stock_movements
              (product_id, movement_type, quantity_change, quantity_after,
               reference_type, performed_by, notes)
            VALUES (%s, 'adjustment', %s, %s, 'initial_import', %s, 'Initial stock from Zepto dataset')
        ''', (p['id'], p['available_quantity'], p['available_quantity'], admin_id), commit=True)
        mv_count += 1

    print(f"   ✓ {mv_count} stock movements created")

    conn.close()
    print("\n🎉 Database seeded successfully!")
    print("\nLogin credentials:")
    print("─" * 35)
    for username, password, full_name, _, role in USERS:
        print(f"  {role.capitalize():10}  {username:10}  /  {password}")
    print("─" * 35)
    print("Open: http://127.0.0.1:5000")


if __name__ == '__main__':
    seed()
