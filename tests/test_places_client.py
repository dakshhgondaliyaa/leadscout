import unittest.mock
import pytest
from leadscout.places_client import get_places_google, get_place_details

@unittest.mock.patch('leadscout.places_client.requests.get')
@unittest.mock.patch('leadscout.places_client.get_google_places_api_key')
@unittest.mock.patch('leadscout.places_client.get_place_details')
def test_get_places_google(mock_details, mock_key, mock_get):
    mock_key.return_value = "fake_key"
    
    # Mock nearby search response
    mock_response = unittest.mock.Mock()
    mock_response.json.return_value = {
        "status": "OK",
        "results": [
            {
                "place_id": "123",
                "name": "Google Test",
                "vicinity": "Test Address",
                "rating": 4.5
            }
        ]
    }
    mock_get.return_value = mock_response
    
    # Mock place details
    mock_details.return_value = {
        "phone": "555-1234",
        "website": "https://google.com",
        "address": "Full Test Address"
    }
    
    places = get_places_google("40.7,-74.0", 1000, "software")
    
    assert len(places) == 1
    assert places[0]["name"] == "Google Test"
    assert places[0]["phone"] == "555-1234"
    assert places[0]["website"] == "https://google.com"
    assert places[0]["rating"] == 4.5
    assert places[0]["source"] == "Google Places"
    assert places[0]["address"] == "Full Test Address"
