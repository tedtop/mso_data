"""
Scrapy Pipelines for data processing, file downloads, database storage, and local mirroring.
"""

import os
import hashlib
import csv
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


class LocalMirrorPipeline:
    """
    Save all HTML and document metadata to local filesystem, mirroring website structure.
    Creates nested directories matching URL structure and maintains a CSV index.
    """

    def __init__(self):
        self.base_path = os.path.abspath("data/raw")
        self.mapping_file = os.path.join(self.base_path, "url_mapping.csv")
        os.makedirs(self.base_path, exist_ok=True)

        # Initialize CSV with headers if it doesn't exist
        if not os.path.exists(self.mapping_file):
            with open(self.mapping_file, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["original_url", "local_path", "domain", "document_type", "title", "timestamp"])

    def process_item(self, item, spider):
        """Save HTML and create mapping."""
        adapter = ItemAdapter(item)
        url = adapter.get("url")
        html_content = adapter.get("html_content")

        if not url or not html_content:
            return item

        try:
            # Parse URL to create nested directory structure
            parsed = urlparse(url)
            domain = parsed.netloc
            path_parts = parsed.path.strip("/").split("/")

            # Create directory structure: data/raw/domain/path/to/page/
            dir_path = os.path.join(self.base_path, domain, *path_parts[:-1] if path_parts[:-1] else [])
            os.makedirs(dir_path, exist_ok=True)

            # Determine filename
            if path_parts and path_parts[-1]:
                filename = path_parts[-1]
                if not filename.endswith(".html"):
                    filename += ".html"
            else:
                filename = "index.html"

            # Full file path
            file_path = os.path.join(dir_path, filename)

            # Save HTML file
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(html_content)

            # Calculate relative path for mapping
            relative_path = os.path.relpath(file_path, self.base_path)

            # Append to CSV mapping
            with open(self.mapping_file, "a", newline="") as f:
                writer = csv.writer(f)
                writer.writerow([
                    url,
                    relative_path,
                    domain,
                    adapter.get("document_type", "page"),
                    adapter.get("title", ""),
                    datetime.utcnow().isoformat()
                ])

            logger.info(f"Saved: {url} → {relative_path}")
            adapter["local_html_path"] = relative_path

        except Exception as e:
            logger.error(f"Error saving local mirror for {url}: {e}")

        return item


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
                    meta={
                        "source_domain": adapter.get("source_domain"),
                        "section": adapter.get("section"),
                        "tags": adapter.get("tags", []),
                        "downloaded_files": adapter.get("files", []),
                        "local_html_path": adapter.get("local_html_path"),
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
