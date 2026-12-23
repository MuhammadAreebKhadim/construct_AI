"""Compare migration file with actual model definitions."""
from sqlalchemy import inspect
from app.database import Base, engine
import sys

# Import all models
from app.models import (
    User, ConstructionSite, Inspection, MediaFile,
    Detection, PPEComplianceResult, SafetyViolation,
    CorrectiveAction, RiskAssessment, Report, Notification
)

print("=" * 70)
print("MODEL vs MIGRATION COMPARISON")
print("=" * 70)

# Tables defined in migration 0001_initial.py
migration_tables = [
    'users', 'sites', 'inspections', 'media_files', 'detections',
    'violations', 'risk_assessments', 'recommendations', 'reports', 'notifications'
]

# Tables defined in SQLAlchemy models
model_tables = {}
for table_name, table in Base.metadata.tables.items():
    model_tables[table_name] = table

print("\nMIGRATION TABLES (from 0001_initial.py):")
for table in migration_tables:
    print(f"  - {table}")

print(f"\nMODEL TABLES (from SQLAlchemy models):")
for table_name in sorted(model_tables.keys()):
    print(f"  - {table_name}")

print("\n" + "=" * 70)
print("DISCREPANCIES")
print("=" * 70)

# Check for mismatches
print("\n1. TABLE NAME MISMATCHES:")
mismatches = {
    'sites': 'construction_sites',
    'violations': 'safety_violations'
}

for migration_name, model_name in mismatches.items():
    if model_name in model_tables:
        print(f"  ⚠️  Migration: '{migration_name}' → Model: '{model_name}'")

print("\n2. MISSING IN MIGRATION:")
# Tables in models but not in migration
migration_set = set(migration_tables)
model_set = set(model_tables.keys())

# Account for name changes
migration_normalized = migration_set.copy()
migration_normalized.discard('sites')
migration_normalized.discard('violations')
migration_normalized.discard('recommendations')  # May not have model
migration_normalized.add('construction_sites')
migration_normalized.add('safety_violations')
migration_normalized.add('ppe_compliance_results')
migration_normalized.add('corrective_actions')

missing_in_migration = model_set - migration_normalized
if missing_in_migration:
    for table in missing_in_migration:
        print(f"  ⚠️  {table}")
else:
    print("  ✅ None")

print("\n3. MISSING IN MODELS:")
# Tables in migration but not in models (accounting for renames)
expected_model_tables = {
    'users', 'construction_sites', 'inspections', 'media_files',
    'detections', 'safety_violations', 'risk_assessments', 
    'reports', 'notifications', 'ppe_compliance_results', 'corrective_actions'
}
missing_in_models = migration_normalized - model_set
if missing_in_models:
    for table in missing_in_models:
        print(f"  ⚠️  {table}")
else:
    print("  ✅ None")

print("\n4. MODEL DETAILS:")
print(f"\nTotal models: {len(model_tables)}")
for table_name, table in sorted(model_tables.items()):
    columns = [col.name for col in table.columns]
    print(f"\n{table_name}:")
    print(f"  Columns: {', '.join(columns[:5])}", end='')
    if len(columns) > 5:
        print(f" ... (+{len(columns)-5} more)")
    else:
        print()
    
    # Check for foreign keys
    fks = [fk.target_fullname for fk in table.foreign_keys]
    if fks:
        print(f"  Foreign keys: {', '.join(fks[:3])}", end='')
        if len(fks) > 3:
            print(f" ... (+{len(fks)-3} more)")
        else:
            print()

print("\n" + "=" * 70)
print("RECOMMENDATION")
print("=" * 70)
print("""
The existing SQLite database was created DIRECTLY from models,
NOT from the Alembic migration file.

This means:
1. The database uses current model table names (construction_sites, safety_violations)
2. The migration file uses old names (sites, violations)
3. The migration file is OUT OF SYNC with actual models

For PostgreSQL migration, we should:
1. Generate a NEW migration from current models
2. Mark the new migration as applied to PostgreSQL (without running it)
3. Keep SQLite database as-is (data preservation)
""")

print("\n" + "=" * 70)
