import time
import urllib.parse
import re
import requests
from bs4 import BeautifulSoup
import logging
import smtplib
import socket
import dns.resolver
import json
from leadscout.enrichment import can_fetch, EMAIL_REGEX

logger = logging.getLogger(__name__)

# Cache for SMTP probing (1 per domain) to prevent abuse
SMTP_PROBE_CACHE = {}

TEAM_PAGE_PATTERNS = ["team", "about", "leadership", "our-team", "staff", "meet-the-team", "who-we-are"]
ROLE_KEYWORDS = ["founder", "ceo", "marketing director", "owner", "president", "chief", "director", "manager", "head"]

def extract_domain(url):
    try:
        parsed = urllib.parse.urlparse(url)
        return parsed.netloc.replace('www.', '')
    except Exception:
        return ""

GENERIC_EMAILS = ("info@", "contact@", "sales@", "hello@", "support@", "admin@", "marketing@", "office@", "inquiries@")
STOP_WORDS = {"about", "contact", "home", "services", "team", "skip", "google", "tag", "manager", 
              "headquarters", "read", "more", "learn", "ownership", "top", "rated", "all", "rights", "reserved",
              "the", "our", "meet", "we", "us", "copyright", "privacy", "policy", "terms", "conditions"}

def is_valid_name(name_str):
    if not name_str: return False
    words = [w.strip('.,-') for w in name_str.split()]
    if not (2 <= len(words) <= 3):
        return False
    for w in words:
        if not w: return False
        if not w[0].isupper(): return False
        if not w.isalpha(): return False
        if w.lower() in STOP_WORDS: return False
        if w.lower() in ROLE_KEYWORDS: return False
    return True

