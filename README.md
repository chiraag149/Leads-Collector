# LinkedIn Leads Collector

A professional Python automation tool that collects potential LinkedIn leads
(clinic owners, founders, directors) and stores them in a formatted Excel sheet
for manual outreach later.

---

## Project Structure

```
linkedin_leads_tool/
│
├── main.py                  ← Run this to start the scraper
│
├── config/
│   └── settings.py          ← ALL configurable values (URLs, delays, filters)
│
├── scraper/
│   ├── browser.py           ← Launches Chrome with your logged-in profile
│   ├── extractor.py         ← Parses profile cards on a search results page
│   └── paginator.py         ← Navigates page 1 → 2 → 3 → … automatically
│
├── utils/
│   ├── excel_handler.py     ← Reads/writes the Excel leads file
│   └── logger.py            ← Logs to both terminal and logs/scraper.log
│
├── data/
│   └── linkedin_leads.xlsx  ← Auto-created on first run
│
├── logs/
│   └── scraper.log          ← Auto-created on first run
│
└── requirements.txt
```

---

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure your Chrome profile path
Open `config/settings.py` and set:
```python
CHROME_PROFILE_PATH = "/path/to/your/Chrome/User Data"
CHROME_PROFILE_NAME = "Default"
```
- **Windows:** `C:\Users\YourName\AppData\Local\Google\Chrome\User Data`
- **Mac:** `~/Library/Application Support/Google/Chrome`
- **Linux:** `~/.config/google-chrome`

> ⚠️ Close Chrome completely before running the script, otherwise Chrome will
> refuse to load the profile.

### 3. Set your LinkedIn search URL
In `config/settings.py`, paste the URL from a LinkedIn People search:
```python
LINKEDIN_SEARCH_URL = "https://www.linkedin.com/search/results/people/?keywords=clinic+founder"
```

### 4. Run the scraper
```bash
python main.py
```

---

## Configuration Options (`config/settings.py`)

| Setting | Default | Description |
|---|---|---|
| `MAX_PAGES` | 5 | How many result pages to scrape |
| `HEADLINE_KEYWORDS` | founder, owner, director… | Headline must contain one of these |
| `REQUIRED_CONNECTION_BADGE` | "500+" | Only keep high-connection profiles |
| `DELAY_BETWEEN_PAGES` | (4, 8) seconds | Random pause between pages |
| `DELAY_AFTER_SCROLL` | (1, 3) seconds | Random pause after scrolling |

---

## Output Excel Columns

| Column | Filled by script? |
|---|---|
| Profile Name | ✅ |
| Profile Heading | ✅ |
| Type of connection | ❌ Manual |
| Number of Followers | ❌ Manual |
| Number of Connections | ✅ (500+) |
| Date of connection req | ❌ Manual |
| Date of Last Contact | ❌ Manual |
| Status | ❌ Manual |
| Next Follow up date | ❌ Manual |
| Remarks | ❌ Manual |
| Profile Link | ✅ |

---

## Important Notes

- The script **never** sends messages or connection requests.
- Duplicate profiles (same URL) are automatically skipped.
- Leads are saved to Excel **after every page**, so progress is preserved if the script crashes.
- Keep `MAX_PAGES` reasonable (5–10) and don't run the scraper too frequently to avoid LinkedIn flagging your account.
