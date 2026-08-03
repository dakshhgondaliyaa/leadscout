import os
import sys
from dotenv import load_dotenv

# Load environment variables from .env if present
load_dotenv()

def get_google_places_api_key():
    """
    Returns the GOOGLE_PLACES_API_KEY if present.
    If missing, exits with a clear error message.
    """
    key = os.environ.get("GOOGLE_PLACES_API_KEY")
    if not key or key == "your_google_places_api_key_here":
        print("Error: GOOGLE_PLACES_API_KEY is not set or is using the default placeholder.", file=sys.stderr)
        print("Please copy .env.example to .env and add your valid Google Places API key.", file=sys.stderr)
        sys.exit(1)
    return key

def get_google_service_account_file():
    """
    Returns the GOOGLE_SERVICE_ACCOUNT_FILE path if present and valid.
    """
    file_path = os.environ.get("GOOGLE_SERVICE_ACCOUNT_FILE")
    if not file_path or file_path == "./credentials/service_account.json" and not os.path.exists(file_path):
        # We might check if it explicitly exists
        print("Error: GOOGLE_SERVICE_ACCOUNT_FILE is not set correctly or file is missing.", file=sys.stderr)
        print("Please ensure you have placed your service account JSON file in the credentials/ folder", file=sys.stderr)
        print("and updated the GOOGLE_SERVICE_ACCOUNT_FILE variable in your .env file.", file=sys.stderr)
        sys.exit(1)
    return file_path

def get_sheet_share_email():
    return os.environ.get("SHEET_SHARE_EMAIL")
