# ============================================================
# debug_linkedin.py
# ------------------------------------------------------------
# Run this FIRST to diagnose why no leads are being collected.
# It opens LinkedIn, prints the actual HTML structure, and
# tests every selector so you can see exactly what's failing.
#
# Run with:   python debug_linkedin.py
# ============================================================

import time
import sys
import os

# Add the project root to path so we can import our modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

from config.settings import CHROME_PROFILE_PATH, CHROME_PROFILE_NAME, LINKEDIN_SEARCH_URL


def create_debug_driver():
    options = Options()
    options.add_argument(f"--user-data-dir={CHROME_PROFILE_PATH}")
    options.add_argument(f"--profile-directory={CHROME_PROFILE_NAME}")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--window-size=1440,900")
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_cdp_cmd(
        "Page.addScriptToEvaluateOnNewDocument",
        {"source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"},
    )
    return driver


def test_selectors(driver):
    print("\n" + "="*60)
    print("SELECTOR DIAGNOSTIC REPORT")
    print("="*60)

    # ── Test 1: Find profile card containers ─────────────────
    card_selectors = [
        "li.reusable-search__result-container",
        "li.search-result__occluded-item",
        "div.entity-result",
        "ul.reusable-search__entity-result-list > li",
        "div[data-view-name='search-entity-result-universal-template']",
        "li[class*='result']",
        "div[class*='entity-result']",
    ]

    print("\n[1] TESTING PROFILE CARD SELECTORS:")
    found_cards = []
    for sel in card_selectors:
        cards = driver.find_elements(By.CSS_SELECTOR, sel)
        status = f"✅ FOUND {len(cards)} cards" if cards else "❌ not found"
        print(f"    {status}  →  {sel}")
        if cards and not found_cards:
            found_cards = cards

    if not found_cards:
        print("\n⚠️  NO CARD SELECTOR WORKED. Printing page source snippet...")
        body = driver.find_element(By.TAG_NAME, "body").get_attribute("innerHTML")
        # Print first 3000 chars of body to identify structure
        print("\n--- PAGE HTML (first 3000 chars) ---")
        print(body[:3000])
        print("--- END ---")
        return

    print(f"\n→ Using first matched card selector. Found {len(found_cards)} cards.")
    first_card = found_cards[0]
    print("\n--- FIRST CARD HTML ---")
    print(first_card.get_attribute("outerHTML")[:2000])
    print("--- END CARD HTML ---")

    # ── Test 2: Name selectors ────────────────────────────────
    name_selectors = [
        ".entity-result__title-text a span[aria-hidden='true']",
        ".actor-name",
        "span.t-16.t-black.t-bold span[aria-hidden='true']",
        ".entity-result__title-line span[aria-hidden='true']",
        "a[href*='/in/'] span[aria-hidden='true']",
        "span[aria-hidden='true']",
        ".entity-result__title-text",
        "a[href*='linkedin.com/in/']",
    ]
    print("\n[2] TESTING NAME SELECTORS (on first card):")
    for sel in name_selectors:
        try:
            el = first_card.find_element(By.CSS_SELECTOR, sel)
            print(f"    ✅ FOUND  →  {sel}")
            print(f"             text: '{el.text.strip()}'")
            break
        except:
            print(f"    ❌         →  {sel}")

    # ── Test 3: Headline selectors ────────────────────────────
    headline_selectors = [
        ".entity-result__primary-subtitle",
        ".entity-result__secondary-subtitle",
        ".subline-level-1",
        "div.t-14.t-black.t-normal",
        "div[class*='subtitle']",
        "div.entity-result__summary",
        ".entity-result__simple-insight-text",
        "div.t-14",
    ]
    print("\n[3] TESTING HEADLINE SELECTORS (on first card):")
    for sel in headline_selectors:
        try:
            el = first_card.find_element(By.CSS_SELECTOR, sel)
            print(f"    ✅ FOUND  →  {sel}")
            print(f"             text: '{el.text.strip()}'")
        except:
            print(f"    ❌         →  {sel}")

    # ── Test 4: Link selectors ────────────────────────────────
    link_selectors = [
        ".entity-result__title-text a",
        "a.app-aware-link",
        "a[href*='linkedin.com/in/']",
        "a[href*='/in/']",
    ]
    print("\n[4] TESTING LINK SELECTORS (on first card):")
    for sel in link_selectors:
        try:
            el = first_card.find_element(By.CSS_SELECTOR, sel)
            href = el.get_attribute("href")
            print(f"    ✅ FOUND  →  {sel}")
            print(f"             href: '{href}'")
            break
        except:
            print(f"    ❌         →  {sel}")

    # ── Test 5: Connection badge ──────────────────────────────
    print("\n[5] FULL TEXT OF FIRST CARD (connection badge check):")
    print(f"    '{first_card.text}'")

    # ── Test 6: Check if logged in ────────────────────────────
    print("\n[6] LOGIN STATUS CHECK:")
    current_url = driver.current_url
    page_source = driver.page_source.lower()
    if "authwall" in current_url or "login" in current_url:
        print("    ❌ NOT LOGGED IN — you are on a login/authwall page!")
    elif "feed" in page_source or "search" in current_url:
        print("    ✅ Appears to be logged in.")
    else:
        print(f"    ⚠️  Uncertain. Current URL: {current_url}")

    # ── Test 7: Print ALL found card texts ────────────────────
    print(f"\n[7] TEXT OF ALL {len(found_cards)} CARDS FOUND:")
    for i, card in enumerate(found_cards[:5]):  # show first 5 only
        print(f"\n  --- Card {i+1} ---")
        print(f"  {card.text[:300]}")


def main():
    print("Starting LinkedIn diagnostic...")
    print(f"Search URL: {LINKEDIN_SEARCH_URL}")
    print("\n⚠️  Make sure Chrome is FULLY CLOSED before running this.\n")

    driver = create_debug_driver()

    try:
        print(f"\nNavigating to: {LINKEDIN_SEARCH_URL}")
        driver.get(LINKEDIN_SEARCH_URL)
        print("Waiting 8 seconds for page to fully load...")
        time.sleep(8)

        # Scroll a bit to trigger lazy loading
        driver.execute_script("window.scrollTo(0, 600);")
        time.sleep(2)
        driver.execute_script("window.scrollTo(0, 1200);")
        time.sleep(2)

        test_selectors(driver)

        print("\n\n✅ Diagnostic complete. Check the output above.")
        print("The browser will stay open for 30 seconds so you can inspect manually.")
        print("Look at what selectors show ✅ and report them back.\n")
        time.sleep(30)

    except KeyboardInterrupt:
        print("\nDiagnostic interrupted.")
    except Exception as e:
        print(f"\n❌ Error during diagnostic: {e}")
        import traceback
        traceback.print_exc()
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