def _extract_person_from_soup(soup):
    """Internal helper to find name, title, and email from BeautifulSoup."""
    for element in soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p', 'div', 'span', 'strong']):
        text = element.get_text(separator=' ', strip=True)
        if not text or len(text) > 300: # Skip huge blocks of text
            continue
            
        text_lower = text.lower()
        found_role = None
        for role in ROLE_KEYWORDS:
            if re.search(r'\b' + role + r'\b', text_lower):
                found_role = role
                break
                
        if found_role:
            name = ""
            # Strategy 1: Check if text itself starts with a valid name (e.g. "Jane Doe, CEO")
            words = [w.strip('.,-') for w in text.split()]
            for i in range(len(words)-1):
                candidate = f"{words[i]} {words[i+1]}"
                if is_valid_name(candidate):
                    name = candidate
                    break
                    
            # Strategy 2: Check previous heading
            if not name:
                prev = element.find_previous(['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'strong', 'b'])
                if prev:
                    candidate = prev.get_text(strip=True)
                    if is_valid_name(candidate):
                        name = candidate
                        
            if name:
                # Search parent container for email
                container = element.find_parent(['div', 'section', 'article', 'li'])
                if not container:
                    container = element.parent
                    
                personal_email = None
                
                # Check mailto
                for a in container.find_all('a', href=True):
                    if a['href'].startswith('mailto:'):
                        e = a['href'].replace('mailto:', '').split('?')[0].strip().lower()
                        if EMAIL_REGEX.match(e) and not e.startswith(GENERIC_EMAILS):
                            personal_email = e
                            break
                            
                # Check plain text
                if not personal_email:
                    container_text = container.get_text(separator=' ')
                    emails = EMAIL_REGEX.findall(container_text)
                    for e in emails:
                        e = e.lower()
                        if not e.startswith(GENERIC_EMAILS):
                            personal_email = e
                            break
                            
                return name, found_role.title(), personal_email, "High" if personal_email else None
                
    return None, None, None, None

def crawl_team_page(website):
    try:
        time.sleep(1.5)
        if not can_fetch(website):
            return None, None, None, None
            
        headers = {'User-Agent': 'LeadScoutBot/1.0'}
        response = requests.get(website, headers=headers, timeout=10)
        if response.status_code != 200:
            return None, None, None, None
            
        soup = BeautifulSoup(response.text, 'html.parser')
        team_url = None
        
        for a in soup.find_all('a', href=True):
            href = a['href'].lower()
            text = a.get_text().lower()
            for p in TEAM_PAGE_PATTERNS:
                if p in href or p in text:
                    team_url = urllib.parse.urljoin(website, a['href'])
                    break
            if team_url:
                break
                
        if not team_url:
            return _extract_person_from_soup(soup)
            
        if can_fetch(team_url):
            time.sleep(1.5)
            team_response = requests.get(team_url, headers=headers, timeout=10)
            if team_response.status_code == 200:
                team_soup = BeautifulSoup(team_response.text, 'html.parser')
                return _extract_person_from_soup(team_soup)
    except Exception as e:
        logger.warning(f"Error crawling team page for {website}: {e}")
        
    return None, None, None, None

def infer_email_pattern(name, domain, known_emails):
    name_parts = re.sub(r'[^a-zA-Z\s]', '', name).lower().split()
    if not name_parts:
        return None
        
    first = name_parts[0]
    last = name_parts[-1] if len(name_parts) > 1 else ""
    
    candidates = []
    if last:
        candidates.append(f"{first}.{last}@{domain}")
        candidates.append(f"{first[0]}{last}@{domain}")
        candidates.append(f"{first}@{domain}")
    else:
        candidates.append(f"{first}@{domain}")
        
    for email in known_emails:
        local_part = email.split('@')[0]
        if '.' in local_part:
            return candidates[0] if candidates else None
            
    return candidates[0] if candidates else None

def verify_email_smtp(email, domain):
    if domain in SMTP_PROBE_CACHE:
        return "unknown" # Max 1 probe per domain per run
        
    SMTP_PROBE_CACHE[domain] = True
    time.sleep(1.0)
    
    try:
        records = dns.resolver.resolve(domain, 'MX')
        mx_record = sorted(records, key=lambda rec: rec.preference)[0].exchange.to_text()
        
        server = smtplib.SMTP(timeout=5)
        server.connect(mx_record)
        server.helo(socket.getfqdn())
        server.mail('ping@example.com')
        code, message = server.rcpt(str(email))
        server.quit()
        
        if code == 250:
            return "valid"
        elif code == 550:
            return "rejected"
        else:
            return "unknown"
    except Exception as e:
        logger.debug(f"SMTP verify failed for {email}: {e}")
        return "unknown"

def lookup_common_crawl(domain):
    try:
        # Example index, this is a best-effort fallback
        cdx_url = f"https://index.commoncrawl.org/CC-MAIN-2023-50-index?url={domain}/*&output=json&limit=3"
        response = requests.get(cdx_url, timeout=5)
        if response.status_code == 200:
            for line in response.text.strip().split('\n'):
                if not line:
                    continue
                record = json.loads(line)
                url = record.get('url', '')
                if any(p in url.lower() for p in TEAM_PAGE_PATTERNS):
                    # Fetching WARC data directly is complex without specific libraries (like warcio).
                    # We will simulate fetching the prefix for this add-on to show capability
                    # In a real scenario, this would use a range request to Amazon S3 using record['offset'] and record['length']
                    warc_url = f"https://data.commoncrawl.org/{record['filename']}"
                    headers = {'Range': f"bytes={record['offset']}-{int(record['offset'])+int(record['length'])-1}"}
                    warc_response = requests.get(warc_url, headers=headers, timeout=10)
                    if warc_response.status_code in (200, 206):
                        # Extract HTML from WARC
                        content = warc_response.text
                        html_start = content.find("\r\n\r\n")
                        if html_start != -1:
                            html = content[html_start+4:]
                            soup = BeautifulSoup(html, 'html.parser')
                            name, title, email, conf = _extract_person_from_soup(soup)
                            if name:
                                return name, title, email, conf
    except Exception as e:
        logger.debug(f"Common Crawl lookup failed for {domain}: {e}")
        
    return None, None, None, None

def find_people_for_businesses(businesses):
    for b in businesses:
        b["Contact Name"] = ""
        b["Contact Title"] = ""
        b["Contact Email"] = ""
        b["Contact Email Confidence"] = ""
        b["Contact Source"] = ""
        
        website = b.get("website")
        if not website:
            continue
            
        domain = extract_domain(website)
        if not domain:
            continue
            
        # 1. Team Page Crawler
        name, title, email, confidence = crawl_team_page(website)
        source = "Team Page" if name else None
        
        # 2. Common Crawl Lookup
        if not name:
            name, title, email, confidence = lookup_common_crawl(domain)
            if name:
                source = "Common Crawl"
                
        # 3 & 4. Pattern Inference & SMTP Verification
        if name and not email:
            known_emails = {b.get("email")} if b.get("email") else set()
            inferred = infer_email_pattern(name, domain, known_emails)
            if inferred:
                status = verify_email_smtp(inferred, domain)
                if status == "valid":
                    email = inferred
                    confidence = "High" if source == "Common Crawl" else "Medium"
                    source = f"{source} + Pattern Inference" if source == "Common Crawl" else "Pattern Inference"
                elif status == "unknown":
                    email = inferred
                    confidence = "Low"
                    source = f"{source} + Pattern Inference (unverified)" if source == "Common Crawl" else "Pattern Inference (unverified)"
                else:
                    # Rejected
                    pass

        if name:
            b["Contact Name"] = name
            b["Contact Title"] = title or ""
            b["Contact Email"] = email or ""
            b["Contact Email Confidence"] = confidence or ""
            b["Contact Source"] = source or ""
            
    return businesses
