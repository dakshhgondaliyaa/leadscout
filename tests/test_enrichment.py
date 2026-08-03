import unittest.mock
import pytest
from leadscout.enrichment import enrich_business, extract_emails, find_contact_page
from bs4 import BeautifulSoup

def test_extract_emails():
    html = """
    <html>
        <body>
            <a href="mailto:info@example.com">Email Us</a>
            <p>Or contact sales@example.com directly.</p>
        </body>
    </html>
    """
    emails = extract_emails(html)
    assert "info@example.com" in emails
    assert "sales@example.com" in emails
    assert len(emails) == 2

def test_find_contact_page():
    html = """
    <html>
        <body>
            <a href="/about-us">About</a>
            <a href="https://example.com/contact">Contact Us</a>
            <a href="/products">Products</a>
        </body>
    </html>
    """
    soup = BeautifulSoup(html, 'html.parser')
    url = find_contact_page(soup, "https://example.com")
    assert url == "https://example.com/about-us" # it returns the first match it finds

@unittest.mock.patch('leadscout.enrichment.requests.get')
@unittest.mock.patch('leadscout.enrichment.can_fetch')
@unittest.mock.patch('leadscout.enrichment.time.sleep')
def test_enrich_business(mock_sleep, mock_can_fetch, mock_get):
    # Setup mocks
    mock_can_fetch.return_value = True
    
    # Mock homepage response
    mock_response = unittest.mock.Mock()
    mock_response.status_code = 200
    mock_response.text = '<html><body><a href="mailto:test@example.com">Email</a></body></html>'
    mock_get.return_value = mock_response
    
    business = {
        "name": "Test Business",
        "website": "https://www.example.com"
    }
    
    enrich_business(business)
    
    assert business["email"] == "test@example.com"
    mock_get.assert_called_once()
