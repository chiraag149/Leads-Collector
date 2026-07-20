# ============================================================
# main.py
# ------------------------------------------------------------
# Entry point for the LinkedIn leads collector.
#
# Run with:    python main.py
#
# What it does (high level):
#   1. Load existing leads from Excel (to skip duplicates).
#   2. Launch Chrome with your profile.
#   3. Loop through each search results page.
#   4. Extract qualifying profiles from each page.
#   5. Save new leads to the Excel file after every page.
#   6. Print a final summary.
# ============================================================

import sys
import time

from config.settings import MAX_PAGES
from scraper.browser    import create_driver
from scraper.extractor  import extract_profiles_from_page
from scraper.paginator  import navigate_to_page, get_page_range
from utils.excel_handler import get_existing_urls, save_leads
from utils.logger        import get_logger

log = get_logger()


def run() -> None:
    log.info("=" * 60)
    log.info("  LinkedIn Leads Collector — starting")
    log.info("=" * 60)

    # ── Step 1: Load existing profile URLs ───────────────────
    existing_urls = get_existing_urls()
    log.info(f"Loaded {len(existing_urls)} existing profile URL(s) from Excel.")

    driver = None
    total_saved = 0

    try:
        # ── Step 2: Launch browser ────────────────────────────
        driver = create_driver()

        # ── Step 3: Iterate through search pages ──────────────
        for page_num in get_page_range():
            log.info(f"\n── Page {page_num} / {MAX_PAGES} ──────────────────────")

            # Navigate; stop early if the page has no results
            success = navigate_to_page(driver, page_num)
            if not success:
                log.info("Stopping pagination — no more pages.")
                break

            # ── Step 4: Extract profiles ──────────────────────
            leads = extract_profiles_from_page(driver, existing_urls)
            log.info(f"  → {len(leads)} new qualifying lead(s) found on page {page_num}.")

            # ── Step 5: Save after every page ────────────────
            # Saving incrementally means you keep any leads found
            # even if the script crashes midway.
            if leads:
                saved = save_leads(leads)
                total_saved += saved

    except KeyboardInterrupt:
        log.info("\nScraping interrupted by user (Ctrl-C).")

    except Exception as exc:
        log.exception(f"Unexpected error in main loop: {exc}")
        sys.exit(1)

    finally:
        if driver:
            log.info("Closing browser…")
            driver.quit()

    # ── Step 6: Summary ───────────────────────────────────────
    log.info("\n" + "=" * 60)
    log.info(f"  Run complete.  Total new leads saved: {total_saved}")
    log.info("=" * 60)


if __name__ == "__main__":
    run()
