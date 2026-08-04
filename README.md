# LeadScout

LeadScout is a powerful Python CLI tool that finds local businesses (like software companies, grocery stores, or plumbers) and automatically enriches them with contact details such as Emails and LinkedIn profiles scraped from their websites. 

It exports all extracted data cleanly to a dynamically generated CSV file or directly to a Google Sheet.

## Data Sources
It features three unique engines:
- **Selenium (Google Maps)** *(Recommended)*: Scrapes Google Maps directly using a headless Chrome browser. No API keys needed, bypasses limitations, and extracts incredibly rich data including Ratings and precise addresses.
- **OpenStreetMap (OSM)**: The lightning-fast default. Completely free out of the box, requiring zero setup or API keys. Best for quick bulk lookups.
- **Google Places API**: An optional upgrade for high-speed, high-quality data (requires a Google Cloud API key).

## Features
- 🕵️ **Deep Enrichment**: Automatically scans business homepages and contact pages to find hidden `mailto:` emails and company/employee LinkedIn profiles.
- 🗂️ **Dynamic Output**: Automatically names your CSV files based on your search (e.g. `output/software_dallas_texas.csv`) to keep your data organized.
- 🛡️ **Resilient Scraping**: Uses a strict 5-second timeout on unresponsive websites so your scraper never gets permanently stuck.

## Installation

Requires Python 3.9+.

```bash
# Clone the repository and cd into it
git clone https://github.com/dakshhgondaliyaa/leadscout.git
cd leadscout

# Create a virtual environment and activate it
python -m venv venv

# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Usage

### 1. Selenium Mode (Google Maps + CSV)
This is the most powerful mode. It will automatically open a hidden browser, search Google Maps, scroll through all results, and extract them.

```bash
python main.py --location "lexington, kentucky" --keyword "software" --source selenium
```
The tool will aggressively scrape every business it finds and automatically save the results to `output/software_lexington_kentucky.csv`.

*(Optional)* If you only want a quick test of the first few results, you can use the `--limit` flag:
```bash
python main.py --location "lexington, kentucky" --keyword "software" --source selenium --limit 5
```

### 2. Zero-Setup Mode (OpenStreetMap + CSV)
Run the tool instantly at high speed without loading a browser. It uses crowdsourced OpenStreetMap data.

```bash
python main.py --location "San Francisco" --radius 5000 --keyword "software company"
```

### 3. Google Places Mode (Requires API Key)
If you want richer data fast without using Selenium, you can switch to the Google Places API.

#### Setup Google Places API
1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project and enable the **Places API**.
3. Generate an API Key (and restrict it to Places API for security).
4. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
5. Add your key to the `.env` file:
   ```
   GOOGLE_PLACES_API_KEY=your_actual_key_here
   ```

#### Run with Google Places
```bash
python main.py --location "San Francisco" --radius 5000 --keyword "software" --source google
```

### 4. Output to Google Sheets (Optional)
Instead of (or in addition to) CSV, you can output results directly to a Google Sheet.

#### Setup Google Sheets API
1. In the Google Cloud Console, enable the **Google Sheets API** and **Google Drive API**.
2. Create a **Service Account** under IAM & Admin > Service Accounts.
3. Generate a JSON Key for the service account and download it.
4. Move the downloaded JSON file to `credentials/service_account.json`.
5. In your `.env` file, ensure `GOOGLE_SERVICE_ACCOUNT_FILE` points to it, and set your `SHEET_SHARE_EMAIL` so the new sheet is automatically shared with your Google Drive account.
   ```
   GOOGLE_SERVICE_ACCOUNT_FILE=./credentials/service_account.json
   SHEET_SHARE_EMAIL=your.email@gmail.com
   ```

#### Run with Google Sheets Output
```bash
python main.py --location "Austin, TX" --radius 2000 --keyword "restaurant" --sheet "LeadScout Restaurants"
```

## Person Finder (--find-people)

The Person Finder is an add-on stage that discovers a named individual (e.g., founder, CEO, marketing lead) and their likely contact email for each business. **It relies strictly on legal, public data** and does not use LinkedIn login, purchased, or leaked datasets.

### How to Run It

You can run it in two ways:
1. **Combined with a fresh search:**
   ```bash
   python main.py --location "Dallas, TX" --radius 10000 --keyword "digital marketing" --output dallas.csv --find-people
   ```

2. **Standalone on an existing CSV:**
   ```bash
   python main.py --input dallas.csv --output dallas_with_contacts.csv --find-people
   ```

### Techniques and Confidence Levels
The tool uses four techniques, assigning confidence levels based on the signal strength:
1. **Team/About Page Crawler:** Crawls the company's website for public team pages to find names and associated emails. Confidence: `High` (directly observed).
2. **Email Pattern Inference:** Infers the likely email pattern (e.g., `first.last@domain.com`) from existing generic emails.
3. **SMTP Verification:** Lightly probes the server via SMTP handshake to verify inferred emails. Confidence: `Medium` to `High` if explicitly accepted.
4. **Common Crawl Lookup:** Queries the CDX index for previously crawled WARC records of the site's team pages if the live site fails.

> **Note:** The SMTP verification step may fail or be blocked by many modern mail providers (like Gmail/Outlook). This is expected and not a bug. If verification is inconclusive or blocked, the email is still returned but with a `Low` confidence level, meaning it is an unverified guess based on patterns.

> **Ethical Use Note:** This data should only be used for legitimate business outreach. Ensure recipients are always given an easy, clear way to opt out or unsubscribe from communications.

## Testing
Run the pytest suite to ensure everything works correctly:
```bash
pytest tests/
```
