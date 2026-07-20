# ============================================================
# scraper/paginator.py
# ------------------------------------------------------------
# Handles navigating from one LinkedIn search results page
# to the next.
#
# LinkedIn uses a simple  ?page=N  query parameter for
# pagination, so we just rebuild the URL for each page.
# ============================================================

import time
import random
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

from config.settings import (
    LINKEDIN_SEARCH_URL,
    MAX_PAGES,
    DELAY_BETWEEN_PAGES,
    PAGE_LOAD_WAIT,
)
from utils.logger import get_logger

log = get_logger()


def _build_page_url(base_url: str, page_number: int) -> str:
    """
    Insert (or replace) the  &page=N  parameter in a LinkedIn search URL.

    Example:
      base_url  = "https://www.linkedin.com/search/results/people/?keywords=founder"
      page      = 3
      → returns  "https://www.linkedin.com/search/results/people/?keywords=founder&page=3"
    """
    parsed   = urlparse(base_url)
    params   = parse_qs(parsed.query, keep_blank_values=True)
    params["page"] = [str(page_number)]
    new_query = urlencode({k: v[0] for k, v in params.items()})
    return urlunparse(parsed._replace(query=new_query))


def _page_has_results(driver) -> bool:
    """
    Return False when LinkedIn shows a 'No results found' message,
    so we stop pagination early instead of scraping empty pages.
    """
    try:
        body_text = driver.find_element(By.TAG_NAME, "body").text
        no_results_phrases = [
            "no results found",
            "0 results",
            "we couldn't find any",
        ]
        return not any(p in body_text.lower() for p in no_results_phrases)
    except Exception:
        return True   # if we can't tell, assume there are results


def navigate_to_page(driver, page_number: int) -> bool:
    """
    Navigate the browser to the given search results page.

    Returns True if the page loaded successfully, False otherwise.
    """
    url = _build_page_url(LINKEDIN_SEARCH_URL, page_number)
    log.info(f"Navigating to page {page_number} → {url}")

    try:
        driver.get(url)

        # Wait for the main content container to appear
        WebDriverWait(driver, PAGE_LOAD_WAIT * 2).until(
            EC.presence_of_element_located((By.TAG_NAME, "main"))
        )

        if not _page_has_results(driver):
            log.info(f"Page {page_number}: LinkedIn reports no results — stopping.")
            return False

        # Human-like random delay between page loads
        pause = random.uniform(*DELAY_BETWEEN_PAGES)
        log.debug(f"Waiting {pause:.1f}s before scraping page {page_number}…")
        time.sleep(pause)
        return True

    except TimeoutException:
        log.warning(f"Page {page_number}: Timed out waiting for content.")
        return False
    except Exception as exc:
        log.error(f"Page {page_number}: Navigation error — {exc}")
        return False


def get_page_range() -> range:
    """Return the range of page numbers to iterate over."""
    return range(1, MAX_PAGES + 1)
