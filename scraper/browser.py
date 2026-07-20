# ============================================================
# scraper/browser.py
# ------------------------------------------------------------
# Responsible for ONE thing: launching a Chrome browser that
# is attached to your real Chrome profile (so you're already
# logged into LinkedIn).
# ============================================================

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

from config.settings import CHROME_PROFILE_PATH, CHROME_PROFILE_NAME
from utils.logger import get_logger

log = get_logger()


def create_driver() -> webdriver.Chrome:
    """
    Launch Chrome with your logged-in profile.

    Anti-detection measures applied:
      • Removes the 'navigator.webdriver' flag that websites check.
      • Disables automation-related Chrome extensions.
      • Uses a real window size so the page renders like a normal browser.
      • Loads your existing Chrome profile → LinkedIn already thinks you're human.
    """
    options = Options()

    # ── Load your real Chrome profile ───────────────────────
    options.add_argument(f"--user-data-dir={CHROME_PROFILE_PATH}")
    options.add_argument(f"--profile-directory={CHROME_PROFILE_NAME}")

    # ── Anti-bot / stealth settings ──────────────────────────
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1440,900")
    options.add_argument("--start-maximized")

    # ── Suppress noisy Chrome logs ───────────────────────────
    options.add_argument("--log-level=3")
    options.add_experimental_option("excludeSwitches", ["enable-logging"])

    # webdriver-manager auto-downloads the right ChromeDriver version
    service = Service(ChromeDriverManager().install())
    driver  = webdriver.Chrome(service=service, options=options)

    # Override the webdriver property in JavaScript so sites can't detect it
    driver.execute_cdp_cmd(
        "Page.addScriptToEvaluateOnNewDocument",
        {"source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"},
    )

    log.info("Chrome browser launched successfully.")
    return driver
