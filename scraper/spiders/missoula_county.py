"""
Spider for scraping Missoula County government website.
Extracts documents, meeting minutes, PDFs, and other official records.
"""

import scrapy
from scrapy.linkextractors import LinkExtractor
from scrapy.spiders import CrawlSpider, Rule
from scrapy.http import Response
from datetime import datetime
from urllib.parse import urljoin, urlparse
import logging

from scraper.items import DocumentItem

logger = logging.getLogger(__name__)


class MissoulaCountySpider(CrawlSpider):
    """
    Crawls Missoula County government website (missoulacounty.gov).
    Follows links and extracts documents, PDFs, and meeting minutes.
    """

    name = "missoula_county"
    allowed_domains = ["missoulacounty.gov"]
    start_urls = ["https://www.missoulacounty.gov/"]

    # Custom settings for this spider
    custom_settings = {
        "DOWNLOAD_DELAY": 3,
        "CONCURRENT_REQUESTS": 1,
        "ROBOTSTXT_OBEY": True,
        "AUTOTHROTTLE_ENABLED": True,
    }

    # Link extractor rules
    rules = (
        # Follow all internal links
        Rule(
            LinkExtractor(
                allow=r"missoulacounty\.gov",
                deny=[
                    r"logout",
                    r"login",
                    r"search",
                    r"\.pdf$",  # Don't follow PDF links, download them instead
                ],
                canonicalize=True,
                unique=True,
            ),
            callback="parse_page",
            follow=True,
        ),
    )

    def parse_page(self, response: Response) -> DocumentItem:
        """
        Parse a page from Missoula County website.
        Extract title, content, and file links.
        """
        item = DocumentItem()

        # Basic page info
        item["url"] = response.url
        item["source_domain"] = "missoulacounty.gov"
        item["spider_name"] = self.name
        item["accessed_date"] = datetime.utcnow().isoformat()

        # Extract title
        title = response.xpath("//title/text()").get()
        if not title:
            title = response.xpath("//h1/text()").get()
        if title:
            item["title"] = title.strip()
        else:
            item["title"] = "Missoula County Document"

        # Determine document type
        document_type = self._extract_document_type(response)
        item["document_type"] = document_type

        # Extract main content
        html_content = response.text
        item["html_content"] = html_content

        # Extract text content (for indexing later)
        text_content = response.xpath("//main//text() | //article//text() | //body//text()").getall()
        item["text_content"] = " ".join([t.strip() for t in text_content if t.strip()])

        # Extract published date if available
        published_date = self._extract_date(response)
        if published_date:
            item["published_date"] = published_date

        # Extract PDFs and document links
        file_urls = self._extract_file_urls(response)
        if file_urls:
            item["file_urls"] = file_urls
            logger.info(f"Found {len(file_urls)} files on {response.url}")

        # Extract section/category
        section = self._extract_section(response)
        item["section"] = section

        # Extract tags
        tags = self._extract_tags(response)
        item["tags"] = tags

        logger.info(f"Scraped: {item['title']} ({item['document_type']})")

        yield item

    def _extract_document_type(self, response: Response) -> str:
        """Determine type of document based on URL and content."""
        url = response.url.lower()

        # Check URL patterns
        if "meeting" in url or "agenda" in url:
            return "meeting_minutes"
        elif "council" in url or "commission" in url:
            return "council_document"
        elif "planning" in url or "zoning" in url:
            return "planning_document"
        elif "ordinance" in url or "resolution" in url:
            return "ordinance"
        elif "budget" in url or "finance" in url:
            return "financial_document"
        elif "news" in url or "press" in url:
            return "news"
        elif "job" in url or "career" in url:
            return "job_posting"

        # Default to page
        return "page"

    def _extract_date(self, response: Response) -> str:
        """Extract publication date from page."""
        # Try common date selectors
        date_selectors = [
            "//meta[@property='article:published_time']/@content",
            "//meta[@name='publish_date']/@content",
            "//time/@datetime",
            "//span[@class='publish-date']/text()",
            "//div[@class='meta-date']/text()",
        ]

        for selector in date_selectors:
            date_str = response.xpath(selector).get()
            if date_str:
                return date_str.strip()

        return None

    def _extract_file_urls(self, response: Response) -> list:
        """Extract URLs for PDFs and documents."""
        file_urls = []

        # Find PDF links
        pdf_links = response.xpath(
            "//a[contains(@href, '.pdf') or contains(@href, '.docx') or "
            "contains(@href, '.xlsx') or contains(@href, '.doc')]/@href"
        ).getall()

        for link in pdf_links:
            full_url = urljoin(response.url, link)
            if full_url not in file_urls:
                file_urls.append(full_url)

        # Look for document download links
        doc_links = response.xpath("//a[contains(@class, 'download')]/@href").getall()
        for link in doc_links:
            full_url = urljoin(response.url, link)
            if full_url not in file_urls and not full_url.endswith(".pdf"):
                file_urls.append(full_url)

        return file_urls

    def _extract_section(self, response: Response) -> str:
        """Extract section/department from page."""
        url_parts = urlparse(response.url).path.split("/")

        # Try breadcrumb navigation
        breadcrumb = response.xpath("//nav[@class='breadcrumb']//a/text()").getall()
        if breadcrumb:
            return breadcrumb[0].strip() if breadcrumb else "Unknown"

        # Fall back to URL path
        if len(url_parts) > 1:
            return url_parts[1].replace("-", " ").title()

        return "General"

    def _extract_tags(self, response: Response) -> list:
        """Extract tags or categories from page."""
        tags = []

        # Look for explicit tags
        tag_elements = response.xpath("//a[@rel='tag']/text() | //span[@class='tag']/text()").getall()
        tags.extend([t.strip() for t in tag_elements])

        # Add document type as tag
        tags.append(self._extract_document_type(response))

        # Add section as tag
        section = self._extract_section(response)
        if section and section != "General":
            tags.append(section.lower().replace(" ", "_"))

        return list(set(tags))  # Remove duplicates


