import argparse
import sys
import csv
import os
from leadscout.osm_client import get_places_osm
from leadscout.places_client import get_places_google
from leadscout.selenium_client import get_places_selenium
from leadscout.writer import write_csv
from leadscout.sheets_writer import write_to_sheet
from leadscout.config import get_google_places_api_key
from leadscout.enrichment import enrich_places
from leadscout.person_finder import find_people_for_businesses

def main():
    parser = argparse.ArgumentParser(description="LeadScout: Find businesses and enrich with contact details.")
    parser.add_argument("--location", help="Address, city, zip, or 'lat,lng'")
    parser.add_argument("--radius", type=int, help="Search radius in meters")
    parser.add_argument("--keyword", help="Business category/keyword")
    parser.add_argument("--output", default=None, help="Output CSV filepath (auto-generated if empty)")
    parser.add_argument("--sheet", help="Google Sheet name/ID to write results to")
    parser.add_argument("--source", choices=["osm", "google", "selenium"], default="osm", help="Data source")
    parser.add_argument("--limit", type=int, default=None, help="Max number of results to fetch (default: all)")
    parser.add_argument("--mock", action="store_true", help="Skip real API calls and use mock data")
    
    # New flags for Person Finder
    parser.add_argument("--find-people", action="store_true", help="Run the Person Finder stage to find named contacts")
    parser.add_argument("--input", help="Path to an existing LeadScout CSV to run Person Finder on directly")
    
    args = parser.parse_args()
    
    if not args.input:
        if not args.location or not args.radius or not args.keyword:
            parser.error("--location, --radius, and --keyword are required unless --input is provided.")
            
    if not args.output:
        if args.input:
            filename = os.path.basename(args.input)
            base, ext = os.path.splitext(filename)
            args.output = os.path.join("output", f"{base}_with_contacts{ext}")
        else:
            import re
            safe_keyword = re.sub(r'[^a-zA-Z0-9_]', '', args.keyword.replace(' ', '_'))
            safe_location = re.sub(r'[^a-zA-Z0-9_]', '', args.location.replace(' ', '_'))
            args.output = f"output/{safe_keyword}_{safe_location}.csv"

    # Validate config based on args
    if not args.input and args.source == "google" and not args.mock:
        get_google_places_api_key()
    
    if args.sheet:
        from leadscout.config import get_google_service_account_file
        get_google_service_account_file()

    print(f"Starting LeadScout search...")

    if args.input:
        print(f"Loading existing data from {args.input}...")
        places = []
        with open(args.input, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                place = {
                    "name": row.get("Name", ""),
                    "category": row.get("Category", ""),
                    "address": row.get("Address", ""),
                    "phone": row.get("Phone", ""),
                    "website": row.get("Website", ""),
                    "email": row.get("Email", ""),
                    "linkedin": row.get("LinkedIn", ""),
                    "source": row.get("Source", "")
                }
                # Also capture existing person finder columns if present
                for k in ["Contact Name", "Contact Title", "Contact Email", "Contact Email Confidence", "Contact Source"]:
                    if k in row:
                        place[k] = row.get(k, "")
                places.append(place)
    else:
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

    # 3. Person Finder Add-On
    if args.find_people:
        print("Running Person Finder stage...")
        if args.mock:
            print("Mock mode enabled for Person Finder.")
            for p in places:
                if p.get("website"):
                    domain = p["website"].replace("https://", "").replace("http://", "").replace("www.", "").split("/")[0]
                    p["Contact Name"] = "Jane Doe"
                    p["Contact Title"] = "CEO"
                    p["Contact Email"] = f"jane@{domain}"
                    p["Contact Email Confidence"] = "High"
                    p["Contact Source"] = "Mocked Team Page"
        else:
            places = find_people_for_businesses(places)

    # 4. Output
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
