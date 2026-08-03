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

## Testing
Run the pytest suite to ensure everything works correctly:
```bash
pytest tests/
```
