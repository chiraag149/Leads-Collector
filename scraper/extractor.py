# ============================================================
# scraper/extractor.py
# ------------------------------------------------------------
# LinkedIn uses randomly generated, obfuscated CSS class names
# (e.g. "_f1ca207c _2fde8c88") that change on every deploy.
# We NEVER rely on class names. Instead we use:
#   • Structural selectors  (tag relationships, :nth-child)
#   • Stable HTML attributes (aria-hidden, href patterns, role)
#   • JavaScript DOM traversal as a last resort
# ============================================================

import time
import random

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    NoSuchElementException,
    TimeoutException,
    StaleElementReferenceException,
)

from config.settings import (
    HEADLINE_KEYWORDS,
    CLINIC_TYPE_KEYWORDS,
    EXCLUDE_KEYWORDS,
    REQUIRED_CONNECTION_BADGE,
    SCROLL_ATTEMPTS,
    SCROLL_PAUSE,
    DELAY_AFTER_SCROLL,
    PAGE_LOAD_WAIT,
)
from utils.logger import get_logger

log = get_logger()


# ── Stable structural selectors ──────────────────────────────
# These work regardless of LinkedIn's obfuscated class names.

# Profile links always contain /in/ — this is LinkedIn's stable URL structure.
# Each <a href="/in/username"> is the anchor point for one profile card.
PROFILE_LINK_SELECTOR = "a[href*='/in/']"  # matches both relative and absolute URLs

# The name is always in a <span aria-hidden="true"> inside the profile link.
# aria-hidden="true" is a stable accessibility attribute LinkedIn has used for years.
NAME_INSIDE_LINK_SELECTOR = "span[aria-hidden='true']"


def _scroll_page(driver) -> None:
    """Scroll gradually so LinkedIn lazy-loads all profile cards."""
    scroll_height = driver.execute_script("return document.body.scrollHeight")
    for i in range(SCROLL_ATTEMPTS):
        target = int(scroll_height * (i + 1) / SCROLL_ATTEMPTS)
        driver.execute_script(f"window.scrollTo(0, {target});")
        time.sleep(SCROLL_PAUSE + random.uniform(0, 0.4))
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(random.uniform(*DELAY_AFTER_SCROLL))
    log.debug("Page scroll complete.")


def _get_profile_url(anchor) -> str:
    """Extract and clean the profile URL from an <a> tag."""
    href = anchor.get_attribute("href") or ""
    if "/in/" not in href:
        return ""
    if href.startswith("/in/"):  # relative URL — make it absolute
        href = "https://www.linkedin.com" + href
    return href.split("?")[0].rstrip("/")


def _get_name(anchor) -> str:
    """
    The profile name is in the first <span aria-hidden='true'> inside the link.
    This is LinkedIn's standard pattern for screen-reader-friendly name display.
    """
    try:
        span = anchor.find_element(By.CSS_SELECTOR, NAME_INSIDE_LINK_SELECTOR)
        return span.text.strip()
    except NoSuchElementException:
        # Fallback: use the anchor's own visible text
        return anchor.text.strip()


def _get_headline_and_followers(anchor) -> tuple[str, str, str]:
    """
    Walk UP the DOM from the profile link to find the containing card,
    then extract all text blocks to locate the headline and follower count.
    Returns (headline, followers, full_card_text).
    """
    headline   = ""
    followers  = ""
    full_text  = ""

    try:
        # Walk up the DOM: a → span/div → div → li (card root)
        # We use XPath ancestor:: to grab a high-level parent reliably.
        card = anchor.find_element(
            By.XPATH,
            "ancestor::li[1] | ancestor::div[4]"  # li on most layouts, div fallback
        )
        full_text = card.text

        # ── Extract headline ──────────────────────────────────
        # The headline is the 2nd line of the card text block.
        # Format is usually:
        #   Line 0: Name
        #   Line 1: • 2nd / 3rd+ (connection degree badge)  ← sometimes absent
        #   Line 2: Headline / job title
        #   ...
        lines = [ln.strip() for ln in full_text.split("\n") if ln.strip()]
        for line in lines[1:]:          # skip the name (line 0)
            # Skip degree badges and short noise lines
            if line in ("1st", "2nd", "3rd+", "Connect", "Follow", "Message"):
                continue
            if len(line) > 10:          # real headlines are longer than 10 chars
                headline = line
                break

        # ── Extract follower count ─────────────────────────────
        for line in lines:
            low = line.lower()
            if "follower" in low:
                followers = line
                break

    except (NoSuchElementException, StaleElementReferenceException):
        pass

    return headline, followers, full_text


def _has_enough_connections(anchor) -> bool:
    """
    If REQUIRED_CONNECTION_BADGE is empty string, skip this filter entirely.
    Otherwise check if the badge text appears anywhere in the card.
    """
    if not REQUIRED_CONNECTION_BADGE:
        return True   # filter disabled
    try:
        card = anchor.find_element(By.XPATH, "ancestor::li[1] | ancestor::div[4]")
        return REQUIRED_CONNECTION_BADGE in card.text
    except (NoSuchElementException, StaleElementReferenceException):
        return False


def _is_relevant_role(text: str) -> bool:
    """
    LAYER 1 — Role filter.
    The card text must show the person is a founder, owner, or director.
    We search the full card text (not just headline) because LinkedIn sometimes
    puts the role in the 'Current: ...' line below the headline.
    """
    lower = text.lower()
    return any(kw in lower for kw in HEADLINE_KEYWORDS)


