import asyncio
import json
import re
import time
import random
import logging
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import urllib.parse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── State ────────────────────────────────────────────────────────────────────
scraping_active = False
seen_entries = set()  # deduplication
total_searches = 0
found_count = 0

# ─── Regex patterns ───────────────────────────────────────────────────────────
PHONE_RE = re.compile(
    r'(?:(?:\+91|91|0)?[\s\-]?)?(?:[6-9]\d{9}|[6-9]\d{4}[\s\-]\d{5})'
)
EMAIL_RE = re.compile(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+')
WHATSAPP_RE = re.compile(r'https?://(?:chat\.whatsapp\.com|wa\.me)/[A-Za-z0-9]+')
GROUP_RE = re.compile(r'https?://(?:t\.me|telegram\.me)/[A-Za-z0-9_]+')
SOCIAL_RE = re.compile(
    r'https?://(?:www\.)?(?:instagram\.com|facebook\.com|linkedin\.com|twitter\.com|youtube\.com)/[^\s"\'<>]+'
)
WEBSITE_RE = re.compile(r'https?://[^\s"\'<>]+')

# ─── Google Dork Templates ─────────────────────────────────────────────────────
DORK_TEMPLATES = {
    "google_search": (
        '"{keyword}" "{city}" "India" '
        '("@" OR "contact" OR "mobile" OR "phone" OR "whatsapp")'
    ),
    "instagram": (
        'site:instagram.com "{keyword}" "{city}" '
        '("@" OR "dm" OR "gmail" OR "contact")'
    ),
    "facebook": (
        'site:facebook.com "{keyword}" "{city}" '
        '("about" OR "contact" OR "phone" OR "email")'
    ),
    "linkedin": (
        'site:linkedin.com (inurl:/in/ OR inurl:/company/) '
        '"{keyword}" "{city}" "India" -inurl:/jobs/ -inurl:/pulse/'
    ),
    "whatsapp_groups": (
        'inurl:chat.whatsapp.com "{keyword}" "{city}"'
    ),
    "telegram": (
        '(site:t.me OR site:telegram.me) "{keyword}" "{city}"'
    ),
    "youtube": (
        'site:youtube.com (inurl:/channel/ OR inurl:/c/ OR inurl:/@) '
        '"{keyword}" "{city}" ("@" OR "gmail" OR "contact" OR "enquiry")'
    ),
    "twitter": (
        '(site:twitter.com OR site:x.com) "{keyword}" "{city}"'
    ),
    "olx": (
        'site:olx.in "{keyword}" "{city}"'
    ),
    "indiamart": (
        'site:indiamart.com (inurl:/company/ OR inurl:/prods/) '
        '"{keyword}" "{city}"'
    ),
    "justdial": (
        'site:justdial.com "{city}" "{keyword}"'
    ),
    "sulekha": (
        'site:sulekha.com "{keyword}" "{city}"'
    ),
    "google_maps": (
        'site:google.com/maps/d/ "{keyword}" "{city}"'
    ),
    "quora": (
        'site:quora.com "{keyword}" "{city}"'
    ),
    "practo": (
        'site:practo.com (inurl:/doctor/ OR inurl:/clinic/) '
        '"{keyword}" "{city}"'
    ),
    "zomato": (
        'site:zomato.com/html_menu "{keyword}" "{city}"'
    ),
    "99acres": (
        'site:99acres.com "{keyword}" "{city}"'
    ),
    "tradeindia": (
        'site:tradeindia.com "{keyword}" "{city}"'
    ),
}

def build_dork(keyword: str, city: str, platform: str) -> str:
    template = DORK_TEMPLATES.get(platform, DORK_TEMPLATES["google_search"])
    return template.replace("{keyword}", keyword).replace("{city}", city)

def clean_phone(raw: str) -> str:
    digits = re.sub(r'\D', '', raw)
    if digits.startswith('91') and len(digits) == 12:
        digits = digits[2:]
    if digits.startswith('0') and len(digits) == 11:
        digits = digits[1:]
    return digits if len(digits) == 10 else ''

def extract_data_from_text(text: str, url: str, keyword: str, city: str, platform: str) -> list:
    results = []
    phones = [clean_phone(p) for p in PHONE_RE.findall(text)]
    phones = list(set([p for p in phones if p and len(p) == 10]))
    emails = list(set(EMAIL_RE.findall(text)))
    wa_links = list(set(WHATSAPP_RE.findall(text)))
    tg_links = list(set(GROUP_RE.findall(text)))
    social_links = list(set(SOCIAL_RE.findall(text)))
    websites = list(set([
        u for u in WEBSITE_RE.findall(text)
        if not any(s in u for s in ['google.com', 'gstatic', 'schema.org', 'w3.org'])
    ][:3]))

    # Build one row per phone OR email found
    items = []
    if phones:
        for ph in phones:
            items.append({'mobile': ph, 'email': ''})
    if emails:
        for em in emails:
            items.append({'mobile': '', 'email': em})
    if not items and (wa_links or tg_links or social_links):
        items.append({'mobile': '', 'email': ''})

    for item in items:
        dedup_key = item['mobile'] or item['email'] or url
        if dedup_key in seen_entries:
            continue
        seen_entries.add(dedup_key)

        # Try to extract name from page title or URL
        name = extract_name_from_url(url)

        results.append({
            'platform': platform.replace('_', ' ').title(),
            'name': name,
            'mobile': item['mobile'],
            'email': item['email'],
            'website': websites[0] if websites else '',
            'social_link': social_links[0] if social_links else '',
            'group_link': (wa_links[0] if wa_links else '') or (tg_links[0] if tg_links else ''),
            'city': city,
            'source_url': url,
            'time': datetime.now().strftime('%H:%M:%S'),
        })

    return results

def extract_name_from_url(url: str) -> str:
    try:
        from urllib.parse import urlparse
        parsed = urlparse(url)
        path = parsed.path.strip('/')
        parts = [p for p in path.split('/') if p and len(p) > 2]
        if parts:
            name = parts[0].replace('-', ' ').replace('_', ' ').title()
            return name[:40]
    except:
        pass
    return ''

def get_chrome_driver() -> webdriver.Chrome:
    options = Options()
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_experimental_option('excludeSwitches', ['enable-automation'])
    options.add_experimental_option('useAutomationExtension', False)
    options.add_argument('--disable-notifications')
    options.add_argument('--start-maximized')
    options.add_argument(
        'user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    )
    driver = webdriver.Chrome(options=options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver

from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

async def scrape_google(websocket: WebSocket, keyword: str, city: str, platform: str, max_pages: int = 3):
    global scraping_active, total_searches, found_count

    dork = build_dork(keyword, city, platform)
    search_url = f"https://www.google.com/search?q={urllib.parse.quote(dork)}&num=10&hl=en"
    logger.info(f"Dork: {dork}")

    driver = None
    try:
        driver = get_chrome_driver()
        await websocket.send_json({"type": "status", "message": f"🔍 Searching: {dork[:80]}...", "progress": 5})

        driver.get(search_url)

        # ── Wait for results to actually load ──────────────────────
        try:
            WebDriverWait(driver, 15).until(
                lambda d: len(d.find_elements(By.CSS_SELECTOR, 'div.tF2Cxc, div.g, div[data-sokoban-container]')) >= 2
            )
        except:
            pass  # Continue anyway, try to grab whatever is there

        await asyncio.sleep(random.uniform(2, 3))
        total_searches += 1

        for page_num in range(max_pages):
            if not scraping_active:
                break

            progress = 5 + int(((page_num + 1) / max_pages) * 75)
            await websocket.send_json({
                "type": "status",
                "message": f"📄 Page {page_num + 1}/{max_pages} — scraping results...",
                "progress": progress
            })

            # Human scroll
            for scroll in range(4):
                driver.execute_script(f"window.scrollTo(0, {scroll * 500});")
                await asyncio.sleep(random.uniform(0.4, 0.9))

            # ── Multiple selector fallbacks ────────────────────────
            result_cards = []
            for selector in ['div.tF2Cxc', 'div.g', 'div[jscontroller][data-hveid]', 'div.Gx5Zad']:
                result_cards = driver.find_elements(By.CSS_SELECTOR, selector)
                if len(result_cards) >= 2:
                    logger.info(f"Found {len(result_cards)} cards with selector: {selector}")
                    break

            if not result_cards:
                # Last resort — grab full page source text
                logger.warning("No cards found, falling back to full page text extraction")
                page_text = driver.find_element(By.TAG_NAME, 'body').get_attribute('innerHTML')
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(page_text, 'html.parser')
                clean_text = soup.get_text(separator=' ')
                rows = extract_data_from_text(clean_text, search_url, keyword, city, platform)
                for row in rows:
                    if not scraping_active:
                        break
                    found_count += 1
                    await websocket.send_json({"type": "data", "row": row, "total": found_count})
            else:
                # ── Per-card extraction + deep visit ──────────────
                urls_to_visit = []

                for card in result_cards:
                    if not scraping_active:
                        break
                    try:
                        card_text = card.text

                        # Get link
                        href = ''
                        try:
                            link_el = card.find_element(By.CSS_SELECTOR, 'a[href]')
                            href = link_el.get_attribute('href') or ''
                            # Skip Google internal links
                            if any(x in href for x in ['google.com/search', 'accounts.google', 'support.google']):
                                href = ''
                        except:
                            pass

                        # First try extracting from snippet text
                        rows = extract_data_from_text(card_text, href, keyword, city, platform)
                        for row in rows:
                            found_count += 1
                            await websocket.send_json({"type": "data", "row": row, "total": found_count})

                        # Queue URL for deep scrape if it looks promising
                        if href and href.startswith('http'):
                            urls_to_visit.append(href)

                    except Exception as e:
                        logger.debug(f"Card error: {e}")
                        continue

                # ── Deep visit each result URL ─────────────────────
                await websocket.send_json({
                    "type": "status",
                    "message": f"🔎 Deep scraping {len(urls_to_visit)} pages...",
                    "progress": progress + 5
                })

                for url in urls_to_visit[:8]:  # max 8 deep visits per page
                    if not scraping_active:
                        break
                    await deep_scrape_page(driver, url, keyword, city, platform, websocket)
                    await asyncio.sleep(random.uniform(1.5, 3.0))

            # ── Next page ──────────────────────────────────────────
            if page_num < max_pages - 1 and scraping_active:
                try:
                    next_btn = driver.find_element(By.ID, 'pnnext')
                    driver.execute_script("arguments[0].click();", next_btn)
                    await asyncio.sleep(random.uniform(3, 5))
                    # Wait for next page results
                    WebDriverWait(driver, 10).until(
                        lambda d: len(d.find_elements(By.CSS_SELECTOR, 'div.tF2Cxc, div.g')) >= 2
                    )
                except:
                    logger.info("No next page button found")
                    break

        await websocket.send_json({
            "type": "done",
            "message": f"✅ Done! {found_count} leads found.",
            "progress": 100,
            "total": found_count
        })

    except Exception as e:
        logger.error(f"Scraper error: {e}")
        await websocket.send_json({"type": "error", "message": f"Error: {str(e)}"})
    finally:
        if driver:
            try:
                driver.quit()
            except:
                pass
        scraping_active = False

async def deep_scrape_page(driver, url, keyword, city, platform, websocket):
    global scraping_active, found_count
    original_window = driver.current_window_handle
    try:
        driver.execute_script("window.open(arguments[0], '_blank');", url)
        await asyncio.sleep(random.uniform(2, 3.5))

        if len(driver.window_handles) < 2:
            return

        driver.switch_to.window(driver.window_handles[-1])

        # Wait for body
        try:
            WebDriverWait(driver, 8).until(
                EC.presence_of_element_located((By.TAG_NAME, 'body'))
            )
        except:
            pass

        # Human scroll
        for i in range(3):
            driver.execute_script(f"window.scrollTo(0, {i * 600});")
            await asyncio.sleep(random.uniform(0.5, 1.0))

        page_text = driver.find_element(By.TAG_NAME, 'body').text
        rows = extract_data_from_text(page_text, url, keyword, city, platform)

        for row in rows:
            if not scraping_active:
                break
            found_count += 1
            await websocket.send_json({"type": "data", "row": row, "total": found_count})
            await asyncio.sleep(0.05)

    except Exception as e:
        logger.debug(f"Deep scrape failed for {url}: {e}")
    finally:
        try:
            driver.close()
        except:
            pass
        try:
            driver.switch_to.window(original_window)
        except:
            pass

# ─── WebSocket endpoint ────────────────────────────────────────────────────────
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    global scraping_active, seen_entries, total_searches, found_count
    await websocket.accept()
    logger.info("WebSocket connected")

    try:
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)

            if msg["action"] == "start":
                scraping_active = True
                seen_entries.clear()
                found_count = 0
                keyword = msg["keyword"]
                city = msg["city"]
                platform = msg["platform"]

                await websocket.send_json({
                    "type": "status",
                    "message": "🚀 Starting scraper...",
                    "progress": 2
                })

                await scrape_google(websocket, keyword, city, platform)

            elif msg["action"] == "stop":
                scraping_active = False
                await websocket.send_json({
                    "type": "status",
                    "message": "⛔ Search stopped.",
                    "progress": 0
                })

            elif msg["action"] == "clear":
                seen_entries.clear()
                found_count = 0
                await websocket.send_json({"type": "cleared"})

            elif msg["action"] == "ping":
                await websocket.send_json({"type": "pong"})

    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
        scraping_active = False
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        scraping_active = False

# ─── Stats endpoint ────────────────────────────────────────────────────────────
@app.get("/stats")
def get_stats():
    return {
        "total_searches": total_searches,
        "found_count": found_count,
        "is_active": scraping_active
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)