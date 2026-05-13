"""
setup_db.py -- Creates the database schema using Python mysql-connector
Run this ONCE before starting the app.
"""
import mysql.connector
from mysql.connector import Error
import os
import sys

# Force UTF-8 output
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

DB_CONFIG = dict(
    host     = 'localhost',
    user     = 'YOUR_MYSQL_USERNAME',
    password = 'YOUR_MYSQL_PASSWORD',
    charset  = 'utf8mb4'
)

SQL_PATH = os.path.join(os.path.dirname(__file__), 'db_setup.sql')

def setup():
    print("[*] Connecting to MySQL...")
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        print("[OK] Connected!\n")

        # Read the SQL file and split by semicolons
        with open(SQL_PATH, 'r', encoding='utf-8') as f:
            content = f.read()

        # Split statements by semicolon, ignoring empty lines
        statements = [s.strip() for s in content.split(';') if s.strip()]

        for stmt in statements:
            try:
                cursor.execute(stmt)
                conn.commit()
            except Error as e:
                # Ignore duplicate entry / table-already-exists errors
                if e.errno not in (1062, 1050, 1007):
                    print(f"  [WARN] {e}")

        print("[OK] Schema created successfully!\n")
        cursor.close()
        conn.close()
        return True

    except Error as e:
        print(f"[ERROR] Connection failed: {e}")
        return False

if __name__ == '__main__':
    setup()
