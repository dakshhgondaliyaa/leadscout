import json
import os
import requests
import time
import logging
from leadscout.config import get_google_places_api_key

logger = logging.getLogger(__name__)

def get_places_google(location, radius, keyword, mock=False, limit=None):
    if mock:
        return load_mock_places()
        
    api_key = get_google_places_api_key()
    
    # 1. Geocode location if not lat,lng
    if "," in location:
        lat_lng = location
    else:
        # Geocode using Google Geocoding API
        geocode_url = "https://maps.googleapis.com/maps/api/geocode/json"
        params = {"address": location, "key": api_key}
        try:
            res = requests.get(geocode_url, params=params, timeout=10)
            res.raise_for_status()
            data = res.json()
            if data["status"] == "OK" and data.get("results"):
                loc = data["results"][0]["geometry"]["location"]
                lat_lng = f"{loc['lat']},{loc['lng']}"
            else:
                logger.error(f"Google Geocoding failed: {data['status']}")
                return []
        except Exception as e:
            logger.error(f"Google Geocoding request failed: {e}")
            return []

    # 2. Nearby Search
    places = []
    search_url = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
    params = {
        "location": lat_lng,
        "radius": radius,
        "keyword": keyword,
        "key": api_key
    }
    
    next_page_token = None
    pages_fetched = 0
    max_pages = 3
    
    while pages_fetched < max_pages:
        if next_page_token:
            params["pagetoken"] = next_page_token
            time.sleep(2) # Required delay for next_page_token to become valid
            
        try:
            res = requests.get(search_url, params=params, timeout=10)
            res.raise_for_status()
            data = res.json()
            
            if data["status"] not in ["OK", "ZERO_RESULTS"]:
                logger.warning(f"Google Places Search failed: {data['status']}")
                break
                
            for item in data.get("results", []):
                place_id = item["place_id"]
                
                # Default info from nearby search
                name = item.get("name", "")
                address = item.get("vicinity", "")
                rating = item.get("rating")
                
                # 3. Place Details for phone and website
                details = get_place_details(place_id, api_key)
                
                places.append({
                    "name": name,
                    "category": keyword,
                    "address": details.get("address", address),
                    "phone": details.get("phone", ""),
                    "website": details.get("website", ""),
                    "rating": rating,
                    "source": "Google Places"
                })
                
                if limit is not None and len(places) >= limit:
                    break
            
            if limit is not None and len(places) >= limit:
                break
                
            next_page_token = data.get("next_page_token")
            pages_fetched += 1
            
            if not next_page_token:
                break
                
        except Exception as e:
            logger.warning(f"Google Places Search request failed: {e}")
            break
            
    return places

def get_place_details(place_id, api_key):
    url = "https://maps.googleapis.com/maps/api/place/details/json"
    params = {
        "place_id": place_id,
        "fields": "formatted_phone_number,website,formatted_address",
        "key": api_key
    }
    
    try:
        res = requests.get(url, params=params, timeout=10)
        res.raise_for_status()
        data = res.json()
        if data["status"] == "OK":
            result = data.get("result", {})
            return {
                "phone": result.get("formatted_phone_number", ""),
                "website": result.get("website", ""),
                "address": result.get("formatted_address", "")
            }
    except Exception as e:
        logger.warning(f"Google Place Details request failed for {place_id}: {e}")
        
    return {}

def load_mock_places():
    mock_file = os.path.join(os.path.dirname(__file__), "..", "tests", "fixtures", "mock_places.json")
    with open(mock_file, "r", encoding="utf-8") as f:
        return json.load(f)
