# LeadScout

LeadScout is a Python CLI tool that finds businesses near a location and enriches them with contact details (like emails scraped from their websites), then exports everything to either a CSV file or a Google Sheet.

It features three data sources:
- **OpenStreetMap (OSM)**: The default, completely free out of the box, requiring zero setup or API keys.
- **Selenium (Google Maps)**: Scrapes Google Maps directly using a headless browser. No API keys needed, richer data.
- **Google Places API**: An optional upgrade for higher quality data and Google Ratings (requires API key).

## Comparison

| Feature | OpenStreetMap (OSM) | Selenium (Google Maps) | Google Places API (Optional) |
|---|---|---|---|
| **Cost** | Free | Free | Paid (generous free tier quota) |
| **Setup** | Zero setup | Zero setup | Requires Google Cloud Project & API Key |
| **Data Richness** | Sparser (crowdsourced) | Very rich, includes Ratings | Very rich, includes Google Ratings |
| **Speed** | 1 req/sec limit | Very Slow (loads browser) | Fast |

## Installation

Requires Python 3.9+.

```bash
# Clone the repository and cd into it
git clone <your-repo>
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

### 1. Zero-Setup Mode (OSM + CSV)
Run the tool instantly without any API keys. It will use OpenStreetMap data and output to a local CSV file.

```bash
python main.py --location "San Francisco" --radius 5000 --keyword "software company"
```
The output will be automatically saved to a uniquely named file like `output/software_company_San_Francisco.csv`.

### 2. Selenium Mode (Google Maps + CSV)
If OpenStreetMap data is sparse in your region, use the Selenium scraper to automatically open a headless browser and scrape Google Maps directly. No API key required!

```bash
python main.py --location "surat" --keyword "grocery" --source selenium
```

### 3. Mock Mode (Testing)
Test the entire pipeline (CSV writing, outputting, web scraping) without making any real API calls to data providers.

```bash
python main.py --location "Anywhere" --radius 1000 --keyword "software" --mock
```

### 4. Google Places Mode (Requires API Key)
If you want richer data fast, you can switch to the Google Places API.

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
   *Note: Never commit your `.env` file!*

#### Run with Google Places
```bash
python main.py --location "San Francisco" --radius 5000 --keyword "software" --source google
```

### 5. Output to Google Sheets (Optional)
Instead of (or in addition to) CSV, you can output results directly to a Google Sheet.

#### Setup Google Sheets API
1. In the Google Cloud Console, enable the **Google Sheets API** and **Google Drive API**.
2. Create a **Service Account** under IAM & Admin > Service Accounts.
3. Generate a JSON Key for the service account and download it.
4. Move the downloaded JSON file to `credentials/service_account.json`.
   *Note: Never commit this file or share it!*
5. In your `.env` file, ensure `GOOGLE_SERVICE_ACCOUNT_FILE` points to it, and set your `SHEET_SHARE_EMAIL` so the new sheet is automatically shared with your Google Drive account.
   ```
   GOOGLE_SERVICE_ACCOUNT_FILE=./credentials/service_account.json
   SHEET_SHARE_EMAIL=your.email@gmail.com
   ```

#### Run with Google Sheets Output
```bash
python main.py --location "Austin, TX" --radius 2000 --keyword "restaurant" --sheet "LeadScout Restaurants"
```
You can also combine it with Google Places:
```bash
python main.py --location "Austin, TX" --radius 2000 --keyword "restaurant" --source google --sheet "LeadScout Google Restaurants"
```

## Security Warning
**CRITICAL:** 
- The `.env` file contains your highly sensitive API keys. 
- The `credentials/service_account.json` file grants full access to your service account.
- **NEVER** commit either of these files to git, print them, or share them. The `.gitignore` is set up to ignore them by default.

## Testing
Run the pytest suite to ensure everything works correctly:
```bash
pytest tests/
```
