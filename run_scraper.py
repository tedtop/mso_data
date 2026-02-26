#!/usr/bin/env python3
"""
Script to run Scrapy spiders for scraping Missoula government websites.
Can run with different options for testing and production.
"""

import sys
import os
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings
import argparse


def run_spider(spider_name: str, max_pages: int = None, output_file: str = None):
    """
    Run a spider with specified settings.

    Args:
        spider_name: Name of spider to run ("missoula_county" or "missoula_city")
        max_pages: Maximum pages to scrape (for testing)
        output_file: Optional output file for results
    """

    # Get Scrapy settings
    settings = get_project_settings()

    # Configure settings for this run
    if max_pages:
        settings.set("CLOSESPIDER_PAGECOUNT", max_pages)
        print(f"🔍 Limiting to {max_pages} pages for testing")

    # Create process
    process = CrawlerProcess(settings)

    # Run spider
    print(f"🚀 Starting spider: {spider_name}")
    print(f"   County: https://www.missoulacounty.gov/")
    print(f"   City: https://www.ci.missoula.mt.us/")
    print(f"   With 3-second delays between requests (respectful crawling)")
    print()

    process.crawl(spider_name)
    process.start()

    print(f"✅ Spider {spider_name} completed!")


def main():
    """Parse arguments and run spider."""
    parser = argparse.ArgumentParser(
        description="Run Scrapy spiders for Missoula government websites"
    )

    parser.add_argument(
        "spider",
        choices=["county", "city", "both"],
        help="Which spider to run"
    )

    parser.add_argument(
        "--max-pages",
        type=int,
        default=None,
        help="Maximum pages to scrape (for testing)"
    )

    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output file for results"
    )

    args = parser.parse_args()

    # Map spider names
    spider_map = {
        "county": "missoula_county",
        "city": "missoula_city",
    }

    # Run spider(s)
    if args.spider == "both":
        for spider in ["county", "city"]:
            run_spider(spider_map[spider], args.max_pages, args.output)
    else:
        run_spider(spider_map[args.spider], args.max_pages, args.output)


if __name__ == "__main__":
    # Add project to path
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

    main()
