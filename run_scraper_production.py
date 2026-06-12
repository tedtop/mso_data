#!/usr/bin/env python3
"""
Production scraper runner with error handling, logging, and job tracking.
Runs unsupervised with automatic error recovery and detailed logging.
"""

import sys
import os
import subprocess
import time
import json
import signal
import logging
from datetime import datetime
from typing import Optional

# Add project to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from shared.database import get_db_session
from shared.models import ScrapeJob, Document
from shared.config import settings

# Setup logging
os.makedirs("logs", exist_ok=True)
log_file = f"logs/scraper_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)


class ProductionScraperRunner:
    """Runs scraper with error handling and job tracking."""

    def __init__(self, spider_name: str, max_pages: Optional[int] = None):
        """
        Initialize scraper runner.

        Args:
            spider_name: Name of spider ("missoula_county" or "missoula_city")
            max_pages: Optional max pages to scrape (for testing)
        """
        self.spider_name = spider_name
        self.max_pages = max_pages
        self.domain = "missoulacounty.gov" if "county" in spider_name else "ci.missoula.mt.us"
        self.job_id = None
        self.start_time = None
        self.end_time = None
        self.should_stop = False

    def setup_signal_handlers(self):
        """Setup graceful shutdown on Ctrl+C."""

        def signal_handler(signum, frame):
            logger.warning("Graceful shutdown initiated...")
            self.should_stop = True

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

    def create_job(self):
        """Create job record in database."""
        with get_db_session() as db:
            # Check if there's an incomplete job for this domain
            existing_job = (
                db.query(ScrapeJob)
                .filter(ScrapeJob.domain == self.domain)
                .filter(ScrapeJob.status == "running")
                .first()
            )

            if existing_job:
                logger.warning(
                    f"Found existing running job for {self.domain}. "
                    f"Resuming job {existing_job.id}..."
                )
                self.job_id = existing_job.id
                return existing_job.id

            # Create new job
            job = ScrapeJob(
                domain=self.domain,
                status="running",
                started_at=datetime.utcnow(),
            )
            db.add(job)
            db.commit()
            self.job_id = job.id

            logger.info(f"Created new scrape job {self.job_id} for {self.domain}")
            return self.job_id

    def update_job(self, status: str, pages_scraped: int = None, error: str = None):
        """Update job record in database."""
        with get_db_session() as db:
            job = db.query(ScrapeJob).filter(ScrapeJob.id == self.job_id).first()

            if not job:
                logger.error(f"Job {self.job_id} not found")
                return

            job.status = status

            if pages_scraped is not None:
                job.pages_scraped = pages_scraped

            if status == "completed":
                job.completed_at = datetime.utcnow()
            elif status == "failed":
                job.completed_at = datetime.utcnow()
                job.error_log = {"error": error, "timestamp": datetime.utcnow().isoformat()}

            db.commit()
            logger.info(f"Updated job {self.job_id}: status={status}")

    def get_page_count(self) -> int:
        """Get current document count from database."""
        with get_db_session() as db:
            return db.query(Document).count()

    def run_spider(self, attempt: int = 1, max_attempts: int = 3) -> bool:
        """
        Run the Scrapy spider with error handling.

        Args:
            attempt: Current attempt number
            max_attempts: Maximum retry attempts

        Returns:
            True if successful, False if failed
        """
        if self.should_stop:
            logger.info("Shutdown signal received, stopping scraper")
            return False

        try:
            initial_count = self.get_page_count()

            logger.info(f"Starting {self.spider_name} spider (attempt {attempt}/{max_attempts})...")
            logger.info(f"Current document count: {initial_count}")

            # Build command
            cmd = ["scrapy", "crawl", self.spider_name]

            if self.max_pages:
                cmd.extend(["-s", f"CLOSESPIDER_PAGECOUNT={self.max_pages}"])
                logger.info(f"Running with limit of {self.max_pages} pages")

            # Run spider
            start_time = time.time()
            result = subprocess.run(
                cmd,
                check=False,  # Don't raise exception on non-zero exit
                timeout=3600 * 6,  # 6 hour timeout
            )

            elapsed = time.time() - start_time
            final_count = self.get_page_count()
            pages_added = final_count - initial_count

            if result.returncode == 0:
                logger.info(
                    f"✅ Spider completed successfully in {elapsed/60:.1f} minutes. "
                    f"Added {pages_added} documents (total: {final_count})"
                )
                self.update_job("completed", pages_scraped=final_count)
                return True
            else:
                logger.error(f"Spider exited with code {result.returncode}")

                # Retry logic
                if attempt < max_attempts:
                    wait_time = 2 ** attempt  # Exponential backoff: 2, 4, 8 seconds
                    logger.info(
                        f"Retrying in {wait_time} seconds... (attempt {attempt + 1}/{max_attempts})"
                    )
                    time.sleep(wait_time)
                    return self.run_spider(attempt=attempt + 1, max_attempts=max_attempts)
                else:
                    logger.error(f"All {max_attempts} attempts failed")
                    self.update_job("failed", error=f"Spider exited with code {result.returncode}")
                    return False

        except subprocess.TimeoutExpired:
            logger.error("Spider timed out after 6 hours")
            self.update_job("failed", error="Spider timeout after 6 hours")
            return False

        except KeyboardInterrupt:
            logger.warning("Spider interrupted by user")
            self.update_job("interrupted", pages_scraped=self.get_page_count())
            return False

        except Exception as e:
            logger.error(f"Error running spider: {e}", exc_info=True)
            self.update_job("failed", error=str(e))
            return False

    def print_summary(self):
        """Print final summary."""
        with get_db_session() as db:
            total_docs = db.query(Document).count()

            by_type = (
                db.query(
                    Document.document_type, __import__("sqlalchemy").func.count()
                )
                .group_by(Document.document_type)
                .all()
            )

            print()
            print("╔════════════════════════════════════════════════════════════════════════╗")
            print("║                    SCRAPING SUMMARY                                    ║")
            print("╚════════════════════════════════════════════════════════════════════════╝")
            print()
            print(f"Spider: {self.spider_name}")
            print(f"Domain: {self.domain}")
            print(f"Job ID: {self.job_id}")
            print(f"Log file: {log_file}")
            print()
            print(f"Total documents: {total_docs}")
            print()
            print("Documents by type:")
            for doc_type, count in sorted(by_type, key=lambda x: x[1], reverse=True):
                print(f"  {doc_type:20s}: {count:4d}")
            print()
            print("╚════════════════════════════════════════════════════════════════════════╝")
            print()

    def run(self) -> int:
        """Main execution."""
        self.setup_signal_handlers()
        self.start_time = datetime.utcnow()

        try:
            logger.info("=" * 80)
            logger.info(f"🚀 Starting production scraper: {self.spider_name}")
            logger.info(f"Log file: {log_file}")
            logger.info("=" * 80)

            # Create job record
            self.create_job()

            # Run spider
            success = self.run_spider()

            # Print summary
            self.print_summary()

            # Log final status
            if success:
                logger.info("✅ Scraping completed successfully")
                return 0
            else:
                logger.error("❌ Scraping failed")
                return 1

        except Exception as e:
            logger.error(f"Fatal error: {e}", exc_info=True)
            self.update_job("failed", error=f"Fatal error: {str(e)}")
            return 1

        finally:
            self.end_time = datetime.utcnow()
            elapsed = (self.end_time - self.start_time).total_seconds()
            logger.info(f"Total execution time: {elapsed/60:.1f} minutes")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Run scraper in production mode")

    parser.add_argument(
        "spider",
        choices=["county", "city"],
        help="Which spider to run",
    )

    parser.add_argument(
        "--max-pages",
        type=int,
        default=None,
        help="Maximum pages to scrape (for testing)",
    )

    parser.add_argument(
        "--both",
        action="store_true",
        help="Run both spiders sequentially",
    )

    args = parser.parse_args()

    # Map spider names
    spider_map = {
        "county": "missoula_county",
        "city": "missoula_city",
    }

    spiders_to_run = []

    if args.both:
        spiders_to_run = ["county", "city"]
    else:
        spiders_to_run = [args.spider]

    # Run spiders
    all_success = True

    for spider in spiders_to_run:
        logger.info(f"\n{'='*80}")
        logger.info(f"Starting spider: {spider}")
        logger.info(f"{'='*80}\n")

        runner = ProductionScraperRunner(spider_map[spider], max_pages=args.max_pages)
        result = runner.run()

        if result != 0:
            all_success = False

        # Wait between spiders
        if spider != spiders_to_run[-1]:
            logger.info("Waiting 30 seconds before next spider...")
            time.sleep(30)

    return 0 if all_success else 1


if __name__ == "__main__":
    sys.exit(main())
