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
            print("   Try: scrapy crawl missoula_county -s CLOSESPIDER_PAGECOUNT=5")
            return

        for i, doc in enumerate(docs, 1):
            print(f"\n[{i}] 📄 {doc.title[:70]}")
            print(f"    🔗 URL: {doc.url}")
            print(f"    📅 Type: {doc.document_type}")
            print(f"    ⏰ Scraped: {doc.created_at}")
            print(f"    📝 Text Length: {len(doc.content) if doc.content else 0} chars")
            print(f"    🏷️  Tags: {', '.join(doc.meta.get('tags', []) if doc.meta else [])}")

            # Show first 200 chars of content
            if doc.content:
                preview = doc.content[:200].replace('\n', ' ')
                print(f"    Preview: {preview}...")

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
