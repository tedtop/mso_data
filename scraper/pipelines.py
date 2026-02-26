"""
Scrapy Pipelines for data processing, file downloads, and database storage.
"""

import os
import hashlib
from urllib.parse import urlparse
from datetime import datetime
from typing import Set, Optional
import logging

from scrapy.pipelines.files import FilesPipeline
from scrapy.exceptions import DropItem
from scrapy import Request
from itemadapter import ItemAdapter

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.database import get_db_session
from shared.models import Document


logger = logging.getLogger(__name__)


class DuplicateCheckPipeline:
    """
    Check for duplicate URLs - don't scrape the same page twice.
    """

    def __init__(self):
        self.ids_seen: Set[str] = set()

    def process_item(self, item, spider):
        """Check if URL has already been scraped."""
        adapter = ItemAdapter(item)
        url = adapter.get("url")

        if not url:
            raise DropItem(f"Missing URL in {item}")

        if url in self.ids_seen:
            raise DropItem(f"Duplicate item found: {url}")

        # Check if URL exists in database
        with get_db_session() as db:
            existing = db.query(Document).filter(Document.url == url).first()
            if existing:
                logger.info(f"URL already in database: {url}")
                raise DropItem(f"URL already in database: {url}")

        self.ids_seen.add(url)
        return item


class FileDownloadPipeline(FilesPipeline):
    """
    Download PDF files and other documents linked from pages.
    Extends Scrapy's built-in FilesPipeline.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.files_store = os.path.abspath("data/raw")
        os.makedirs(self.files_store, exist_ok=True)

    def get_media_requests(self, item, info):
        """Generate download requests for files."""
        adapter = ItemAdapter(item)
        file_urls = adapter.get("file_urls", [])

        for file_url in file_urls:
            yield Request(file_url, meta={"dont_obey_robotstxt": False})

    def file_path(self, request, response=None, info=None, *, item=None):
        """Generate storage path for downloaded files."""
        # Parse URL to get file name
        url_path = urlparse(request.url).path
        file_name = os.path.basename(url_path)

        if not file_name or "." not in file_name:
            # Create a name from URL hash if no extension
            url_hash = hashlib.md5(request.url.encode()).hexdigest()
            file_name = f"{url_hash}.pdf"

        # Organize by domain and date
        adapter = ItemAdapter(item)
        domain = adapter.get("source_domain", "unknown")
        date_folder = datetime.now().strftime("%Y%m%d")

        path = f"{domain}/{date_folder}/{file_name}"
        logger.info(f"Downloading: {request.url} → {path}")

        return path

    def item_completed(self, results, item, info):
        """Called when all files for item are downloaded."""
        adapter = ItemAdapter(item)
        file_paths = [x["path"] for ok, x in results if ok]

        if file_paths:
            adapter["files"] = file_paths
            logger.info(f"Downloaded {len(file_paths)} files for {adapter.get('url')}")
        else:
            file_urls = adapter.get("file_urls", [])
            if file_urls:
                logger.warning(f"Failed to download {len(file_urls)} files for {adapter.get('url')}")

        return item


class DataCleaningPipeline:
    """
    Clean and normalize scraped data.
    Remove extra whitespace, validate URLs, normalize dates, etc.
    """

    def process_item(self, item, spider):
        """Clean item data."""
        adapter = ItemAdapter(item)

        # Clean title
        title = adapter.get("title", "").strip()
        if title:
            title = " ".join(title.split())  # Remove extra whitespace
            adapter["title"] = title
        else:
            adapter["title"] = "Untitled"

        # Normalize URL
        url = adapter.get("url", "").strip()
        if url:
            # Remove fragments and query parameters for consistency
            url = url.split("#")[0]
            adapter["url"] = url

        # Clean document type
        doc_type = adapter.get("document_type", "page").lower().strip()
        adapter["document_type"] = doc_type

        # Set accessed date if not present
        if not adapter.get("accessed_date"):
            adapter["accessed_date"] = datetime.utcnow().isoformat()

        # Clean tags
        tags = adapter.get("tags", [])
        if tags:
            tags = [tag.strip().lower() for tag in tags if tag.strip()]
            adapter["tags"] = list(set(tags))  # Remove duplicates

        # Set spider name if not present
        if not adapter.get("spider_name"):
            adapter["spider_name"] = spider.name

        return item


class DatabaseStoragePipeline:
    """
    Store scraped documents in PostgreSQL database.
    """

    def process_item(self, item, spider):
        """Save item to database."""
        adapter = ItemAdapter(item)

        try:
            with get_db_session() as db:
                # Create document record
                doc = Document(
                    url=adapter.get("url"),
                    title=adapter.get("title"),
                    document_type=adapter.get("document_type"),
                    published_date=adapter.get("published_date"),
                    content=adapter.get("text_content"),
                    raw_html=adapter.get("html_content"),
                    meta={
                        "source_domain": adapter.get("source_domain"),
                        "page_language": adapter.get("page_language"),
                        "file_type": adapter.get("file_type"),
                        "parent_url": adapter.get("parent_url"),
                        "section": adapter.get("section"),
                        "tags": adapter.get("tags", []),
                        "downloaded_files": adapter.get("files", []),
                        "is_pdf": adapter.get("is_pdf", False),
                    },
                )

                db.add(doc)
                db.commit()

                logger.info(f"Stored document in DB: {adapter.get('url')}")

        except Exception as e:
            logger.error(f"Error storing document: {e}")
            adapter["errors"] = [str(e)]
            raise

        return item
