"""
Smart sitemap-based spider for Missoula government websites.
Uses sitemaps instead of blind crawling for efficiency.
"""

import scrapy
from scrapy.http import Response
from datetime import datetime
from urllib.parse import urljoin, urlparse
import logging
import xml.etree.ElementTree as ET

from scraper.items import DocumentItem

logger = logging.getLogger(__name__)


class SitemapSpider(scrapy.Spider):
    """Base spider that uses sitemap.xml for efficient crawling."""

    name = None
    allowed_domains = []
    sitemap_url = None
    start_urls = []

    custom_settings = {
        "DOWNLOAD_DELAY": 3,
        "CONCURRENT_REQUESTS": 1,
        "ROBOTSTXT_OBEY": True,
        "AUTOTHROTTLE_ENABLED": True,
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.sitemap_urls = []

    def start_requests(self):
        """Start by fetching the sitemap."""
        if self.sitemap_url:
            logger.info(f"Fetching sitemap: {self.sitemap_url}")
            yield scrapy.Request(
                self.sitemap_url,
                callback=self.parse_sitemap,
            )

    def parse_sitemap(self, response: Response):
        """Parse sitemap.xml and extract URLs."""
        try:
            root = ET.fromstring(response.body)
            namespace = {'ns': 'http://www.sitemaps.org/schemas/sitemap/0.9'}

            urls = root.findall('.//ns:loc', namespace)
            if not urls:
                # Try without namespace
                urls = root.findall('.//loc')

            logger.info(f"Found {len(urls)} URLs in sitemap")

            for url_elem in urls:
                url = url_elem.text
                if url:
                    logger.debug(f"Queueing URL from sitemap: {url}")
                    yield scrapy.Request(
                        url,
                        callback=self.parse_page,
                    )

        except Exception as e:
            logger.error(f"Error parsing sitemap: {e}")

    def parse_page(self, response: Response):
        """Parse a page and extract content."""
        item = DocumentItem()

        item["url"] = response.url
        item["source_domain"] = urlparse(response.url).netloc
        item["spider_name"] = self.name
        item["accessed_date"] = datetime.utcnow().isoformat()

        # Extract title
        title = response.xpath("//title/text()").get()
        if not title:
            title = response.xpath("//h1/text()").get()
        item["title"] = title.strip() if title else "Untitled"

        # Extract document type from URL
        url_lower = response.url.lower()
        if "news" in url_lower or "article" in url_lower:
            item["document_type"] = "news"
        elif "meeting" in url_lower or "agenda" in url_lower or "minute" in url_lower:
            item["document_type"] = "meeting_minutes"
        elif "council" in url_lower or "commission" in url_lower:
            item["document_type"] = "council_document"
        elif "planning" in url_lower or "zoning" in url_lower:
            item["document_type"] = "planning_document"
        elif "budget" in url_lower or "finance" in url_lower:
            item["document_type"] = "financial_document"
        else:
            item["document_type"] = "page"

        # Extract main content
        item["html_content"] = response.text

        # Extract text
        text = response.xpath("//main//text() | //article//text() | //body//text()").getall()
        item["text_content"] = " ".join([t.strip() for t in text if t.strip()])

        # Extract PDFs and documents
        file_urls = []
        for link in response.xpath(
            "//a[contains(@href, '.pdf') or contains(@href, '.docx') or "
            "contains(@href, '.xlsx') or contains(@href, '.doc')]/@href"
        ).getall():
            full_url = urljoin(response.url, link)
            if full_url not in file_urls:
                file_urls.append(full_url)

        if file_urls:
            item["file_urls"] = file_urls
            logger.info(f"Found {len(file_urls)} files on {response.url}")

        # Section/category
        path_parts = urlparse(response.url).path.split("/")
        item["section"] = path_parts[1].replace("-", " ").title() if len(path_parts) > 1 else "General"

        # Tags
        tags = [item["document_type"], item["section"].lower().replace(" ", "_")]
        item["tags"] = list(set(tags))

        logger.info(f"Scraped: {item['title'][:60]} ({item['document_type']})")

        yield item


class MissoulaCountySitemapSpider(SitemapSpider):
    """Scrape Missoula County using sitemap."""

    name = "missoula_county_sitemap"
    allowed_domains = ["missoulacounty.gov"]
    sitemap_url = "https://www.missoulacounty.gov/sitemap.xml"


class MissoulaCitySitemapSpider(SitemapSpider):
    """Scrape Missoula City using sitemap."""

    name = "missoula_city_sitemap"
    allowed_domains = ["ci.missoula.mt.us"]
    sitemap_url = "https://www.ci.missoula.mt.us/sitemap.xml"
