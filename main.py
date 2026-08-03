import argparse
import sys
from leadscout.osm_client import get_places_osm
from leadscout.places_client import get_places_google
from leadscout.selenium_client import get_places_selenium
from leadscout.writer import write_csv
from leadscout.sheets_writer import write_to_sheet
from leadscout.config import get_google_places_api_key
from leadscout.enrichment import enrich_places

def main():
    parser = argparse.ArgumentParser(description="LeadScout: Find businesses and enrich with contact details.")
    parser.add_argument("--location", required=True, help="Address, city, zip, or 'lat,lng'")
    parser.add_argument("--radius", required=True, type=int, help="Search radius in meters")
    parser.add_argument("--keyword", required=True, help="Business category/keyword")
    parser.add_argument("--output", default=None, help="Output CSV filepath (auto-generated if empty)")
    parser.add_argument("--sheet", help="Google Sheet name/ID to write results to")
    parser.add_argument("--source", choices=["osm", "google", "selenium"], default="osm", help="Data source")
    parser.add_argument("--limit", type=int, default=None, help="Max number of results to fetch (default: all)")
    parser.add_argument("--mock", action="store_true", help="Skip real API calls and use mock data")
    
    args = parser.parse_args()
    
    if not args.output:
        import re
        safe_keyword = re.sub(r'[^a-zA-Z0-9_]', '', args.keyword.replace(' ', '_'))
        safe_location = re.sub(r'[^a-zA-Z0-9_]', '', args.location.replace(' ', '_'))
        args.output = f"output/{safe_keyword}_{safe_location}.csv"

    # Validate config based on args
    if args.source == "google" and not args.mock:
        get_google_places_api_key()
    
    if args.sheet:
        from leadscout.config import get_google_service_account_file
        get_google_service_account_file()

    print(f"Starting LeadScout search...")
    print(f"Location: {args.location} | Radius: {args.radius}m | Keyword: {args.keyword}")
    print(f"Source: {args.source} | Mock Mode: {args.mock}")

    # 1. Get Places
    if args.source == "google":
        places = get_places_google(args.location, args.radius, args.keyword, mock=args.mock, limit=args.limit)
    elif args.source == "selenium":
        places = get_places_selenium(args.location, args.radius, args.keyword, args.mock, limit=args.limit)
    else:
        places = get_places_osm(args.location, args.radius, args.keyword, mock=args.mock, limit=args.limit)
    
    print(f"Found {len(places)} places.")

    # 2. Enrichment
    print("Enriching places with contact info...")
    places = enrich_places(places)

    # 3. Output
    if args.sheet:
        from leadscout.config import get_google_service_account_file, get_sheet_share_email
        service_account_file = get_google_service_account_file()
        share_email = get_sheet_share_email()
        print(f"Writing to Google Sheet: {args.sheet}...")
        write_to_sheet(places, args.sheet, service_account_file, share_email)
    else:
        print(f"Writing to CSV: {args.output}...")
        write_csv(places, args.output)
        
    print("Done!")

if __name__ == "__main__":
    main()
