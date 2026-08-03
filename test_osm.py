import json
import logging
logging.basicConfig(level=logging.DEBUG)
from leadscout.osm_client import get_places_osm
print("Running get_places_osm...")
places = get_places_osm("surat", 1000, "grocery")
print(f"Found {len(places)} places")