def _is_target_clinic_type(text: str) -> bool:
    """
    LAYER 2 — Clinic type filter.
    The card text must mention one of the clinic types we are targeting
    (IVF, dental, skin, etc.).  Without this filter the script collects
    physiotherapists, sports clinics, gyms, etc.
    """
    lower = text.lower()
    return any(kw in lower for kw in CLINIC_TYPE_KEYWORDS)


def _is_excluded(text: str) -> bool:
    """
    LAYER 3 — Exclusion filter.
    If ANY exclusion keyword appears, discard the profile even if layers 1 & 2 passed.
    This catches edge cases like a 'Dental & Physiotherapy Clinic' owner where
    layer 2 matched 'dental' but the profile is primarily a physio practice.
    Returns True when the profile SHOULD BE EXCLUDED.
    """
    lower = text.lower()
    return any(kw in lower for kw in EXCLUDE_KEYWORDS)


def _is_real_profile_link(anchor) -> bool:
    """
    Filter out nav/sidebar /in/ links that aren't search result cards.
    We accept the link if it's inside either a <li> or a <div> ancestor
    (LinkedIn uses both depending on layout/version).
    We reject links whose href contains patterns like /mynetwork/ or /jobs/.
    """
    href = anchor.get_attribute("href") or ""
    # Skip links that are clearly not profile cards
    for noise in ["/mynetwork/", "/jobs/", "/messaging/", "/notifications/", "miniProfile"]:
        if noise in href:
            return False
    # Must be inside some block container
    try:
        anchor.find_element(By.XPATH, "ancestor::li[1] | ancestor::div[contains(@class,'result')]")
        return True
    except NoSuchElementException:
        pass
    # Fallback: accept if href looks like a real profile path /in/some-name
    import re
    return bool(re.search(r"/in/[a-zA-Z0-9\-_%]+/?$", href.split("?")[0]))


# ── Main extraction function ─────────────────────────────────

def extract_profiles_from_page(driver, existing_urls: set) -> list[dict]:
    """
    Extract qualifying leads from the currently loaded search page.

    Strategy: find all <a href*='/in/'> links → each is a profile card anchor.
    From each anchor we walk the DOM to get name, headline, follower count.
    """
    leads = []

    # ── 1. Wait for at least one profile link to appear ──────
    try:
        WebDriverWait(driver, PAGE_LOAD_WAIT * 2).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, PROFILE_LINK_SELECTOR))
        )
    except TimeoutException:
        log.warning("Timed out waiting for profile links — page may be empty or blocked.")
        return leads

    # ── 2. Scroll to trigger lazy-loading ────────────────────
    _scroll_page(driver)

    # ── 3. Collect all profile link anchors ──────────────────
    try:
        anchors = driver.find_elements(By.CSS_SELECTOR, PROFILE_LINK_SELECTOR)
    except Exception as exc:
        log.error(f"Could not find profile links: {exc}")
        return leads

    # Deduplicate anchors by URL (same profile can appear in sidebar + main results)
    seen_on_page = {}
    for a in anchors:
        try:
            url = _get_profile_url(a)
            if url and url not in seen_on_page and _is_real_profile_link(a):
                seen_on_page[url] = a
        except StaleElementReferenceException:
            continue

    log.info(f"  Found {len(seen_on_page)} unique profile link(s) on this page.")

    # ── 4. Extract and filter each profile ───────────────────
    for url, anchor in seen_on_page.items():
        try:
            # Duplicate check against existing Excel data
            if url in existing_urls:
                log.debug(f"  Duplicate → {url}")
                continue

            name               = _get_name(anchor)
            headline, followers, card_text = _get_headline_and_followers(anchor)

            if not name:
                log.debug(f"  Skipped (no name): {url}")
                continue

            # card_text is the full card text (name + headline + Current + followers)
            # so all three filter layers search across everything visible on the card.

            # Fall back to headline if full card text extraction failed
            if not card_text:
                card_text = headline

            # LAYER 1 — must be a founder / owner / director
            if not _is_relevant_role(card_text):
                log.debug(f"  [L1-role] skipped '{name}': no role keyword in '{headline[:60]}'")
                continue

            # LAYER 2 — must relate to a target clinic type
            if not _is_target_clinic_type(card_text):
                log.debug(f"  [L2-type] skipped '{name}': no clinic-type keyword in '{headline[:60]}'")
                continue

            # LAYER 3 — must not match exclusion list
            if _is_excluded(card_text):
                log.debug(f"  [L3-excl] skipped '{name}': exclusion keyword matched in '{headline[:60]}'")
                continue

            # Connection count filter
            if not _has_enough_connections(anchor):
                log.debug(f"  Insufficient connections: {name}")
                continue

            lead = {
                "Profile Name"         : name,
                "Profile Heading"      : headline,
                "Type of connection"   : "",
                "Number of Followers"  : followers,
                "Number of Connections": REQUIRED_CONNECTION_BADGE,
                "Profile Link"         : url,
            }

            leads.append(lead)
            existing_urls.add(url)
            log.info(f"  ✔  {name}  |  {headline[:65]}")

        except StaleElementReferenceException:
            log.warning(f"  Stale element for {url} — skipping.")
        except Exception as exc:
            log.warning(f"  Error processing {url}: {exc}")

    return leads
