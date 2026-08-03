import json
import os
import requests
import time
import logging

logger = logging.getLogger(__name__)

USER_AGENT = "LeadScout-CLI-Tool/1.0 (github.com/dakshhgondaliyaa/leadscout)"

KEYWORD_TAG_MAP = {
    "software": ["office=it", "office=company"],
    "software company": ["office=it", "office=company"],
    "hardware store": ["shop=hardware"],
    "restaurant": ["amenity=restaurant", "amenity=fast_food"],
    "cafe": ["amenity=cafe"],
    "hospital": ["amenity=hospital", "amenity=clinic"],
    "hotel": ["tourism=hotel"],
    "school": ["amenity=school"],
    "grocery": ["shop=supermarket", "shop=convenience", "shop=grocery"]
}

def geocode_location(location):
    """
    Convert location string to (lat, lon) using Nominatim.
    """
    # If location is already "lat,lng"
    if "," in location:
        parts = location.split(",")
        if len(parts) == 2:
            try:
                lat = float(parts[0].strip())
                lon = float(parts[1].strip())
                return lat, lon
            except ValueError:
                pass
                
    time.sleep(1) # respect Nominatim 1 req/sec limit
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        "q": location,
        "format": "json",
        "limit": 1
    }
    headers = {"User-Agent": USER_AGENT}
    
    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        if data:
            return float(data[0]["lat"]), float(data[0]["lon"])
    except Exception as e:
        logger.warning(f"Geocoding failed for {location}: {e}")
    return None, None

def get_places_osm(location, radius, keyword, mock=False, limit=None):
    if mock:
        return load_mock_places()
        
    lat, lon = geocode_location(location)
    if lat is None or lon is None:
        logger.error(f"Could not resolve location: {location}")
        return []

    tags = KEYWORD_TAG_MAP.get(keyword.lower(), [f'name~"{keyword}",i'])
    
    # Build Overpass Query
    query_parts = []
    for tag in tags:
        if "~" in tag:
            # regex match
            k, v = tag.split("~")
            query_parts.append(f'node[{k}~{v}](around:{radius},{lat},{lon});')
            query_parts.append(f'way[{k}~{v}](around:{radius},{lat},{lon});')
        else:
            k, v = tag.split("=")
            query_parts.append(f'node["{k}"="{v}"](around:{radius},{lat},{lon});')
            query_parts.append(f'way["{k}"="{v}"](around:{radius},{lat},{lon});')

    query_body = "".join(query_parts)
    overpass_query = f"""
    [out:json][timeout:25];
    (
      {query_body}
    );
    out center;
    """

    endpoints = [
        "https://overpass-api.de/api/interpreter",
        "https://lz4.overpass-api.de/api/interpreter",
        "https://z.overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter"
    ]
    
    places = []
    headers = {"User-Agent": USER_AGENT}
    
    for url in endpoints:
        time.sleep(1) # delay between calls
        try:
            logger.info(f"Querying Overpass API via {url}...")
            response = requests.post(url, data={"data": overpass_query}, headers=headers, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            for element in data.get("elements", []):
                tags = element.get("tags", {})
                name = tags.get("name")
                if not name:
                    continue
                    
                # Construct address
                addr_parts = [
                    tags.get("addr:housenumber", ""),
                    tags.get("addr:street", ""),
                    tags.get("addr:city", ""),
                    tags.get("addr:postcode", "")
                ]
                address = ", ".join(filter(None, addr_parts))
                
                phone = tags.get("phone") or tags.get("contact:phone", "")
                website = tags.get("website") or tags.get("contact:website", "")
                
                places.append({
                    "name": name,
                    "category": keyword,
                    "address": address,
                    "phone": phone,
                    "website": website,
                    "rating": None,
                    "source": "OpenStreetMap"
                })
                
                if limit is not None and len(places) >= limit:
                    break
                
            # If we reached limit during the loop, we are done
            if limit is not None and len(places) >= limit:
                break
                
            # If successful, break out of the retry loop
            break
            
        except Exception as e:
            logger.warning(f"Overpass API request failed on {url}: {e}")
    else:
        logger.error("All Overpass API endpoints failed.")
        
    return places

def load_mock_places():
    mock_file = os.path.join(os.path.dirname(__file__), "..", "tests", "fixtures", "mock_places.json")
    with open(mock_file, "r", encoding="utf-8") as f:
        return json.load(f)
