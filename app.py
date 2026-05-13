"""
Zepto Inventory & Stock Management System
Flask Application — Main Entry Point
"""
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from functools import wraps
import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config
import csv, os, math
from datetime import datetime, date

app = Flask(__name__)
app.config.from_object(Config)
app.secret_key = Config.SECRET_KEY


# ─────────────────────────────────────────────────────────
# DB HELPERS
# ─────────────────────────────────────────────────────────
def get_db():
    try:
        conn = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DB,
            charset='utf8mb4'
        )
        return conn
    except Error as e:
        print(f"[DB ERROR] {e}")
        return None


def query_db(sql, args=(), one=False, commit=False):
    conn = get_db()
    if not conn:
        return None
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(sql, args)
        if commit:
            conn.commit()
            return cur.lastrowid
        rv = cur.fetchone() if one else cur.fetchall()
        return rv
    except Error as e:
        print(f"[QUERY ERROR] {e}")
        conn.rollback()
        return None
    finally:
        cur.close()
        conn.close()


def execute_many(sql, data_list):
    conn = get_db()
    if not conn:
        return False
    cur = conn.cursor(dictionary=True)
    try:
        cur.executemany(sql, data_list)
        conn.commit()
        return True
    except Error as e:
        print(f"[EXECUTEMANY ERROR] {e}")
        conn.rollback()
        return False
    finally:
        cur.close()
        conn.close()


# ─────────────────────────────────────────────────────────
# AUTH DECORATORS
# ─────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in first.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def roles_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if session.get('role') not in roles:
                flash('Access denied.', 'danger')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return decorated
    return decorator


