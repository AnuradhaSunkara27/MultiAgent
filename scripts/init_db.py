"""
Database initialization CLI script.
Creates tables and seeds the database with realistic sample e-commerce data.
"""

import sys
import os

# Add parent directory to path so app modules can be imported
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database.seed import seed_database
from app.database.connection import test_connection

if __name__ == "__main__":
    print("==================================================")
    print("Multi-Agent NL->SQL: E-Commerce Database Initializer")
    print("==================================================")
    conn_info = test_connection()
    print(f"Target Database Connection: {conn_info}")
    
    print("\nBeginning schema creation and data seeding...")
    seed_database(reset=True)
    print("\n[SUCCESS] Database initialized and seeded successfully!")
