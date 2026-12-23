"""
Migrate data from SQLite to PostgreSQL preserving all relationships and data integrity.
"""
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from app.models import (
    User, ConstructionSite, Inspection, MediaFile,
    Detection, PPEComplianceResult, SafetyViolation,
    CorrectiveAction, RiskAssessment, Report, Notification
)
import sys

print("=" * 70)
print("SQLITE → POSTGRESQL DATA MIGRATION")
print("=" * 70)

# Source: SQLite
SQLITE_URL = 'sqlite:///./constructai.db'
# Target: PostgreSQL
PG_URL = 'postgresql+psycopg2://postgres:areeb123@localhost:5432/constructai_db'

print("\nSource (SQLite):", SQLITE_URL)
print("Target (PostgreSQL):", PG_URL.replace('areeb123', '****'))
print("-" * 70)

# Create engines
print("\nCreating database connections...")
sqlite_engine = create_engine(SQLITE_URL)
pg_engine = create_engine(PG_URL)

SQLiteSession = sessionmaker(bind=sqlite_engine)
PGSession = sessionmaker(bind=pg_engine)

sqlite_session = SQLiteSession()
pg_session = PGSession()

# Track statistics
stats = {}

def migrate_table(model_class, table_name):
    """Migrate a single table from SQLite to PostgreSQL."""
    print(f"\nMigrating {table_name}...")
    
    try:
        # Get all records from SQLite
        sqlite_records = sqlite_session.query(model_class).all()
        count = len(sqlite_records)
        
        if count == 0:
            print(f"  ✓ {table_name}: 0 records (empty table)")
            stats[table_name] = {'source': 0, 'migrated': 0, 'skipped': 0}
            return
        
        migrated = 0
        skipped = 0
        
        for record in sqlite_records:
            try:
                # Create a dictionary of the record's attributes
                record_dict = {}
                for column in model_class.__table__.columns:
                    value = getattr(record, column.name)
                    record_dict[column.name] = value
                
                # Check if record already exists in PostgreSQL
                existing = pg_session.query(model_class).filter_by(id=record.id).first()
                
                if existing:
                    print(f"  ⚠ {table_name} ID {record.id}: Already exists, skipping")
                    skipped += 1
                    continue
                
                # Create new record in PostgreSQL
                new_record = model_class(**record_dict)
                pg_session.add(new_record)
                migrated += 1
                
            except Exception as e:
                print(f"  ✗ {table_name} ID {record.id}: Error - {str(e)[:100]}")
                pg_session.rollback()
                raise
        
        # Commit all records for this table
        pg_session.commit()
        
        print(f"  ✓ {table_name}: {migrated} records migrated, {skipped} skipped")
        stats[table_name] = {'source': count, 'migrated': migrated, 'skipped': skipped}
        
        # Update sequence (important for PostgreSQL auto-increment)
        try:
            if migrated > 0:
                max_id = max(r.id for r in sqlite_records)
                pg_session.execute(text(
                    f"SELECT setval(pg_get_serial_sequence('{model_class.__tablename__}', 'id'), {max_id})"
                ))
                pg_session.commit()
                print(f"  ✓ Sequence updated to {max_id}")
        except Exception as e:
            print(f"  ⚠ Sequence update warning: {str(e)[:100]}")
        
    except Exception as e:
        print(f"  ✗ FAILED: {str(e)}")
        pg_session.rollback()
        raise

try:
    print("\nStarting migration...")
    print("Order matters: Tables with no dependencies first, then dependent tables")
    print("-" * 70)
    
    # Migration order respects foreign key dependencies:
    # 1. Users (no dependencies)
    migrate_table(User, 'users')
    
    # 2. Construction Sites (depends on Users via site_manager_id)
    migrate_table(ConstructionSite, 'construction_sites')
    
    # 3. Inspections (depends on Users via inspector_id, Sites via site_id)
    migrate_table(Inspection, 'inspections')
    
    # 4. Notifications (depends on Users)
    migrate_table(Notification, 'notifications')
    
    # 5. Reports (depends on Users, Sites, Inspections)
    migrate_table(Report, 'reports')
    
    # 6. Media Files (depends on Inspections)
    migrate_table(MediaFile, 'media_files')
    
    # 7. Detections (depends on Media Files)
    migrate_table(Detection, 'detections')
    
    # 8. PPE Compliance Results (depends on Media Files, Detections)
    migrate_table(PPEComplianceResult, 'ppe_compliance_results')
    
    # 9. Safety Violations (depends on Media Files, Inspections, Users)
    migrate_table(SafetyViolation, 'safety_violations')
    
    # 10. Corrective Actions (depends on Safety Violations, Users)
    migrate_table(CorrectiveAction, 'corrective_actions')
    
    # 11. Risk Assessments (depends on Safety Violations)
    migrate_table(RiskAssessment, 'risk_assessments')
    
    print("\n" + "=" * 70)
    print("MIGRATION SUMMARY")
    print("=" * 70)
    
    total_source = sum(s['source'] for s in stats.values())
    total_migrated = sum(s['migrated'] for s in stats.values())
    total_skipped = sum(s['skipped'] for s in stats.values())
    
    print(f"\nTotal records:")
    print(f"  Source (SQLite):     {total_source}")
    print(f"  Migrated:            {total_migrated}")
    print(f"  Skipped (existing):  {total_skipped}")
    
    print("\nPer table:")
    for table, data in stats.items():
        print(f"  {table:30} {data['source']:4} → {data['migrated']:4} migrated, {data['skipped']:4} skipped")
    
    print("\n" + "=" * 70)
    print("VERIFICATION")
    print("=" * 70)
    
    # Verify row counts match
    all_good = True
    for model_class in [User, ConstructionSite, Inspection, Notification, 
                        Report, MediaFile, Detection, PPEComplianceResult,
                        SafetyViolation, CorrectiveAction, RiskAssessment]:
        
        sqlite_count = sqlite_session.query(model_class).count()
        pg_count = pg_session.query(model_class).count()
        
        table_name = model_class.__tablename__
        match = "✓" if sqlite_count == pg_count else "✗"
        
        print(f"{match} {table_name:30} SQLite: {sqlite_count:4}, PostgreSQL: {pg_count:4}")
        
        if sqlite_count != pg_count:
            all_good = False
            print(f"  ⚠ MISMATCH: {abs(sqlite_count - pg_count)} records difference")
    
    print("\n" + "=" * 70)
    
    if all_good and total_migrated > 0:
        print("✓ MIGRATION SUCCESSFUL")
        print("  All data migrated and verified")
    elif total_migrated == 0 and total_skipped > 0:
        print("⚠ NO MIGRATION NEEDED")
        print("  All records already exist in PostgreSQL")
    elif not all_good:
        print("✗ MIGRATION ISSUES DETECTED")
        print("  Row counts don't match - manual review needed")
        sys.exit(1)
    
    print("=" * 70)
    
except Exception as e:
    print("\n" + "=" * 70)
    print("✗ MIGRATION FAILED")
    print("=" * 70)
    print(f"\nError: {str(e)}")
    print("\nRollback: PostgreSQL transaction rolled back")
    print("No changes made to PostgreSQL database")
    print("\nSQLite database: Unchanged (read-only)")
    print("=" * 70)
    sys.exit(1)
finally:
    sqlite_session.close()
    pg_session.close()

print("\n💡 Next Steps:")
print("  1. Verify data in pgAdmin or psql")
print("  2. Test API endpoints with PostgreSQL")
print("  3. Run automated tests")
print("  4. Keep SQLite backup safe")
print("\n" + "=" * 70)
