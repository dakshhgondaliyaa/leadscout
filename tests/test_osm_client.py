import unittest.mock
from leadscout.osm_client import get_places_osm, geocode_location

@unittest.mock.patch('leadscout.osm_client.requests.get')
def test_geocode_location(mock_get):
    mock_response = unittest.mock.Mock()
    mock_response.json.return_value = [{"lat": "40.7128", "lon": "-74.0060"}]
    mock_get.return_value = mock_response
    
    lat, lon = geocode_location("New York")
    assert lat == 40.7128
    assert lon == -74.0060

def test_geocode_location_lat_lng():
    lat, lon = geocode_location("40.7128,-74.0060")
    assert lat == 40.7128
    assert lon == -74.0060

@unittest.mock.patch('leadscout.osm_client.requests.post')
@unittest.mock.patch('leadscout.osm_client.geocode_location')
def test_get_places_osm(mock_geocode, mock_post):
    mock_geocode.return_value = (40.7128, -74.0060)
    
    mock_response = unittest.mock.Mock()
    mock_response.json.return_value = {
        "elements": [
            {
                "tags": {
                    "name": "Test Company",
                    "addr:city": "New York",
                    "website": "http://test.com"
                }
            }
        ]
    }
    mock_post.return_value = mock_response
    
    places = get_places_osm("New York", 1000, "software")
    assert len(places) == 1
    assert places[0]["name"] == "Test Company"
    assert places[0]["address"] == "New York"
    assert places[0]["website"] == "http://test.com"
    assert places[0]["source"] == "OpenStreetMap"