# ─────────────────────────────────────────────────────────
# AUTH ROUTES
# ─────────────────────────────────────────────────────────
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = query_db('SELECT * FROM users WHERE username=%s AND is_active=1', (username,), one=True)
        if user and check_password_hash(user['password_hash'], password):
            session['user_id']   = user['id']
            session['username']  = user['username']
            session['full_name'] = user['full_name']
            session['role']      = user['role']
            flash(f'Welcome back, {user["full_name"]}!', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid username or password.', 'danger')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('login'))


# ─────────────────────────────────────────────────────────
# DASHBOARD
# ─────────────────────────────────────────────────────────
@app.route('/dashboard')
@login_required
def dashboard():
    total_products  = query_db('SELECT COUNT(*) AS c FROM products', one=True)['c']
    total_categories = query_db('SELECT COUNT(*) AS c FROM categories', one=True)['c']
    low_stock       = query_db('SELECT COUNT(*) AS c FROM products WHERE available_quantity <= reorder_level', one=True)['c']
    out_of_stock    = query_db('SELECT COUNT(*) AS c FROM products WHERE out_of_stock=1 OR available_quantity=0', one=True)['c']
    total_suppliers = query_db('SELECT COUNT(*) AS c FROM suppliers', one=True)['c']

    # Inventory value
    inv_val = query_db('SELECT SUM(selling_price * available_quantity) AS v FROM products', one=True)
    inventory_value = round(inv_val['v'] or 0, 2)

    # Recent sales
    recent_sales = query_db('''SELECT so.id, so.sale_date, so.customer_name, so.total_amount, u.full_name AS sold_by
                               FROM sales_orders so LEFT JOIN users u ON so.sold_by=u.id
                               ORDER BY so.sale_date DESC LIMIT 5''')

    # Recent purchases
    recent_purchases = query_db('''SELECT po.id, po.order_date, po.status, po.total_amount, s.name AS supplier
                                   FROM purchase_orders po LEFT JOIN suppliers s ON po.supplier_id=s.id
                                   ORDER BY po.order_date DESC LIMIT 5''')

    # Low-stock products
    low_stock_products = query_db('''SELECT p.id, p.name, p.available_quantity, p.reorder_level, c.name AS category
                                     FROM products p JOIN categories c ON p.category_id=c.id
                                     WHERE p.available_quantity <= p.reorder_level
                                     ORDER BY p.available_quantity ASC LIMIT 8''')

    # Top categories by total stock quantity
    top_categories = query_db('''SELECT c.name, COALESCE(SUM(p.available_quantity), 0) AS cnt
                                 FROM categories c LEFT JOIN products p ON p.category_id=c.id
                                 GROUP BY c.id ORDER BY cnt DESC LIMIT 10''')

    # Sales last 7 days
    sales_trend = query_db('''SELECT DATE(sale_date) AS d, SUM(total_amount) AS total
                              FROM sales_orders WHERE sale_date >= DATE_SUB(CURDATE(),INTERVAL 7 DAY)
                              GROUP BY DATE(sale_date) ORDER BY d''')

    return render_template('dashboard.html',
                           total_products=total_products,
                           total_categories=total_categories,
                           low_stock=low_stock,
                           out_of_stock=out_of_stock,
                           total_suppliers=total_suppliers,
                           inventory_value=inventory_value,
                           recent_sales=recent_sales or [],
                           recent_purchases=recent_purchases or [],
                           low_stock_products=low_stock_products or [],
                           top_categories=top_categories or [],
                           sales_trend=sales_trend or [])


# ─────────────────────────────────────────────────────────
# PRODUCTS
# ─────────────────────────────────────────────────────────
@app.route('/products')
@login_required
def products():
    search   = request.args.get('search', '')
    cat_id   = request.args.get('category', '')
    stock_f  = request.args.get('stock_filter', '')
    page     = int(request.args.get('page', 1))
    per_page = 20

    conditions = []
    params     = []

    if search:
        conditions.append('(p.name LIKE %s OR p.sku LIKE %s)')
        params += [f'%{search}%', f'%{search}%']
    if cat_id:
        conditions.append('p.category_id=%s')
        params.append(cat_id)
    if stock_f == 'low':
        conditions.append('p.available_quantity <= p.reorder_level')
    elif stock_f == 'out':
        conditions.append('(p.out_of_stock=1 OR p.available_quantity=0)')
    elif stock_f == 'ok':
        conditions.append('p.available_quantity > p.reorder_level AND p.out_of_stock=0')

    where = 'WHERE ' + ' AND '.join(conditions) if conditions else ''

    total_count = query_db(f'SELECT COUNT(*) AS c FROM products p {where}', params, one=True)['c']
    total_pages = math.ceil(total_count / per_page) if total_count else 1
    offset      = (page - 1) * per_page

    products_list = query_db(f'''
        SELECT p.*, c.name AS category_name, s.name AS supplier_name
        FROM products p
        LEFT JOIN categories c ON p.category_id=c.id
        LEFT JOIN suppliers  s ON p.supplier_id=s.id
        {where}
        ORDER BY p.name ASC
        LIMIT %s OFFSET %s
    ''', params + [per_page, offset])

    categories = query_db('SELECT * FROM categories ORDER BY name')
    return render_template('products.html',
                           products=products_list or [],
                           categories=categories or [],
                           search=search, cat_id=cat_id, stock_f=stock_f,
                           page=page, total_pages=total_pages, total_count=total_count)


@app.route('/products/add', methods=['GET', 'POST'])
@login_required
@roles_required('admin', 'manager')
def add_product():
    categories = query_db('SELECT * FROM categories ORDER BY name')
    suppliers  = query_db('SELECT * FROM suppliers ORDER BY name')
    if request.method == 'POST':
        f = request.form
        pid = query_db('''INSERT INTO products
            (name, category_id, supplier_id, sku, mrp, discount_percent, selling_price,
             weight_gms, available_quantity, reorder_level, unit, out_of_stock, expiry_date, description)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)''',
            (f['name'], f['category_id'], f.get('supplier_id') or None,
             f.get('sku') or None,
             float(f.get('mrp') or 0), float(f.get('discount_percent') or 0),
             float(f.get('selling_price') or 0), float(f.get('weight_gms') or 0),
             int(f.get('available_quantity') or 0), int(f.get('reorder_level') or 10),
             f.get('unit','unit'), 1 if f.get('out_of_stock') else 0,
             f.get('expiry_date') or None, f.get('description','')),
            commit=True)
        if pid:
            # Stock movement
            qty = int(f.get('available_quantity') or 0)
            if qty:
                query_db('''INSERT INTO stock_movements
                    (product_id, movement_type, quantity_change, quantity_after, reference_type, performed_by, notes)
                    VALUES (%s,'adjustment',%s,%s,'initial_stock',%s,'Initial stock entry')''',
                    (pid, qty, qty, session['user_id']), commit=True)
            flash('Product added successfully!', 'success')
            return redirect(url_for('products'))
        flash('Error adding product.', 'danger')
    return render_template('product_form.html', categories=categories, suppliers=suppliers,
                           product=None, title='Add Product')


@app.route('/products/edit/<int:pid>', methods=['GET', 'POST'])
@login_required
@roles_required('admin', 'manager')
def edit_product(pid):
    product    = query_db('SELECT * FROM products WHERE id=%s', (pid,), one=True)
    categories = query_db('SELECT * FROM categories ORDER BY name')
    suppliers  = query_db('SELECT * FROM suppliers ORDER BY name')
    if not product:
        flash('Product not found.', 'danger')
        return redirect(url_for('products'))
    if request.method == 'POST':
        f = request.form
        old_qty = product['available_quantity']
        new_qty = int(f.get('available_quantity') or 0)
        query_db('''UPDATE products SET name=%s, category_id=%s, supplier_id=%s, sku=%s,
                    mrp=%s, discount_percent=%s, selling_price=%s, weight_gms=%s,
                    available_quantity=%s, reorder_level=%s, unit=%s, out_of_stock=%s,
                    expiry_date=%s, description=%s WHERE id=%s''',
                 (f['name'], f['category_id'], f.get('supplier_id') or None,
                  f.get('sku') or None,
                  float(f.get('mrp') or 0), float(f.get('discount_percent') or 0),
                  float(f.get('selling_price') or 0), float(f.get('weight_gms') or 0),
                  new_qty, int(f.get('reorder_level') or 10),
                  f.get('unit','unit'), 1 if f.get('out_of_stock') else 0,
                  f.get('expiry_date') or None, f.get('description',''), pid), commit=True)
        if new_qty != old_qty:
            query_db('''INSERT INTO stock_movements
                (product_id, movement_type, quantity_change, quantity_after, reference_type, performed_by, notes)
                VALUES (%s,'adjustment',%s,%s,'manual_edit',%s,'Manual quantity adjustment')''',
                (pid, new_qty - old_qty, new_qty, session['user_id']), commit=True)
        flash('Product updated!', 'success')
        return redirect(url_for('products'))
    return render_template('product_form.html', categories=categories, suppliers=suppliers,
                           product=product, title='Edit Product')


@app.route('/products/delete/<int:pid>', methods=['POST'])
@login_required
@roles_required('admin')
def delete_product(pid):
    query_db('DELETE FROM products WHERE id=%s', (pid,), commit=True)
    flash('Product deleted.', 'info')
    return redirect(url_for('products'))


@app.route('/products/view/<int:pid>')
@login_required
def view_product(pid):
    product = query_db('''SELECT p.*, c.name AS category_name, s.name AS supplier_name
                          FROM products p
                          LEFT JOIN categories c ON p.category_id=c.id
                          LEFT JOIN suppliers  s ON p.supplier_id=s.id
                          WHERE p.id=%s''', (pid,), one=True)
    if not product:
        flash('Product not found.', 'danger')
        return redirect(url_for('products'))
    movements = query_db('''SELECT sm.*, u.full_name AS user_name
                            FROM stock_movements sm LEFT JOIN users u ON sm.performed_by=u.id
                            WHERE sm.product_id=%s ORDER BY sm.created_at DESC LIMIT 20''', (pid,))
    return render_template('product_view.html', product=product, movements=movements or [])


# ─────────────────────────────────────────────────────────
# CATEGORIES
# ─────────────────────────────────────────────────────────
@app.route('/categories')
@login_required
def categories():
    cats = query_db('''SELECT c.*, COUNT(p.id) AS product_count
                       FROM categories c LEFT JOIN products p ON p.category_id=c.id
                       GROUP BY c.id ORDER BY c.name''')
    return render_template('categories.html', categories=cats or [])


@app.route('/categories/add', methods=['POST'])
@login_required
@roles_required('admin', 'manager')
def add_category():
    name = request.form.get('name', '').strip()
    desc = request.form.get('description', '').strip()
    if name:
        query_db('INSERT IGNORE INTO categories (name, description) VALUES (%s,%s)', (name, desc), commit=True)
        flash(f'Category "{name}" added.', 'success')
    return redirect(url_for('categories'))


@app.route('/categories/edit/<int:cid>', methods=['POST'])
@login_required
@roles_required('admin', 'manager')
def edit_category(cid):
    name = request.form.get('name', '').strip()
    desc = request.form.get('description', '').strip()
    query_db('UPDATE categories SET name=%s, description=%s WHERE id=%s', (name, desc, cid), commit=True)
    flash('Category updated.', 'success')
    return redirect(url_for('categories'))


@app.route('/categories/delete/<int:cid>', methods=['POST'])
@login_required
@roles_required('admin')
def delete_category(cid):
    used = query_db('SELECT COUNT(*) AS c FROM products WHERE category_id=%s', (cid,), one=True)['c']
    if used:
        flash('Cannot delete category — it has products assigned.', 'danger')
    else:
        query_db('DELETE FROM categories WHERE id=%s', (cid,), commit=True)
        flash('Category deleted.', 'info')
    return redirect(url_for('categories'))


# ─────────────────────────────────────────────────────────
# SUPPLIERS
# ─────────────────────────────────────────────────────────
@app.route('/suppliers')
@login_required
def suppliers():
    sups = query_db('''SELECT s.*, COUNT(p.id) AS product_count
                       FROM suppliers s LEFT JOIN products p ON p.supplier_id=s.id
                       GROUP BY s.id ORDER BY s.name''')
    return render_template('suppliers.html', suppliers=sups or [])


@app.route('/suppliers/add', methods=['POST'])
@login_required
@roles_required('admin', 'manager')
def add_supplier():
    f = request.form
    query_db('INSERT INTO suppliers (name,contact_name,phone,email,address) VALUES (%s,%s,%s,%s,%s)',
             (f['name'], f.get('contact_name',''), f.get('phone',''), f.get('email',''), f.get('address','')),
             commit=True)
    flash('Supplier added.', 'success')
    return redirect(url_for('suppliers'))


@app.route('/suppliers/edit/<int:sid>', methods=['POST'])
@login_required
@roles_required('admin', 'manager')
def edit_supplier(sid):
    f = request.form
    query_db('UPDATE suppliers SET name=%s,contact_name=%s,phone=%s,email=%s,address=%s WHERE id=%s',
             (f['name'], f.get('contact_name',''), f.get('phone',''), f.get('email',''), f.get('address',''), sid),
             commit=True)
    flash('Supplier updated.', 'success')
    return redirect(url_for('suppliers'))


@app.route('/suppliers/delete/<int:sid>', methods=['POST'])
@login_required
@roles_required('admin')
def delete_supplier(sid):
    query_db('DELETE FROM suppliers WHERE id=%s', (sid,), commit=True)
    flash('Supplier deleted.', 'info')
    return redirect(url_for('suppliers'))


# ─────────────────────────────────────────────────────────
# PURCHASES
# ─────────────────────────────────────────────────────────
@app.route('/purchases')
@login_required
def purchases():
    pos = query_db('''SELECT po.*, s.name AS supplier_name, u.full_name AS ordered_by_name
                      FROM purchase_orders po
                      LEFT JOIN suppliers s ON po.supplier_id=s.id
                      LEFT JOIN users     u ON po.ordered_by=u.id
                      ORDER BY po.order_date DESC''')
    return render_template('purchases.html', purchase_orders=pos or [])


@app.route('/purchases/add', methods=['GET', 'POST'])
@login_required
@roles_required('admin', 'manager')
def add_purchase():
    suppliers_list = query_db('SELECT * FROM suppliers ORDER BY name')
    products_list  = query_db('SELECT p.id, p.name, p.mrp FROM products p ORDER BY p.name')
    if request.method == 'POST':
        f = request.form
        total = 0
        product_ids  = request.form.getlist('product_id[]')
        quantities   = request.form.getlist('quantity[]')
        unit_costs   = request.form.getlist('unit_cost[]')
        for i, pid_str in enumerate(product_ids):
            try:
                total += int(quantities[i]) * float(unit_costs[i])
            except:
                pass
        po_id = query_db('''INSERT INTO purchase_orders (supplier_id, ordered_by, expected_date, status, total_amount, notes)
                            VALUES (%s,%s,%s,'pending',%s,%s)''',
                         (f.get('supplier_id') or None, session['user_id'],
                          f.get('expected_date') or None, total, f.get('notes','')), commit=True)
        if po_id:
            for i, pid_str in enumerate(product_ids):
                if pid_str:
                    query_db('INSERT INTO purchase_order_items (purchase_order_id, product_id, quantity, unit_cost) VALUES (%s,%s,%s,%s)',
                             (po_id, int(pid_str), int(quantities[i]), float(unit_costs[i])), commit=True)
            flash('Purchase order created!', 'success')
            return redirect(url_for('purchases'))
        flash('Error creating purchase order.', 'danger')
    return render_template('purchase_form.html', suppliers=suppliers_list, products=products_list)


@app.route('/purchases/receive/<int:po_id>', methods=['POST'])
@login_required
@roles_required('admin', 'manager')
def receive_purchase(po_id):
    po = query_db('SELECT * FROM purchase_orders WHERE id=%s', (po_id,), one=True)
    if not po or po['status'] != 'pending':
        flash('Order cannot be received.', 'danger')
        return redirect(url_for('purchases'))
    items = query_db('SELECT * FROM purchase_order_items WHERE purchase_order_id=%s', (po_id,))
    for item in (items or []):
        prod = query_db('SELECT available_quantity FROM products WHERE id=%s', (item['product_id'],), one=True)
        if prod:
            new_qty = prod['available_quantity'] + item['quantity']
            query_db('UPDATE products SET available_quantity=%s, out_of_stock=0 WHERE id=%s',
                     (new_qty, item['product_id']), commit=True)
            query_db('''INSERT INTO stock_movements
                (product_id,movement_type,quantity_change,quantity_after,reference_id,reference_type,performed_by,notes)
                VALUES (%s,'purchase',%s,%s,%s,'purchase_order',%s,'Stock received from PO')''',
                (item['product_id'], item['quantity'], new_qty, po_id, session['user_id']), commit=True)
    query_db("UPDATE purchase_orders SET status='received' WHERE id=%s", (po_id,), commit=True)
    flash('Purchase order marked as received. Stock updated!', 'success')
    return redirect(url_for('purchases'))


# ─────────────────────────────────────────────────────────
# SALES
# ─────────────────────────────────────────────────────────
@app.route('/sales')
@login_required
def sales():
    sos = query_db('''SELECT so.*, u.full_name AS sold_by_name
                      FROM sales_orders so LEFT JOIN users u ON so.sold_by=u.id
                      ORDER BY so.sale_date DESC''')
    return render_template('sales.html', sales_orders=sos or [])


@app.route('/sales/add', methods=['GET', 'POST'])
@login_required
def add_sale():
    products_list = query_db('''SELECT id, name, selling_price, available_quantity
                                FROM products WHERE available_quantity > 0 ORDER BY name''')
    if request.method == 'POST':
        f = request.form
        product_ids  = request.form.getlist('product_id[]')
        quantities   = request.form.getlist('quantity[]')
        unit_prices  = request.form.getlist('unit_price[]')
        errors = []
        total = 0
        items_data = []
        for i, pid_str in enumerate(product_ids):
            if not pid_str:
                continue
            pid = int(pid_str)
            qty = int(quantities[i])
            price = float(unit_prices[i])
            prod = query_db('SELECT available_quantity, name FROM products WHERE id=%s', (pid,), one=True)
            if not prod or prod['available_quantity'] < qty:
                errors.append(f'Insufficient stock for {prod["name"] if prod else pid}')
            else:
                total += qty * price
                items_data.append((pid, qty, price, prod['available_quantity']))
        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('sale_form.html', products=products_list)
        so_id = query_db('''INSERT INTO sales_orders (sold_by, customer_name, total_amount, notes)
                            VALUES (%s,%s,%s,%s)''',
                         (session['user_id'], f.get('customer_name','Walk-in'), total, f.get('notes','')),
                         commit=True)
        if so_id:
            for (pid, qty, price, old_qty) in items_data:
                new_qty = old_qty - qty
                query_db('INSERT INTO sales_order_items (sales_order_id, product_id, quantity, unit_price) VALUES (%s,%s,%s,%s)',
                         (so_id, pid, qty, price), commit=True)
                query_db('UPDATE products SET available_quantity=%s, out_of_stock=%s WHERE id=%s',
                         (new_qty, 1 if new_qty == 0 else 0, pid), commit=True)
                query_db('''INSERT INTO stock_movements
                    (product_id,movement_type,quantity_change,quantity_after,reference_id,reference_type,performed_by,notes)
                    VALUES (%s,'sale',%s,%s,%s,'sales_order',%s,'Sold to customer')''',
                    (pid, -qty, new_qty, so_id, session['user_id']), commit=True)
            flash('Sale recorded successfully!', 'success')
            return redirect(url_for('sales'))
        flash('Error recording sale.', 'danger')
    return render_template('sale_form.html', products=products_list or [])


@app.route('/sales/view/<int:so_id>')
@login_required
def view_sale(so_id):
    sale = query_db('''SELECT so.*, u.full_name AS sold_by_name
                       FROM sales_orders so LEFT JOIN users u ON so.sold_by=u.id
                       WHERE so.id=%s''', (so_id,), one=True)
    if not sale:
        flash('Sale not found.', 'danger')
        return redirect(url_for('sales'))
    items = query_db('''SELECT soi.*, p.name AS product_name
                        FROM sales_order_items soi LEFT JOIN products p ON soi.product_id=p.id
                        WHERE soi.sales_order_id=%s''', (so_id,))
    return render_template('sale_view.html', sale=sale, items=items or [])


# ─────────────────────────────────────────────────────────
# STOCK MOVEMENTS
# ─────────────────────────────────────────────────────────
@app.route('/stock-movements')
@login_required
def stock_movements():
    page     = int(request.args.get('page', 1))
    per_page = 25
    offset   = (page - 1) * per_page
    total    = query_db('SELECT COUNT(*) AS c FROM stock_movements', one=True)['c']
    total_pages = math.ceil(total / per_page) if total else 1
    movements = query_db('''SELECT sm.*, p.name AS product_name, u.full_name AS user_name
                            FROM stock_movements sm
                            LEFT JOIN products p ON sm.product_id=p.id
                            LEFT JOIN users u ON sm.performed_by=u.id
                            ORDER BY sm.created_at DESC
                            LIMIT %s OFFSET %s''', (per_page, offset))
    return render_template('stock_movements.html', movements=movements or [],
                           page=page, total_pages=total_pages)


# ─────────────────────────────────────────────────────────
# REPORTS
# ─────────────────────────────────────────────────────────
@app.route('/reports')
@login_required
@roles_required('admin', 'manager')
def reports():
    # Category stock summary
    cat_summary = query_db('''SELECT c.name AS category, COUNT(p.id) AS products,
                              SUM(p.available_quantity) AS total_qty,
                              SUM(p.selling_price * p.available_quantity) AS total_value
                              FROM categories c LEFT JOIN products p ON p.category_id=c.id
                              GROUP BY c.id ORDER BY total_value DESC''')
    
    # Top selling products
    top_selling = query_db('''SELECT p.name, SUM(soi.quantity) AS total_sold, 
                              SUM(soi.quantity * soi.unit_price) AS revenue
                              FROM sales_order_items soi JOIN products p ON soi.product_id=p.id
                              GROUP BY p.id ORDER BY total_sold DESC LIMIT 10''')
    
    # Low stock report
    low_stock_list = query_db('''SELECT p.name, p.sku, p.available_quantity, p.reorder_level,
                                 c.name AS category, s.name AS supplier
                                 FROM products p
                                 LEFT JOIN categories c ON p.category_id=c.id
                                 LEFT JOIN suppliers  s ON p.supplier_id=s.id
                                 WHERE p.available_quantity <= p.reorder_level
                                 ORDER BY p.available_quantity ASC''')
    
    # Monthly sales summary (last 6 months)
    monthly_sales = query_db('''SELECT DATE_FORMAT(sale_date, '%Y-%m') AS month,
                                COUNT(*) AS orders, SUM(total_amount) AS revenue
                                FROM sales_orders
                                WHERE sale_date >= DATE_SUB(CURDATE(), INTERVAL 6 MONTH)
                                GROUP BY month ORDER BY month''')

    # Daily sales summary (last 14 days)
    daily_sales = query_db('''SELECT DATE(sale_date) AS date,
                              COUNT(DISTINCT id) AS orders, SUM(total_amount) AS revenue
                              FROM sales_orders
                              WHERE sale_date >= DATE_SUB(CURDATE(), INTERVAL 14 DAY)
                              GROUP BY DATE(sale_date) ORDER BY date DESC''')

    # All products for chart dropdown
    all_products = query_db('SELECT id, name FROM products ORDER BY name')

    # Inventory valuation
    inv_val = query_db('''SELECT SUM(mrp * available_quantity) AS mrp_value,
                          SUM(selling_price * available_quantity) AS selling_value
                          FROM products''', one=True)

    return render_template('reports.html',
                           cat_summary=cat_summary or [],
                           top_selling=top_selling or [],
                           low_stock_list=low_stock_list or [],
                           monthly_sales=monthly_sales or [],
                           daily_sales=daily_sales or [],
                           all_products=all_products or [],
                           inv_val=inv_val)


# ─────────────────────────────────────────────────────────
# USERS (Admin & Manager)
# ─────────────────────────────────────────────────────────
@app.route('/users')
@login_required
@roles_required('admin', 'manager')
def users():
    if session['role'] == 'admin':
        all_users = query_db('SELECT * FROM users ORDER BY created_at DESC')
    else:
        all_users = query_db("SELECT * FROM users WHERE role='staff' ORDER BY created_at DESC")
    return render_template('users.html', users=all_users or [])


@app.route('/users/add', methods=['POST'])
@login_required
@roles_required('admin', 'manager')
def add_user():
    f = request.form
    pw = generate_password_hash(f['password'])
    role = f.get('role', 'staff')
    
    # Security: Manager can ONLY create staff users
    if session['role'] != 'admin' and role != 'staff':
        flash('Unauthorized role assignment.', 'danger')
        return redirect(url_for('users'))
        
    # Security: Only ONE admin is allowed
    if role == 'admin':
        flash('Cannot create additional Admins. The system supports only one Admin.', 'danger')
        return redirect(url_for('users'))

    existing = query_db('SELECT id FROM users WHERE username=%s OR email=%s',
                        (f['username'], f['email']), one=True)
    if existing:
        flash('Username or email already exists.', 'danger')
        return redirect(url_for('users'))
    query_db('INSERT INTO users (username, password_hash, full_name, email, role) VALUES (%s,%s,%s,%s,%s)',
             (f['username'], pw, f['full_name'], f['email'], role), commit=True)
    flash('User created.', 'success')
    return redirect(url_for('users'))


@app.route('/users/toggle/<int:uid>', methods=['POST'])
@login_required
@roles_required('admin', 'manager')
def toggle_user(uid):
    if uid == session['user_id']:
        flash("You can't deactivate yourself.", 'warning')
        return redirect(url_for('users'))
    user = query_db('SELECT is_active, role FROM users WHERE id=%s', (uid,), one=True)
    if user:
        if session['role'] != 'admin' and user['role'] != 'staff':
            flash("You can only manage staff users.", 'danger')
            return redirect(url_for('users'))
        new_state = 0 if user['is_active'] else 1
        query_db('UPDATE users SET is_active=%s WHERE id=%s', (new_state, uid), commit=True)
        flash('User status updated.', 'info')
    return redirect(url_for('users'))


@app.route('/users/reset-password/<int:uid>', methods=['POST'])
@login_required
@roles_required('admin', 'manager')
def reset_password(uid):
    user = query_db('SELECT role FROM users WHERE id=%s', (uid,), one=True)
    if not user:
        return redirect(url_for('users'))
        
    if session['role'] != 'admin' and user['role'] != 'staff':
        flash("You can only reset passwords for staff users.", 'danger')
        return redirect(url_for('users'))

    new_pw = request.form.get('new_password', '')
    if len(new_pw) < 6:
        flash('Password must be at least 6 characters.', 'danger')
        return redirect(url_for('users'))
    query_db('UPDATE users SET password_hash=%s WHERE id=%s',
             (generate_password_hash(new_pw), uid), commit=True)
    flash('Password reset.', 'success')
    return redirect(url_for('users'))


# ─────────────────────────────────────────────────────────
# ALERTS
# ─────────────────────────────────────────────────────────
@app.route('/alerts')
@login_required
def alerts():
    low_stock = query_db('''SELECT p.*, c.name AS category_name, s.name AS supplier_name
                            FROM products p
                            LEFT JOIN categories c ON p.category_id=c.id
                            LEFT JOIN suppliers  s ON p.supplier_id=s.id
                            WHERE p.available_quantity <= p.reorder_level
                            ORDER BY p.available_quantity ASC''')
    out_of_stock = query_db('''SELECT p.*, c.name AS category_name
                               FROM products p LEFT JOIN categories c ON p.category_id=c.id
                               WHERE p.out_of_stock=1 OR p.available_quantity=0''')
    return render_template('alerts.html', low_stock=low_stock or [], out_of_stock=out_of_stock or [])


# ─────────────────────────────────────────────────────────
# API — for AJAX calls (charts)
# ─────────────────────────────────────────────────────────
@app.route('/api/stock-chart')
@login_required
def api_stock_chart():
    data = query_db('''SELECT c.name AS label, SUM(p.available_quantity) AS value
                       FROM categories c LEFT JOIN products p ON p.category_id=c.id
                       GROUP BY c.id ORDER BY value DESC LIMIT 8''')
    return jsonify(data or [])


@app.route('/api/sales-trend')
@login_required
def api_sales_trend():
    data = query_db('''SELECT DATE(sale_date) AS label, SUM(total_amount) AS value
                       FROM sales_orders WHERE sale_date >= DATE_SUB(CURDATE(), INTERVAL 14 DAY)
                       GROUP BY DATE(sale_date) ORDER BY label''')
    return jsonify(data or [])


@app.route('/api/product-sales/<int:pid>')
@login_required
def api_product_sales(pid):
    data = query_db('''SELECT DATE_FORMAT(so.sale_date, '%Y-%m') AS month,
                       SUM(soi.quantity) as volume, 
                       SUM(soi.quantity * soi.unit_price) as revenue
                       FROM sales_order_items soi
                       JOIN sales_orders so ON soi.sales_order_id = so.id
                       WHERE soi.product_id=%s AND so.sale_date >= DATE_SUB(CURDATE(), INTERVAL 12 MONTH)
                       GROUP BY month ORDER BY month''', (pid,))
    return jsonify(data or [])

# ─────────────────────────────────────────────────────────
# REQUESTS (Internal Messaging)
# ─────────────────────────────────────────────────────────
@app.route('/requests')
@login_required
def user_requests():
    if session['role'] == 'admin':
        reqs = query_db('''SELECT r.*, u.full_name AS sender_name, u.role AS sender_role 
                           FROM user_requests r JOIN users u ON r.sender_id=u.id 
                           ORDER BY r.created_at DESC''')
    elif session['role'] == 'manager':
        reqs = query_db('''SELECT r.*, u.full_name AS sender_name, u.role AS sender_role 
                           FROM user_requests r JOIN users u ON r.sender_id=u.id 
                           WHERE r.recipient_role='manager' OR r.sender_id=%s 
                           ORDER BY r.created_at DESC''', (session['user_id'],))
    else:
        reqs = query_db('''SELECT r.*, u.full_name AS sender_name, u.role AS sender_role 
                           FROM user_requests r JOIN users u ON r.sender_id=u.id 
                           WHERE r.sender_id=%s ORDER BY r.created_at DESC''', (session['user_id'],))
    return render_template('requests.html', requests_list=reqs or [])

@app.route('/requests/add', methods=['POST'])
@login_required
def add_request():
    f = request.form
    recipient = f.get('recipient_role')
    if session['role'] == 'staff' and recipient not in ['manager', 'admin']:
        flash('Invalid recipient.', 'danger')
        return redirect(url_for('user_requests'))
    if session['role'] == 'manager' and recipient != 'admin':
        flash('Managers can only send requests to admin.', 'danger')
        return redirect(url_for('user_requests'))

    query_db('INSERT INTO user_requests (sender_id, recipient_role, subject, message) VALUES (%s,%s,%s,%s)',
             (session['user_id'], recipient, f.get('subject'), f.get('message')), commit=True)
    flash('Request sent successfully!', 'success')
    return redirect(url_for('user_requests'))

@app.route('/requests/reply/<int:req_id>', methods=['POST'])
@login_required
def reply_request(req_id):
    req_data = query_db('SELECT * FROM user_requests WHERE id=%s', (req_id,), one=True)
    if not req_data:
        return redirect(url_for('user_requests'))
    
    if session['role'] not in ['admin', 'manager'] or (session['role'] == 'manager' and req_data['recipient_role'] != 'manager'):
        flash('Not authorized to reply.', 'danger')
        return redirect(url_for('user_requests'))

    feedback = request.form.get('feedback', '')
    status = request.form.get('status', 'replied')
    query_db('UPDATE user_requests SET feedback=%s, status=%s WHERE id=%s',
             (feedback, status, req_id), commit=True)
    flash('Reply sent and status updated.', 'success')
    return redirect(url_for('user_requests'))


# ─────────────────────────────────────────────────────────
# PROFILE
# ─────────────────────────────────────────────────────────
@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user = query_db('SELECT * FROM users WHERE id=%s', (session['user_id'],), one=True)
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'update_info':
            query_db('UPDATE users SET full_name=%s, email=%s WHERE id=%s',
                     (request.form['full_name'], request.form['email'], session['user_id']), commit=True)
            session['full_name'] = request.form['full_name']
            flash('Profile updated.', 'success')
        elif action == 'change_password':
            old_pw = request.form.get('old_password','')
            new_pw = request.form.get('new_password','')
            if check_password_hash(user['password_hash'], old_pw):
                if len(new_pw) >= 6:
                    query_db('UPDATE users SET password_hash=%s WHERE id=%s',
                             (generate_password_hash(new_pw), session['user_id']), commit=True)
                    flash('Password changed.', 'success')
                else:
                    flash('New password too short.', 'danger')
            else:
                flash('Current password incorrect.', 'danger')
        return redirect(url_for('profile'))
    return render_template('profile.html', user=user)


# ─────────────────────────────────────────────────────────
# CONTEXT PROCESSOR — inject common data into all templates
# ─────────────────────────────────────────────────────────
@app.context_processor
def inject_globals():
    low_count = 0
    if 'user_id' in session:
        result = query_db('SELECT COUNT(*) AS c FROM products WHERE available_quantity <= reorder_level', one=True)
        low_count = result['c'] if result else 0
    return dict(low_stock_count=low_count, now=datetime.now())


if __name__ == '__main__':
    app.run(debug=True, port=5000)
