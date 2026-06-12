"""
Scrapy settings for respectful web crawling.
Configured to avoid IP blocking and respect server resources.
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Bot name
BOT_NAME = "mso_data"

# Spider modules
SPIDER_MODULES = ["scraper.spiders"]
NEWSPIDER_MODULE = "scraper.spiders"

# ============================================================================
# RESPECTFUL CRAWLING SETTINGS
# ============================================================================

# User agent that identifies the scraper
USER_AGENT = os.getenv(
    "USER_AGENT",
    "MissoulaDataBot/1.0 (+https://github.com/yourusername/mso_data; contact@email.com)"
)

# Obey robots.txt - CRITICAL for responsible scraping
ROBOTSTXT_OBEY = True

# Download delay - seconds between requests (respectful crawling)
DOWNLOAD_DELAY = float(os.getenv("DOWNLOAD_DELAY", 3))

# Random download delay - randomize between 1x and 2x of DOWNLOAD_DELAY
RANDOMIZE_DOWNLOAD_DELAY = True

# Concurrent requests per domain
CONCURRENT_REQUESTS = int(os.getenv("CONCURRENT_REQUESTS", 1))

# Concurrent requests per IP
CONCURRENT_REQUESTS_PER_IP = 1

# Autothrottle - dynamically adjust delay based on server response
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 2
AUTOTHROTTLE_MAX_DELAY = 10
AUTOTHROTTLE_TARGET_CONCURRENCY = 1.0
AUTOTHROTTLE_DEBUG = False

# ============================================================================
# COOKIES AND RETRIES
# ============================================================================

# Disable cookies (for privacy and simplicity)
COOKIES_ENABLED = False

# Retry configuration
RETRY_TIMES = 3
RETRY_HTTP_CODES = [500, 502, 503, 504, 408, 429]

# Ignore SSL errors if needed (for government sites)
ROBOTSTXT_OBEY = True

# ============================================================================
# TIMEOUT AND CONNECTION
# ============================================================================

# Download timeout in seconds
DOWNLOAD_TIMEOUT = 30

# Maximum redirects
REDIRECT_MAX_TIMES = 5

# ============================================================================
# MIDDLEWARE
# ============================================================================

# Disable default middleware if needed
DOWNLOADER_MIDDLEWARES = {
    "scrapy.downloadermiddlewares.robotstxt.RobotsTxtMiddleware": 543,
    "scrapy.downloadermiddlewares.httpproxy.HttpProxyMiddleware": 750,
    "scrapy.downloadermiddlewares.downloadtimeout.DownloadTimeoutMiddleware": 350,
    "scrapy.downloadermiddlewares.defaultheaders.DefaultHeadersMiddleware": 400,
    "scrapy.downloadermiddlewares.useragent.UserAgentMiddleware": 500,
    "scrapy.downloadermiddlewares.retry.RetryMiddleware": 510,
    "scrapy.downloadermiddlewares.redirect.MetaRefreshMiddleware": 580,
    "scrapy.downloadermiddlewares.httpcache.HttpCacheMiddleware": 900,
}

# ============================================================================
# PIPELINES
# ============================================================================

ITEM_PIPELINES = {
    "scraper.pipelines.DuplicateCheckPipeline": 300,
    "scraper.pipelines.LocalMirrorPipeline": 350,
    "scraper.pipelines.FileDownloadPipeline": 400,
    "scraper.pipelines.DataCleaningPipeline": 500,
    "scraper.pipelines.DatabaseStoragePipeline": 600,
}

# ============================================================================
# LOGGING
# ============================================================================

LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s [%(name)s] %(levelname)s: %(message)s"
LOG_DATEFORMAT = "%Y-%m-%d %H:%M:%S"

# ============================================================================
# FILES AND STORAGE
# ============================================================================

# Media files download settings
MEDIA_ALLOW_REDIRECTS = True
MEDIA_FILES_URLS_FIELD = "file_urls"

# Directory to save downloaded files
FILES_STORE = os.path.abspath("data/raw")

# Create directories if they don't exist
os.makedirs(FILES_STORE, exist_ok=True)

# File extensions to download
FILES_URLS_FIELD = "file_urls"
FILES_RESULT_FIELD = "files"

# ============================================================================
# MEMORY AND PERFORMANCE
# ============================================================================

# Disable duplicate filtering (we handle it in pipeline)
DUPEFILTER_CLASS = "scrapy.dupefilters.RFPDupeFilter"
DUPEFILTER_DEBUG = False

# Memory debugging
MEMDEBUG_ENABLED = False

# ============================================================================
# SPIDER SETTINGS
# ============================================================================

# Close spider after N requests (useful for testing)
# Set to 0 to disable (default)
# CLOSESPIDER_PAGECOUNT = 0

# Close spider if no response for N seconds
CLOSESPIDER_TIMEOUT = 0

# ============================================================================
# DISTRIBUTED SETTINGS (for future use)
# ============================================================================

# Enable Redis for distributed scraping (optional)
# REDIS_HOST = 'localhost'
# REDIS_PORT = 6379
