#!/usr/bin/env python3
"""
Test database connection and initialization.
Verifies that PostgreSQL + pgvector is running and tables are created.
"""

import sys
from sqlalchemy import text, inspect

# Add project to path
sys.path.insert(0, '/Users/Ted/src/mso_data')

from shared.config import settings
from shared.database import engine, init_db, get_db_session
from shared.models import Base


def test_connection():
    """Test basic database connection."""
    print(f"📊 Testing database connection...")
    print(f"   Using: {settings.database_url[:50]}...")

    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            print(f"✅ Connection successful!")
            return True
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return False


def test_pgvector():
    """Test pgvector extension."""
    print(f"\n🔍 Testing pgvector extension...")

    try:
        with engine.connect() as conn:
            result = conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            result = conn.execute(text("SELECT version()"))
            version = result.scalar()
            print(f"✅ pgvector available")
            print(f"   {version[:60]}...")
            return True
    except Exception as e:
        print(f"❌ pgvector test failed: {e}")
        return False


def test_tables():
    """Test database tables."""
    print(f"\n📋 Creating tables...")

    try:
        init_db()
        print(f"✅ Tables created successfully!")

        # Check tables
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        print(f"   Tables: {', '.join(tables)}")
        return True
    except Exception as e:
        print(f"❌ Table creation failed: {e}")
        return False


def test_insert():
    """Test basic insert and retrieval."""
    print(f"\n➕ Testing insert/retrieval...")

    try:
        from shared.models import Document

        with get_db_session() as db:
            # Create test document
            test_doc = Document(
                url="http://example.com/test",
                title="Test Document",
                document_type="test",
                metadata={"test": True}
            )
            db.add(test_doc)
            db.commit()

            # Retrieve it
            doc = db.query(Document).filter(
                Document.url == "http://example.com/test"
            ).first()

            if doc:
                print(f"✅ Insert/retrieval successful!")
                print(f"   Created: {doc.title} ({doc.url})")

                # Clean up
                db.delete(doc)
                db.commit()
                print(f"✅ Cleanup successful!")
                return True
            else:
                print(f"❌ Could not retrieve inserted document")
                return False
    except Exception as e:
        print(f"❌ Insert/retrieval failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("🚀 MSO Data RAG - Database Setup Test")
    print("=" * 60)

    results = []

    # Run tests
    results.append(("Connection", test_connection()))
    results.append(("pgvector", test_pgvector()))
    results.append(("Tables", test_tables()))
    results.append(("Insert/Retrieval", test_insert()))

    # Summary
    print("\n" + "=" * 60)
    print("📊 Test Summary")
    print("=" * 60)

    all_passed = True
    for test_name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}: {test_name}")
        if not passed:
            all_passed = False

    print("=" * 60)

    if all_passed:
        print("🎉 All tests passed! Database is ready.")
        return 0
    else:
        print("⚠️  Some tests failed. Check the output above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
