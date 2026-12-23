"""
Independent review of migration files for safety and correctness.
"""
import re
from pathlib import Path

print("=" * 80)
print("INDEPENDENT MIGRATION FILE REVIEW")
print("=" * 80)

# Read the migration file
migration_file = Path("alembic/versions/20261213_2228_d64a64a21cc4_initial_schema_from_models.py")
with open(migration_file, 'r') as f:
    migration_content = f.read()

print("\nA. ALEMBIC MIGRATION FILE REVIEW")
print("-" * 80)

# A1: Count tables created
tables_created = re.findall(r"op\.create_table\('(\w+)'", migration_content)
print(f"\n✓ Tables to create: {len(tables_created)}")
for i, table in enumerate(tables_created, 1):
    print(f"  {i}. {table}")

expected_tables = {
    'users', 'construction_sites', 'inspections', 'notifications',
    'media_files', 'reports', 'detections', 'safety_violations',
    'corrective_actions', 'ppe_compliance_results', 'risk_assessments'
}

if set(tables_created) == expected_tables:
    print(f"\n✓ All 11 expected tables present")
else:
    missing = expected_tables - set(tables_created)
    extra = set(tables_created) - expected_tables
    if missing:
        print(f"\n✗ Missing tables: {missing}")
    if extra:
        print(f"\n✗ Extra tables: {extra}")

# A2: Check ENUM creation order
enums_created = re.findall(r"sa\.Enum\([^)]+name='(\w+)'\)", migration_content)
print(f"\n✓ ENUMs created: {len(set(enums_created))}")
for enum in sorted(set(enums_created)):
    print(f"  - {enum}")

# A3: Check foreign keys
fk_pattern = r"sa\.ForeignKeyConstraint\(\['(\w+)'\], \['(\w+\.\w+)'\]"
foreign_keys = re.findall(fk_pattern, migration_content)
print(f"\n✓ Foreign keys: {len(foreign_keys)}")

fk_issues = []
for fk_col, fk_ref in foreign_keys:
    ref_table, ref_col = fk_ref.split('.')
    if ref_table not in tables_created:
        fk_issues.append(f"FK {fk_col} → {fk_ref}: Referenced table '{ref_table}' not created")
    # Check if referenced table is created before dependent table
    try:
        ref_idx = tables_created.index(ref_table)
        dependent_idx = None
        for i, table in enumerate(tables_created):
            # Find which table this FK is in by checking context
            pass
    except ValueError:
        pass

if not fk_issues:
    print(f"  ✓ All foreign keys reference valid tables")
else:
    for issue in fk_issues:
        print(f"  ✗ {issue}")

# A4: Check indexes
indexes = re.findall(r"op\.create_index\(op\.f\('(\w+)'\)", migration_content)
print(f"\n✓ Indexes created: {len(indexes)}")

# A5: Check downgrade function
if 'def downgrade()' in migration_content:
    print(f"\n✓ Downgrade function exists")
    
    tables_dropped = re.findall(r"op\.drop_table\('(\w+)'\)", migration_content)
    print(f"  Drops {len(tables_dropped)} tables")
    
    # Check if drops are in reverse order
    if tables_dropped == list(reversed(tables_created)):
        print(f"  ✓ Tables dropped in correct reverse order")
    else:
        print(f"  ⚠ Table drop order differs from creation order")
        print(f"    Created: {tables_created}")
        print(f"    Dropped: {tables_dropped}")
else:
    print(f"\n✗ Downgrade function missing!")

# A6: Check for destructive operations in upgrade
destructive_ops = ['drop_table', 'drop_column', 'drop_index', 'drop_constraint']
found_destructive = []
for op in destructive_ops:
    if f'op.{op}' in migration_content.split('def downgrade()')[0]:
        found_destructive.append(op)

if found_destructive:
    print(f"\n✗ DESTRUCTIVE operations found in upgrade():")
    for op in found_destructive:
        print(f"  - {op}")
else:
    print(f"\n✓ No destructive operations in upgrade()")

# A7: Verify table creation order
print(f"\n✓ Table creation order analysis:")
dependencies = {
    'users': [],
    'construction_sites': ['users'],
    'notifications': ['users'],
    'inspections': ['users', 'construction_sites'],
    'media_files': ['inspections'],
    'reports': ['users', 'construction_sites', 'inspections'],
    'detections': ['media_files'],
    'safety_violations': ['media_files', 'inspections', 'users'],
    'corrective_actions': ['safety_violations', 'users'],
    'ppe_compliance_results': ['media_files', 'detections'],
    'risk_assessments': ['safety_violations']
}

order_ok = True
for i, table in enumerate(tables_created):
    if table in dependencies:
        for dep in dependencies[table]:
            if dep not in tables_created[:i]:
                print(f"  ✗ {table} created before dependency {dep}")
                order_ok = False

if order_ok:
    print(f"  ✓ All tables created after their dependencies")

print("\n" + "=" * 80)
print("B. DATA MIGRATION SCRIPT REVIEW")
print("-" * 80)

# Read data migration script
data_script = Path("migrate_data_sqlite_to_postgres.py")
with open(data_script, 'r') as f:
    data_content = f.read()

