from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import time
import json
import os
import logging
import urllib.parse

logger = logging.getLogger(__name__)

def get_places_selenium(location, radius, keyword, mock=False, limit=None):
    if mock:
        return load_mock_places()
        
    # Ignore radius as Google Maps handles "near" dynamically based on viewport
    query = f"{keyword} near {location}"
    url = f"https://www.google.com/maps/search/{urllib.parse.quote(query)}"
    
    options = Options()
    options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--window-size=1920,1080')
    options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36')
    options.add_experimental_option('excludeSwitches', ['enable-logging'])
    
    logger.info(f"Starting Selenium Chrome for query: {query}")
    try:
        # webdriver-manager automatically downloads and caches the correct driver
        driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    except Exception as e:
        logger.error(f"Failed to start Chrome Driver: {e}")
        return []

    driver.get(url)
    places = []
    
    try:
        # Wait for the feed to load
        wait = WebDriverWait(driver, 10)
        try:
            feed = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div[role='feed']")))
        except:
            # If feed doesn't load, maybe it instantly opened a single result page.
            # Handle that edge case by checking if we have a single place view
            logger.info("Feed not found, checking for single result view...")
            
        # Scroll down to load a few pages (5 scrolls)
        logger.info("Scrolling results to load more pins...")
        try:
            for _ in range(5):
                driver.execute_script("arguments[0].scrollTo(0, arguments[0].scrollHeight)", feed)
                time.sleep(1.5)
        except Exception:
            pass # Feed might be missing
            
        # Find all result cards
        cards = driver.find_elements(By.CSS_SELECTOR, "a.hfpxzc")
        logger.info(f"Found {len(cards)} place cards on map.")
        
        # Determine how many to scrape
        max_results = len(cards)
        if limit is not None:
            max_results = min(max_results, limit)
        
        for index in range(max_results):
            try:
                # Re-fetch cards to avoid stale element reference
                current_cards = driver.find_elements(By.CSS_SELECTOR, "a.hfpxzc")
                if index >= len(current_cards):
                    break
                    
                card = current_cards[index]
                name = card.get_attribute("aria-label") or "Unknown"
                
                # Click the card to open details panel
                driver.execute_script("arguments[0].click();", card)
                time.sleep(2) # Wait for details panel animation
                
                address = ""
                phone = ""
                website = ""
                rating = None
                
                # Address usually has data-item-id="address"
                try:
                    addr_btn = driver.find_element(By.CSS_SELECTOR, "button[data-item-id='address']")
                    address = addr_btn.get_attribute("aria-label")
                    if address:
                        address = address.replace("Address: ", "").strip()
                except:
                    pass
                    
                # Phone usually starts with phone:tel:
                try:
                    phone_btn = driver.find_element(By.CSS_SELECTOR, "button[data-item-id^='phone:tel:']")
                    phone = phone_btn.get_attribute("aria-label")
                    if phone:
                        phone = phone.replace("Phone: ", "").strip()
                except:
                    pass
                    
                # Website usually has data-item-id="authority"
                try:
                    website_btn = driver.find_element(By.CSS_SELECTOR, "a[data-item-id='authority']")
                    website = website_btn.get_attribute("href")
                except:
                    pass
                    
                # Rating usually inside a span with aria-label="X stars"
                try:
                    stars_span = driver.find_element(By.CSS_SELECTOR, "span[aria-label$='stars']")
                    rating_text = stars_span.get_attribute("aria-label").split(" ")[0]
                    rating = float(rating_text)
                except:
                    pass
                
                places.append({
                    "name": name,
                    "category": keyword,
                    "address": address,
                    "phone": phone,
                    "website": website,
                    "rating": rating,
                    "source": "Selenium Scraper"
                })
                
                logger.info(f"Scraped: {name}")
                
            except Exception as e:
                logger.warning(f"Failed to extract details for card {index}: {e}")
                
    except Exception as e:
        logger.error(f"Selenium scraping failed: {e}")
    finally:
        driver.quit()
        
    return places

def load_mock_places():
    mock_file = os.path.join(os.path.dirname(__file__), "..", "tests", "fixtures", "mock_places.json")
    with open(mock_file, "r", encoding="utf-8") as f:
        return json.load(f)
