import time
import urllib.robotparser
import urllib.parse
import re
import requests
from bs4 import BeautifulSoup
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Basic email regex
EMAIL_REGEX = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')

def can_fetch(url, user_agent="LeadScoutBot/1.0"):
    """Check robots.txt for permission to fetch the URL."""
    try:
        parsed_url = urllib.parse.urlparse(url)
        robots_url = f"{parsed_url.scheme}://{parsed_url.netloc}/robots.txt"
        
        # Use requests with a strict timeout because rp.read() can hang indefinitely
        response = requests.get(robots_url, timeout=5)
        if response.status_code != 200:
            return True # If no robots.txt, assume we can fetch
            
        rp = urllib.robotparser.RobotFileParser()
        rp.set_url(robots_url)
        rp.parse(response.text.splitlines())
        return rp.can_fetch(user_agent, url)
    except Exception as e:
        # If we can't fetch robots.txt (e.g. timeout), assume we can fetch the site
        return True

def extract_emails(html):
    """Extract emails from mailto: links and plain text regex matching."""
    emails = set()
    soup = BeautifulSoup(html, 'html.parser')
    
    # 1. Check mailto: links
    for a in soup.find_all('a', href=True):
        href = a['href']
        if href.startswith('mailto:'):
            email = href.replace('mailto:', '').split('?')[0].strip()
            if EMAIL_REGEX.match(email):
                emails.add(email)
                
    # 2. Check plain text
    text = soup.get_text()
    for match in EMAIL_REGEX.findall(text):
        emails.add(match)
        
    return list(emails)

def find_contact_page(soup, base_url):
    """Find a contact or about page from the homepage soup."""
    patterns = ['contact', 'contact-us', 'about', 'about-us']
    for a in soup.find_all('a', href=True):
        href = a['href'].lower()
        text = a.get_text().lower()
        
        for p in patterns:
            if p in href or p in text:
                return urllib.parse.urljoin(base_url, a['href'])
    return None

def extract_linkedin(soup):
    """Extract the first LinkedIn URL found on the page."""
    for a in soup.find_all('a', href=True):
        href = a['href']
        if 'linkedin.com/company' in href or 'linkedin.com/in' in href:
            return href
    return ""

def enrich_business(business):
    """
    Enriches a single business dictionary by finding its email and LinkedIn.
    Modifies the dictionary in place.
    """
    website = business.get("website")
    if not website:
        return

    # Initialize fields as blank
    business["email"] = ""
    business["linkedin"] = ""

    try:
        # 1-2 second delay
        time.sleep(1.5)

        if not can_fetch(website):
            logger.warning(f"Robots.txt forbids scraping {website}")
            return
            
        headers = {'User-Agent': 'LeadScoutBot/1.0'}
        response = requests.get(website, headers=headers, timeout=10)
        
        if response.status_code != 200:
            logger.warning(f"Failed to fetch {website}: status {response.status_code}")
            return
            
        html = response.text
        soup = BeautifulSoup(html, 'html.parser')
        
        # Check homepage for emails and linkedin
        emails = extract_emails(html)
        linkedin = extract_linkedin(soup)
        
        if not emails or not linkedin:
            # Look for contact page
            contact_page_url = find_contact_page(soup, website)
            if contact_page_url and can_fetch(contact_page_url):
                try:
                    time.sleep(1.5)
                    contact_response = requests.get(contact_page_url, headers=headers, timeout=10)
                    if contact_response.status_code == 200:
                        if not emails:
                            emails = extract_emails(contact_response.text)
                        if not linkedin:
                            contact_soup = BeautifulSoup(contact_response.text, 'html.parser')
                            linkedin = extract_linkedin(contact_soup)
                except Exception as e:
                    logger.warning(f"Failed to fetch contact page {contact_page_url}: {e}")
        
        if emails:
            business["email"] = emails[0]  # Store the first email found
        if linkedin:
            business["linkedin"] = linkedin
            
    except Exception as e:
        logger.warning(f"Error enriching {business.get('name', 'Unknown')}: {e}")

def enrich_places(places):
    """
    Takes a list of business dictionaries and enriches each with email.
    """
    for place in places:
        enrich_business(place)
    return places
