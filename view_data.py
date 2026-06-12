#!/usr/bin/env python3
"""
Quick script to view all scraped documents in the database.
Run this to see what data has been collected.
"""

import sys
import os
from shared.database import get_db_session
from shared.models import Document
import json

def main():
    """Display all documents in database."""

    with get_db_session() as db:
        docs = db.query(Document).order_by(Document.created_at.desc()).all()

        print("\n" + "=" * 100)
        print(f"📊 DOCUMENTS IN DATABASE: {len(docs)} total")
        print("=" * 100)

        if not docs:
            print("\n⚠️  No documents found. Have you run the scraper yet?")
            print("   Try: python run_scraper_production.py county")
            return

        for i, doc in enumerate(docs, 1):
            print(f"\n[{i}] 📄 {doc.title[:70]}")
            print(f"    🔗 URL: {doc.url}")
            print(f"    📅 Type: {doc.document_type}")
            print(f"    ⏰ Scraped: {doc.created_at}")

            # Show local file path if available
            if doc.meta and doc.meta.get('local_html_path'):
                print(f"    📁 Local: data/raw/{doc.meta.get('local_html_path')}")

            # Show tags and downloaded files
            tags = ', '.join(doc.meta.get('tags', []) if doc.meta else [])
            if tags:
                print(f"    🏷️  Tags: {tags}")

            files = doc.meta.get('downloaded_files', []) if doc.meta else []
            if files:
                print(f"    📎 Files: {len(files)} downloaded")

        print("\n" + "=" * 100)
        print(f"✅ Total: {len(docs)} documents | View in PGAdmin at http://localhost:5050")
        print("=" * 100 + "\n")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\n💡 Make sure:")
        print("   1. Docker containers are running: docker-compose up")
        print("   2. Virtual environment is activated: source .venv/bin/activate")
        print("   3. PostgreSQL is running (wait 10 seconds after docker-compose up)")
        sys.exit(1)
