import pytest
from unittest.mock import patch, MagicMock
import os
from bs4 import BeautifulSoup
from leadscout.person_finder import (
    crawl_team_page,
    infer_email_pattern,
    verify_email_smtp,
    lookup_common_crawl,
    find_people_for_businesses,
    extract_domain
)

@pytest.fixture
def mock_team_html():
    path = os.path.join(os.path.dirname(__file__), 'fixtures', 'mock_team_page.html')
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()

@patch('leadscout.person_finder.can_fetch', return_value=True)
@patch('leadscout.person_finder.requests.get')
def test_crawl_team_page(mock_get, mock_can_fetch, mock_team_html):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.text = mock_team_html
    mock_get.return_value = mock_response

    # Test extracting from the page directly
    name, title, email, conf = crawl_team_page("http://example.com/team")
    assert name == "Jane Doe"
    assert "CEO" in title.upper() or "CEO" in title
    assert email == "jane@example.com"
    assert conf == "High"

def test_infer_email_pattern():
    # first.last
    email = infer_email_pattern("John Smith", "example.com", {"jane.doe@example.com"})
    assert email == "john.smith@example.com"

    # default fallback
    email = infer_email_pattern("Alice Johnson", "example.com", {"ajohnson@example.com"})
    assert email == "alice.johnson@example.com"

@patch('leadscout.person_finder.dns.resolver.resolve')
@patch('leadscout.person_finder.smtplib.SMTP')
def test_verify_email_smtp_valid(mock_smtp, mock_resolve):
    mock_record = MagicMock()
    mock_record.preference = 10
    mock_record.exchange.to_text.return_value = "mail.example.com"
    mock_resolve.return_value = [mock_record]

    mock_server = MagicMock()
    mock_server.rcpt.return_value = (250, "OK")
    mock_smtp.return_value = mock_server

    from leadscout.person_finder import SMTP_PROBE_CACHE
    SMTP_PROBE_CACHE.clear()

    res = verify_email_smtp("test@example.com", "example.com")
    assert res == "valid"
    assert mock_server.rcpt.called
    assert mock_server.quit.called

@patch('leadscout.person_finder.dns.resolver.resolve')
@patch('leadscout.person_finder.smtplib.SMTP')
def test_verify_email_smtp_rejected(mock_smtp, mock_resolve):
    mock_record = MagicMock()
    mock_record.preference = 10
    mock_record.exchange.to_text.return_value = "mail.example.com"
    mock_resolve.return_value = [mock_record]

    mock_server = MagicMock()
    mock_server.rcpt.return_value = (550, "User unknown")
    mock_smtp.return_value = mock_server

    from leadscout.person_finder import SMTP_PROBE_CACHE
    SMTP_PROBE_CACHE.clear()

    res = verify_email_smtp("invalid@example.com", "example.com")
    assert res == "rejected"

@patch('leadscout.person_finder.requests.get')
def test_lookup_common_crawl(mock_get, mock_team_html):
    cdx_response = MagicMock()
    cdx_response.status_code = 200
    cdx_response.text = '{"url": "http://example.com/team", "filename": "warc/test.warc", "offset": "100", "length": "500"}'
    
    warc_response = MagicMock()
    warc_response.status_code = 206
    warc_response.text = f"HTTP/1.1 200 OK\r\n\r\n{mock_team_html}"
    
    mock_get.side_effect = [cdx_response, warc_response]
    
    name, title, email, conf = lookup_common_crawl("example.com")
    assert name == "Jane Doe"
    assert "CEO" in title.upper() or "CEO" in title
    assert email == "jane@example.com"
    assert conf == "High"
