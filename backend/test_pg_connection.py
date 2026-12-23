"""Test PostgreSQL connection without modifying data."""
import sys
from sqlalchemy import create_engine, text

# Test different PostgreSQL URL formats
urls_to_test = [
    "postgresql+psycopg2://postgres:your_password@localhost:5432/constructai_db",
    "postgresql+psycopg://postgres:your_password@localhost:5432/constructai_db",
    "postgresql://postgres:your_password@localhost:5432/constructai_db",
]

print("=" * 70)
print("POSTGRESQL CONNECTION TEST")
print("=" * 70)
print("\nNote: This script tests connection URLs but does NOT modify any data.")
print("Replace 'your_password' with your actual PostgreSQL password.")
print("\n" + "=" * 70)

for i, url in enumerate(urls_to_test, 1):
    # Mask password in display
    display_url = url.replace("your_password", "****")
    print(f"\nTest {i}: {display_url}")
    print("-" * 70)
    
    try:
        # Create engine with minimal settings for testing
        engine = create_engine(url, pool_pre_ping=True, echo=False)
        
        # Try to connect
        with engine.connect() as conn:
            # Execute simple query
            result = conn.execute(text("SELECT version()"))
            version = result.fetchone()[0]
            
            # Check if constructai_db exists
            result = conn.execute(text(
                "SELECT datname FROM pg_database WHERE datname = 'constructai_db'"
            ))
            db_exists = result.fetchone() is not None
            
            print(f"✅ CONNECTION SUCCESSFUL")
            print(f"   PostgreSQL version: {version.split(',')[0]}")
            print(f"   Database 'constructai_db' exists: {db_exists}")
            print(f"   Driver: {url.split(':')[0].split('+')[1] if '+' in url else 'default'}")
            
            if db_exists:
                # Check for existing tables (without altering anything)
                result = conn.execute(text(
                    "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
                ))
                tables = [row[0] for row in result.fetchall()]
                print(f"   Existing tables: {len(tables)}")
                if tables:
                    print(f"   Tables: {', '.join(tables[:5])}", end='')
                    if len(tables) > 5:
                        print(f" ... (+{len(tables)-5} more)")
                    else:
                        print()
            
            print(f"\n   ✅ Recommended URL format: {display_url}")
            break  # Success, no need to test other formats
            
    except Exception as e:
        error_msg = str(e)
        print(f"❌ CONNECTION FAILED")
        print(f"   Error: {error_msg[:200]}")
        
        # Give helpful hints
        if "authentication failed" in error_msg.lower():
            print(f"   💡 Hint: Check username and password")
        elif "could not connect" in error_msg.lower():
            print(f"   💡 Hint: Check if PostgreSQL is running")
        elif "database" in error_msg.lower() and "does not exist" in error_msg.lower():
            print(f"   💡 Hint: Create database 'constructai_db' in pgAdmin")
        elif "psycopg2" in error_msg.lower():
            print(f"   💡 Hint: This URL format requires psycopg2")
        elif "psycopg" in error_msg.lower():
            print(f"   💡 Hint: This URL format requires psycopg3")

print("\n" + "=" * 70)
print("INSTRUCTIONS")
print("=" * 70)
print("""
To run this test with your credentials:

1. Edit this file and replace 'your_password' with your PostgreSQL password
2. If using a different username, replace 'postgres' 
3. If database is not 'constructai_db', update the database name
4. Run: python test_pg_connection.py

Your .env file should use the format that works above.

For psycopg2 (RECOMMENDED - already installed):
  DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/constructai_db

For psycopg3 (requires: pip install psycopg[binary]):
  DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/constructai_db
""")
print("=" * 70)
