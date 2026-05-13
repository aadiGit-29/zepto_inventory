-- ============================================================
--  Zepto Inventory & Stock Management System - DB Schema
-- ============================================================

CREATE DATABASE IF NOT EXISTS zepto_inventory CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE zepto_inventory;

-- ─────────────────────────────────────────────
-- 1. USERS (roles: admin / manager / staff)
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(80)  NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name     VARCHAR(120) NOT NULL,
    email         VARCHAR(120) NOT NULL UNIQUE,
    role          ENUM('admin','manager','staff') DEFAULT 'staff',
    is_active     TINYINT(1) DEFAULT 1,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ─────────────────────────────────────────────
-- 2. CATEGORIES
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS categories (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(120) NOT NULL UNIQUE,
    description   TEXT,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ─────────────────────────────────────────────
-- 3. SUPPLIERS
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS suppliers (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(150) NOT NULL,
    contact_name  VARCHAR(120),
    phone         VARCHAR(20),
    email         VARCHAR(120),
    address       TEXT,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ─────────────────────────────────────────────
-- 4. PRODUCTS
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS products (
    id                      INT AUTO_INCREMENT PRIMARY KEY,
    name                    VARCHAR(200) NOT NULL,
    category_id             INT NOT NULL,
    supplier_id             INT,
    sku                     VARCHAR(60) UNIQUE,
    mrp                     DECIMAL(10,2) DEFAULT 0,
    discount_percent        DECIMAL(5,2) DEFAULT 0,
    selling_price           DECIMAL(10,2) DEFAULT 0,
    weight_gms              DECIMAL(10,2) DEFAULT 0,
    available_quantity      INT DEFAULT 0,
    reorder_level           INT DEFAULT 10,
    unit                    VARCHAR(30) DEFAULT 'unit',
    out_of_stock            TINYINT(1) DEFAULT 0,
    expiry_date             DATE NULL,
    description             TEXT,
    created_at              DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at              DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT,
    FOREIGN KEY (supplier_id) REFERENCES suppliers(id) ON DELETE SET NULL
);

-- ─────────────────────────────────────────────
-- 5. PURCHASE ORDERS
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS purchase_orders (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    supplier_id     INT,
    ordered_by      INT,
    order_date      DATETIME DEFAULT CURRENT_TIMESTAMP,
    expected_date   DATE,
    status          ENUM('pending','received','cancelled') DEFAULT 'pending',
    total_amount    DECIMAL(12,2) DEFAULT 0,
    notes           TEXT,
    FOREIGN KEY (supplier_id) REFERENCES suppliers(id) ON DELETE SET NULL,
    FOREIGN KEY (ordered_by)  REFERENCES users(id)    ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS purchase_order_items (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    purchase_order_id   INT NOT NULL,
    product_id          INT NOT NULL,
    quantity            INT NOT NULL DEFAULT 1,
    unit_cost           DECIMAL(10,2) DEFAULT 0,
    FOREIGN KEY (purchase_order_id) REFERENCES purchase_orders(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id)        REFERENCES products(id)        ON DELETE CASCADE
);

-- ─────────────────────────────────────────────
-- 6. SALES ORDERS
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS sales_orders (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    sold_by         INT,
    sale_date       DATETIME DEFAULT CURRENT_TIMESTAMP,
    customer_name   VARCHAR(150),
    total_amount    DECIMAL(12,2) DEFAULT 0,
    notes           TEXT,
    FOREIGN KEY (sold_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS sales_order_items (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    sales_order_id  INT NOT NULL,
    product_id      INT NOT NULL,
    quantity        INT NOT NULL DEFAULT 1,
    unit_price      DECIMAL(10,2) DEFAULT 0,
    FOREIGN KEY (sales_order_id) REFERENCES sales_orders(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id)     REFERENCES products(id)     ON DELETE CASCADE
);

-- ─────────────────────────────────────────────
-- 7. STOCK MOVEMENTS (audit trail)
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS stock_movements (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    product_id      INT NOT NULL,
    movement_type   ENUM('purchase','sale','adjustment','return') NOT NULL,
    quantity_change INT NOT NULL,
    quantity_after  INT NOT NULL,
    reference_id    INT,
    reference_type  VARCHAR(50),
    performed_by    INT,
    notes           TEXT,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id)   REFERENCES products(id) ON DELETE CASCADE,
    FOREIGN KEY (performed_by) REFERENCES users(id)    ON DELETE SET NULL
);

-- ─────────────────────────────────────────────
-- 8. LOW-STOCK ALERTS
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS stock_alerts (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    product_id  INT NOT NULL UNIQUE,
    alert_sent  TINYINT(1) DEFAULT 0,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
);

-- ─────────────────────────────────────────────
-- 9. USER REQUESTS (INTERNAL MESSAGING)
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS user_requests (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    sender_id     INT NOT NULL,
    recipient_role ENUM('manager', 'admin') NOT NULL,
    subject       VARCHAR(200) NOT NULL,
    message       TEXT NOT NULL,
    feedback      TEXT,
    status        ENUM('pending', 'replied', 'closed') DEFAULT 'pending',
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at    DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ─────────────────────────────────────────────
-- DEFAULT ADMIN USER  (password: Admin@123)
-- ─────────────────────────────────────────────
INSERT IGNORE INTO users (username, password_hash, full_name, email, role)
VALUES (
    'admin',
    'pbkdf2:sha256:600000$GkRFZY4M5xLzRqHT$c1a97c8a2aeed9c4a9a7b2e1c8d5f3a2b4e6c8d0f2a4b6c8e0a2c4d6f8b0c2e4',
    'System Administrator',
    'admin@zepto-inventory.com',
    'admin'
);
