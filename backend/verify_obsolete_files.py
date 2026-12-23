"""Verify obsolete files are not in use."""
import os
import sys
from pathlib import Path

print("=" * 70)
print("VERIFICATION: Obsolete Files Usage Check")
print("=" * 70)

# Check 1: Verify domain.py is not imported
print("\n1. Checking if domain.py is imported anywhere...")
print("-" * 70)

domain_imported = False
backend_path = Path(".")

for py_file in backend_path.rglob("*.py"):
    # Skip domain.py itself and this verification script
    if "domain" not in str(py_file) and "verify_obsolete_files" not in str(py_file):
        try:
            with open(py_file, 'r', encoding='utf-8') as f:
                content = f.read()
                if 'from app.models.domain import' in content or 'from .domain import' in content:
                    print(f"❌ FOUND import in: {py_file}")
                    domain_imported = True
        except:
            pass

if not domain_imported:
    print("✅ domain.py is NOT imported anywhere")
    print("   Safe to archive")
else:
    print("⚠️  domain.py IS imported - DO NOT DELETE")

# Check 2: Verify 0001_initial.py was never applied
print("\n2. Checking if 0001_initial.py was ever applied...")
print("-" * 70)

from sqlalchemy import create_engine, text

sqlite_engine = create_engine('sqlite:///./constructai.db')

with sqlite_engine.connect() as conn:
    # Check for alembic_version table
    result = conn.execute(text(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='alembic_version'"
    ))
    alembic_table_exists = result.fetchone() is not None
    
    if alembic_table_exists:
        result = conn.execute(text("SELECT version_num FROM alembic_version"))
        versions = result.fetchall()
        if versions:
            print(f"❌ Migration WAS applied: {versions}")
            print("   CAUTION: SQLite database has migration history")
        else:
            print("✅ alembic_version table exists but is EMPTY")
            print("   Migration was never applied")
    else:
        print("✅ alembic_version table does NOT exist")
        print("   Migration was never applied")
        print("   Database was created directly from models")

print("\n" + "=" * 70)
print("CONCLUSION")
print("=" * 70)

if not domain_imported and not alembic_table_exists:
    print("✅ SAFE TO PROCEED")
    print("   - domain.py can be archived (not in use)")
    print("   - 0001_initial.py can be archived (never applied)")
else:
    if domain_imported:
        print("⚠️  CAUTION: domain.py is imported - investigate first")
    if alembic_table_exists:
        print("⚠️  CAUTION: Alembic history exists - review carefully")

print("=" * 70)
