"""Test PostgreSQL connection with actual credentials."""
from sqlalchemy import create_engine, text
import sys

# PostgreSQL connection URL with provided credentials
pg_url = "postgresql+psycopg2://postgres:areeb123@localhost:5432/constructai_db"
display_url = "postgresql+psycopg2://postgres:****@localhost:5432/constructai_db"

print("=" * 70)
print("POSTGRESQL CONNECTION TEST")
print("=" * 70)
print(f"\nTesting: {display_url}")
print("-" * 70)

try:
    # Create engine
    engine = create_engine(pg_url, pool_pre_ping=True, echo=False)
    
    # Test connection
    with engine.connect() as conn:
        # Get PostgreSQL version
        result = conn.execute(text("SELECT version()"))
        version = result.fetchone()[0]
        
        # Check if database exists
        result = conn.execute(text(
            "SELECT datname FROM pg_database WHERE datname = 'constructai_db'"
        ))
        db_exists = result.fetchone() is not None
        
        # Check for existing tables
        result = conn.execute(text(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
        ))
        tables = [row[0] for row in result.fetchall()]
        
        print("✅ CONNECTION SUCCESSFUL")
        print(f"\nPostgreSQL Details:")
        print(f"  Version: {version.split(',')[0]}")
        print(f"  Database 'constructai_db': {'EXISTS' if db_exists else 'NOT FOUND'}")
        print(f"  Existing tables: {len(tables)}")
        
        if tables:
            print(f"  Tables found:")
            for table in sorted(tables):
                result = conn.execute(text(f'SELECT COUNT(*) FROM "{table}"'))
                count = result.fetchone()[0]
                print(f"    - {table}: {count} rows")
        else:
            print(f"  Database is EMPTY - ready for fresh schema")
        
        # Test write permission
        try:
            conn.execute(text("CREATE TABLE IF NOT EXISTS _connection_test (id INTEGER)"))
            conn.execute(text("DROP TABLE IF EXISTS _connection_test"))
            conn.commit()
            print(f"\n  Write permissions: ✅ VERIFIED")
        except Exception as e:
            print(f"\n  Write permissions: ❌ FAILED - {str(e)[:100]}")
        
        print("\n✅ PostgreSQL is ready for migration")
        print(f"✅ Recommended DATABASE_URL:")
        print(f"   {pg_url}")
        
except Exception as e:
    print("❌ CONNECTION FAILED")
    print(f"\nError: {str(e)}")
    
    error_msg = str(e).lower()
    print("\n💡 Troubleshooting:")
    
    if "password authentication failed" in error_msg:
        print("   - Check password: 'areeb123' is correct?")
        print("   - Verify user 'postgres' exists")
    elif "could not connect" in error_msg or "connection refused" in error_msg:
        print("   - Ensure PostgreSQL service is running")
        print("   - Check port 5432 is not blocked")
    elif "database" in error_msg and "does not exist" in error_msg:
        print("   - Create database 'constructai_db' in pgAdmin:")
        print("     Right-click Databases → Create → Database")
        print("     Name: constructai_db")
        print("     Owner: postgres")
    elif "psycopg2" in error_msg:
        print("   - psycopg2 driver issue")
        print("   - Run: pip install psycopg2-binary")
    
    sys.exit(1)

print("\n" + "=" * 70)
