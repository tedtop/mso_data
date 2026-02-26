"""
Scrapy Item definitions for scraped data from Missoula government websites.
"""

import scrapy


class DocumentItem(scrapy.Item):
    """
    Represents a document scraped from government websites.
    Can be a web page, PDF, meeting minutes, etc.
    """

    # Unique identifier
    url = scrapy.Field()

    # Document metadata
    title = scrapy.Field()
    document_type = scrapy.Field()  # "page", "pdf", "meeting_minutes", "city_plan", etc.
    published_date = scrapy.Field()  # ISO format: YYYY-MM-DD or full datetime
    accessed_date = scrapy.Field()  # When we scraped it

    # Content
    html_content = scrapy.Field()  # Raw HTML
    text_content = scrapy.Field()  # Extracted text (optional, for preprocessing)

    # File handling
    file_urls = scrapy.Field()  # List of URLs to download (PDFs, docs, etc.)
    files = scrapy.Field()  # Downloaded file paths (populated by pipeline)
    file_names = scrapy.Field()  # Original file names

    # Metadata
    source_domain = scrapy.Field()  # "missoulacounty.gov" or "ci.missoula.mt.us"
    page_language = scrapy.Field()  # Language of page content
    is_pdf = scrapy.Field()  # Boolean: is this a PDF link?
    file_type = scrapy.Field()  # "pdf", "docx", "xlsx", etc.

    # Relationships
    parent_url = scrapy.Field()  # URL of the page that linked to this document
    section = scrapy.Field()  # Section of website (e.g., "City Council", "Parks", "Planning")
    tags = scrapy.Field()  # List of tags for categorization

    # Scraping metadata
    scraped_at = scrapy.Field()  # When we scraped this
    spider_name = scrapy.Field()  # Which spider scraped this

    # Error handling
    errors = scrapy.Field()  # List of errors encountered while scraping


class PDFItem(scrapy.Item):
    """
    Represents a PDF or document file found on government websites.
    """

    url = scrapy.Field()
    file_name = scrapy.Field()
    file_path = scrapy.Field()  # Local path after download
    document_type = scrapy.Field()  # "meeting_minutes", "city_plan", "ordinance", etc.
    published_date = scrapy.Field()
    source_url = scrapy.Field()  # URL of page that linked to this PDF
    source_domain = scrapy.Field()
    file_size = scrapy.Field()  # In bytes
    downloaded = scrapy.Field()  # Boolean: was it successfully downloaded?
    errors = scrapy.Field()
