# ============================================================
# config/settings.py
# ------------------------------------------------------------
# Central place for ALL configurable values.
# Change things here — never hunt through the main code.
# ============================================================

import os

# ── Chrome profile ───────────────────────────────────────────
# Selenium will load THIS profile so you're already logged in.
# Find your profile path:
#   Windows : C:\Users\<you>\AppData\Local\Google\Chrome\User Data
#   Mac     : ~/Library/Application Support/Google/Chrome
#   Linux   : ~/.config/google-chrome
CHROME_PROFILE_PATH = os.path.expanduser(
    "~/.config/google-chrome"          # ← change to your actual path
)
CHROME_PROFILE_NAME = "Default"        # usually "Default" or "Profile 1"

# ── LinkedIn search URL ──────────────────────────────────────
# Paste the URL you'd normally type in LinkedIn's People search.
# The script will automatically append  &page=2, &page=3, etc.
LINKEDIN_SEARCH_URL = (
    "https://www.linkedin.com/search/results/people/"
    "?keywords=founder%20skin%20clinic&origin=GLOBAL_SEARCH_HEADER&network=%5B%22S%22%2C%22O%22%5D&geoUrn=%5B%22101165590%22%5D"
    # ↑ example — replace with whatever search you need
)

# ── Pagination ───────────────────────────────────────────────
MAX_PAGES = 5         # how many result pages to scrape (LinkedIn shows ~10 results/page)
RESULTS_PER_PAGE = 10  # LinkedIn's fixed page size (don't change)

# ── Filters ─────────────────────────────────────────────────
# LAYER 1 — Role keywords (at least one must appear in the headline/card text).
# The profile must show they are a founder, owner, or director of something.
HEADLINE_KEYWORDS = [
    "founder",
    "co-founder",
    "cofounder",
    "owner",
    "director",
    "managing director",
]

# LAYER 2 — Clinic type keywords (at least one must appear in the headline/card text).
# Only keep profiles related to the clinic types you are targeting.
# Add or remove entries here as your outreach strategy changes.
CLINIC_TYPE_KEYWORDS = [
    # IVF / fertility
    "ivf",
    "fertility",
    "reproductive",
    "embryo",
    "infertility",
    # Dental
    "dental",
    "dentist",
    "orthodont",
    "smile",
    "teeth",
    # Skin / aesthetics
    "skin",
    "dermatolog",
    "aesthetic",
    "cosmetolog",
    "laser",
    "hair",
    "tricholog",
    # General clinic catch-all (only if it explicitly says "clinic")
    "clinic",
]

# LAYER 3 — Exclusion keywords (if ANY of these appear, discard the profile).
# Use this to block irrelevant clinic types that slip through anyway.
EXCLUDE_KEYWORDS = [
    "physiotherap",
    "physio",
    "orthopedic",
    "orthopaedic",
    "sports injury",
    "fitness",
    "gym",
    "yoga",
    "ayurveda",
    "naturopath",
    "homeopath",
    "veterinar",
    "animal",
    "chiropractic",
    "podiatry",
    "audiology",
    "optometr",
    "ophthalmolog",
    "mental health",       # keep if you also want psychiatry leads, then remove this
]

# LinkedIn shows "500+ connections" only for 1st-degree connections.
# For 2nd/3rd degree it shows follower counts like "820 followers" instead.
# Set to "" to collect ALL matching profiles regardless of connections.
REQUIRED_CONNECTION_BADGE = ""   # empty = no connection filter

# ── Output file ──────────────────────────────────────────────
OUTPUT_FILE = os.path.join(
    os.path.dirname(__file__), "..", "data", "linkedin_leads.xlsx"
)

# ── Timing (seconds) — keeps LinkedIn from flagging the bot ──
DELAY_BETWEEN_PAGES   = (4, 8)    # random pause between pages   (min, max)
DELAY_AFTER_SCROLL    = (1, 3)    # random pause after each scroll
SCROLL_PAUSE          = 1.5       # fixed pause inside the scroll loop
PAGE_LOAD_WAIT        = 5         # seconds to wait after page load
SCROLL_ATTEMPTS       = 5         # how many times to scroll down per page

# ── Logging ──────────────────────────────────────────────────
LOG_FILE = os.path.join(
    os.path.dirname(__file__), "..", "logs", "scraper.log"
)
LOG_LEVEL = "INFO"   # DEBUG | INFO | WARNING | ERROR
