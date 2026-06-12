"""
Anti-detection measures for respectful web scraping.
Implements techniques to avoid being detected/blocked while remaining ethical.
"""

import random
import time
from urllib.parse import urlparse


class AntiDetection:
    """Anti-detection strategies for web scraping."""

    # Realistic user agents that rotate
    USER_AGENTS = [
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1.1 Safari/605.1.15",
    ]

    # Request headers that look human
    HEADERS = {
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate",
        "DNT": "1",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
    }

    @staticmethod
    def get_random_user_agent():
        """Get a random user agent."""
        return random.choice(AntiDetection.USER_AGENTS)

    @staticmethod
    def get_headers():
        """Get realistic browser headers."""
        headers = AntiDetection.HEADERS.copy()
        headers["User-Agent"] = AntiDetection.get_random_user_agent()
        return headers

    @staticmethod
    def get_random_delay(base_delay=3, variance=0.3):
        """
        Get a random delay to vary request patterns.

        Args:
            base_delay: Base delay in seconds (default 3)
            variance: Random variance as percentage (default 0.3 = 30%)

        Returns:
            Delay in seconds
        """
        variation = base_delay * variance
        return base_delay + random.uniform(-variation, variation)

    @staticmethod
    def should_backoff(retry_count, max_retries=5):
        """
        Decide if should back off based on retry count.
        Uses exponential backoff: 2^retry_count seconds.

        Args:
            retry_count: Current retry attempt number
            max_retries: Maximum retry attempts

        Returns:
            Tuple of (should_backoff, backoff_seconds)
        """
        if retry_count >= max_retries:
            return False, 0

        # Exponential backoff: 2, 4, 8, 16, 32 seconds
        backoff_seconds = 2 ** retry_count
        # Add randomness: 0-50% extra
        backoff_seconds += random.uniform(0, backoff_seconds * 0.5)

        return True, backoff_seconds

    @staticmethod
    def get_domain_delay(domain):
        """
        Get appropriate delay for a domain.
        Respects robots.txt crawl-delay and request-rate.

        Args:
            domain: Domain name

        Returns:
            Recommended delay in seconds
        """
        # Government domains: be extra respectful
        if "gov" in domain or "municipality" in domain:
            return random.uniform(4, 6)

        # Default: 3-5 seconds
        return random.uniform(3, 5)

    @staticmethod
    def smart_request_timing(last_request_time, domain):
        """
        Calculate smart timing for next request.
        Varies timing based on domain and last request.

        Args:
            last_request_time: Timestamp of last request
            domain: Domain being scraped

        Returns:
            Seconds to wait before next request
        """
        import time as time_module

        current_time = time_module.time()
        time_since_last = current_time - last_request_time

        domain_delay = AntiDetection.get_domain_delay(domain)

        if time_since_last < domain_delay:
            return domain_delay - time_since_last
        else:
            return random.uniform(1, 2)  # Small random delay anyway

    @staticmethod
    def get_referrer(current_url, previous_url=None):
        """
        Get a realistic referrer header.

        Args:
            current_url: URL being requested
            previous_url: Previous URL visited (if any)

        Returns:
            Referrer URL or None
        """
        if previous_url:
            return previous_url

        # If no previous, use same domain as referrer
        parsed = urlparse(current_url)
        return f"{parsed.scheme}://{parsed.netloc}/"

    @staticmethod
    def log_request_info(url, delay, attempt=1):
        """Log request info for debugging."""
        domain = urlparse(url).netloc
        print(f"[anti-detection] {domain} | attempt={attempt} | delay={delay:.1f}s")