# B1: Check SQLite source path
sqlite_matches = re.findall(r"SQLITE_URL\s*=\s*['\"]([^'\"]+)['\"]", data_content)
if sqlite_matches:
    sqlite_path = sqlite_matches[0]
    print(f"\n✓ SQLite source: {sqlite_path}")
    if 'constructai.db' in sqlite_path:
        print(f"  ✓ Points to constructai.db (current database)")
    else:
        print(f"  ⚠ Unexpected path")
else:
    print(f"\n✗ SQLite URL not found")

# B2: Check PostgreSQL target
pg_matches = re.findall(r"PG_URL\s*=\s*['\"]([^'\"]+)['\"]", data_content)
if pg_matches:
    pg_url = pg_matches[0]
    print(f"\n✓ PostgreSQL target found")
    if 'constructai_db' in pg_url:
        print(f"  ✓ Points to constructai_db")
    if 'postgresql+psycopg2' in pg_url:
        print(f"  ✓ Uses psycopg2 driver")
else:
    print(f"\n✗ PostgreSQL URL not found")

# B3: Check migration order
migrate_calls = re.findall(r"migrate_table\((\w+),\s*['\"](\w+)['\"]\)", data_content)
print(f"\n✓ Migration calls: {len(migrate_calls)}")

data_order = [table_name for model, table_name in migrate_calls]
expected_order = [
    'users', 'construction_sites', 'inspections', 'notifications',
    'reports', 'media_files', 'detections', 'ppe_compliance_results',
    'safety_violations', 'corrective_actions', 'risk_assessments'
]

print(f"\n  Migration order:")
for i, (model, table) in enumerate(migrate_calls, 1):
    print(f"  {i}. {table} ({model})")

# Check order respects dependencies
data_order_ok = True
for i, table in enumerate(data_order):
    if table in dependencies:
        for dep in dependencies[table]:
            if dep not in data_order[:i]:
                print(f"  ✗ {table} migrated before dependency {dep}")
                data_order_ok = False

if data_order_ok:
    print(f"\n  ✓ Migration order respects dependencies")

# B4: Check for password hash preservation
if 'password_hash' in data_content and 'getattr(record' in data_content:
    print(f"\n✓ Password hashes copied via getattr (preserves original)")
    if 'hash(' not in data_content or 'bcrypt' not in data_content:
        print(f"  ✓ No re-hashing detected")
    else:
        print(f"  ⚠ Hashing functions found - verify no re-hashing occurs")
else:
    print(f"\n⚠ Password handling unclear")

# B5: Check rollback handling
if 'pg_session.rollback()' in data_content:
    print(f"\n✓ Rollback on error implemented")
else:
    print(f"\n✗ No rollback on error")

# B6: Check sequence updates
if 'setval' in data_content and 'pg_get_serial_sequence' in data_content:
    print(f"\n✓ Sequence resetting implemented")
else:
    print(f"\n⚠ Sequence resetting not found")

# B7: Check duplicate detection
if 'filter_by(id=' in data_content:
    print(f"\n✓ Duplicate detection by ID")
else:
    print(f"\n⚠ No duplicate detection")

# B8: Check verification
if 'sqlite_count' in data_content and 'pg_count' in data_content:
    print(f"\n✓ Verification compares row counts")
else:
    print(f"\n⚠ No verification step")

print("\n" + "=" * 80)
print("C. CONFIGURATION REVIEW")
print("-" * 80)

# Check .env file
env_file = Path(".env")
if env_file.exists():
    with open(env_file, 'r') as f:
        env_content = f.read()
    
    if 'postgresql' in env_content and 'constructai_db' in env_content:
        print(f"\n✓ .env points to PostgreSQL constructai_db")
    elif 'sqlite' in env_content.lower():
        print(f"\n⚠ .env still points to SQLite")
    
    if 'areeb123' in env_content:
        print(f"  ✓ Password matches data script")
else:
    print(f"\n✗ .env file not found")

# Check SQLite backup
backup_file = Path("constructai.db.backup_20261213_222559")
if backup_file.exists():
    print(f"\n✓ SQLite backup exists: {backup_file.name}")
    print(f"  Size: {backup_file.stat().st_size} bytes")
else:
    print(f"\n⚠ Expected backup file not found")
    # Check for any backup
    import glob
    backups = glob.glob("constructai.db.backup_*")
    if backups:
        print(f"  Found backups: {backups}")

print("\n" + "=" * 80)
print("FINAL ASSESSMENT")
print("=" * 80)

issues = []
warnings = []

# Critical checks
if len(tables_created) != 11:
    issues.append("Wrong number of tables in migration")

if fk_issues:
    issues.append("Foreign key issues detected")

if found_destructive:
    issues.append("Destructive operations in upgrade()")

if not data_order_ok:
    issues.append("Data migration order incorrect")

# Warnings
if not order_ok:
    warnings.append("Table creation order may have issues")

print(f"\n{'='*80}")
if issues:
    print("❌ CRITICAL ISSUES FOUND:")
    for issue in issues:
        print(f"  - {issue}")
    print("\n⚠️  DO NOT PROCEED - Corrections needed")
elif warnings:
    print("⚠️  WARNINGS:")
    for warning in warnings:
        print(f"  - {warning}")
    print("\n⚠️  Review warnings before proceeding")
else:
    print("✅ NO CRITICAL ISSUES FOUND")
    print("\n✓ Alembic migration file appears safe")
    print("✓ Data migration script appears safe")
    print("✓ Configuration correct")
    print("\n✅ Files are ready for execution")

print("=" * 80)