class MissoulaCitySpider(CrawlSpider):
    """
    Crawls Missoula City government website (ci.missoula.mt.us).
    Follows links and extracts documents, PDFs, and meeting minutes.
    """

    name = "missoula_city"
    allowed_domains = ["ci.missoula.mt.us"]
    start_urls = ["https://www.ci.missoula.mt.us/"]

    # Custom settings for this spider
    custom_settings = {
        "DOWNLOAD_DELAY": 3,
        "CONCURRENT_REQUESTS": 1,
        "ROBOTSTXT_OBEY": True,
        "AUTOTHROTTLE_ENABLED": True,
    }

    # Link extractor rules
    rules = (
        # Follow all internal links
        Rule(
            LinkExtractor(
                allow=r"ci\.missoula\.mt\.us",
                deny=[
                    r"logout",
                    r"login",
                    r"search",
                    r"\.pdf$",  # Don't follow PDF links, download them instead
                ],
                canonicalize=True,
                unique=True,
            ),
            callback="parse_page",
            follow=True,
        ),
    )

    def parse_page(self, response: Response) -> DocumentItem:
        """
        Parse a page from Missoula City website.
        Extract title, content, and file links.
        """
        item = DocumentItem()

        # Basic page info
        item["url"] = response.url
        item["source_domain"] = "ci.missoula.mt.us"
        item["spider_name"] = self.name
        item["accessed_date"] = datetime.utcnow().isoformat()

        # Extract title
        title = response.xpath("//title/text()").get()
        if not title:
            title = response.xpath("//h1/text()").get()
        if title:
            item["title"] = title.strip()
        else:
            item["title"] = "Missoula City Document"

        # Determine document type
        document_type = self._extract_document_type(response)
        item["document_type"] = document_type

        # Extract main content
        html_content = response.text
        item["html_content"] = html_content

        # Extract text content
        text_content = response.xpath("//main//text() | //article//text() | //body//text()").getall()
        item["text_content"] = " ".join([t.strip() for t in text_content if t.strip()])

        # Extract published date if available
        published_date = self._extract_date(response)
        if published_date:
            item["published_date"] = published_date

        # Extract PDFs and documents
        file_urls = self._extract_file_urls(response)
        if file_urls:
            item["file_urls"] = file_urls
            logger.info(f"Found {len(file_urls)} files on {response.url}")

        # Extract section/category
        section = self._extract_section(response)
        item["section"] = section

        # Extract tags
        tags = self._extract_tags(response)
        item["tags"] = tags

        logger.info(f"Scraped: {item['title']} ({item['document_type']})")

        yield item

    def _extract_document_type(self, response: Response) -> str:
        """Determine type of document based on URL and content."""
        url = response.url.lower()

        # Check URL patterns
        if "meeting" in url or "agenda" in url or "minute" in url:
            return "meeting_minutes"
        elif "council" in url or "commission" in url:
            return "council_document"
        elif "planning" in url or "zoning" in url:
            return "planning_document"
        elif "ordinance" in url or "resolution" in url:
            return "ordinance"
        elif "budget" in url or "finance" in url:
            return "financial_document"
        elif "news" in url or "press" in url:
            return "news"
        elif "job" in url or "career" in url:
            return "job_posting"

        return "page"

    def _extract_date(self, response: Response) -> str:
        """Extract publication date from page."""
        date_selectors = [
            "//meta[@property='article:published_time']/@content",
            "//meta[@name='publish_date']/@content",
            "//time/@datetime",
            "//span[@class='publish-date']/text()",
            "//div[@class='meta-date']/text()",
        ]

        for selector in date_selectors:
            date_str = response.xpath(selector).get()
            if date_str:
                return date_str.strip()

        return None

    def _extract_file_urls(self, response: Response) -> list:
        """Extract URLs for PDFs and documents."""
        file_urls = []

        # Find PDF links
        pdf_links = response.xpath(
            "//a[contains(@href, '.pdf') or contains(@href, '.docx') or "
            "contains(@href, '.xlsx') or contains(@href, '.doc')]/@href"
        ).getall()

        for link in pdf_links:
            full_url = urljoin(response.url, link)
            if full_url not in file_urls:
                file_urls.append(full_url)

        # Look for document download links
        doc_links = response.xpath("//a[contains(@class, 'download')]/@href").getall()
        for link in doc_links:
            full_url = urljoin(response.url, link)
            if full_url not in file_urls and not full_url.endswith(".pdf"):
                file_urls.append(full_url)

        return file_urls

    def _extract_section(self, response: Response) -> str:
        """Extract section/department from page."""
        url_parts = urlparse(response.url).path.split("/")

        # Try breadcrumb navigation
        breadcrumb = response.xpath("//nav[@class='breadcrumb']//a/text()").getall()
        if breadcrumb:
            return breadcrumb[0].strip() if breadcrumb else "Unknown"

        # Fall back to URL path
        if len(url_parts) > 1:
            return url_parts[1].replace("-", " ").title()

        return "General"

    def _extract_tags(self, response: Response) -> list:
        """Extract tags or categories from page."""
        tags = []

        # Look for explicit tags
        tag_elements = response.xpath("//a[@rel='tag']/text() | //span[@class='tag']/text()").getall()
        tags.extend([t.strip() for t in tag_elements])

        # Add document type as tag
        tags.append(self._extract_document_type(response))

        # Add section as tag
        section = self._extract_section(response)
        if section and section != "General":
            tags.append(section.lower().replace(" ", "_"))

        return list(set(tags))  # Remove duplicates
