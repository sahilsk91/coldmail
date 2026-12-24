"""
🔥 GREY HAT LEAD SCRAPER v3.0 - PLAYWRIGHT EDITION
Multi-engine dorking with headless browser support.
"""
import asyncio
import random
import re
import urllib.parse
from typing import List, Dict, Optional, Set
from dataclasses import dataclass, field
import httpx
from bs4 import BeautifulSoup
from pydantic import BaseModel

# Playwright for headless browser
try:
    from playwright.async_api import async_playwright, Browser, Page
    from playwright_stealth import stealth_async
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    stealth_async = None

# SerpApi for guaranteed results
SERPAPI_KEY = None  # Set via environment or direct assignment

# Tor proxy settings
TOR_PROXY = "socks5://127.0.0.1:9050"

def is_tor_running() -> bool:
    """Check if Tor is running on default port."""
    import socket
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex(('127.0.0.1', 9050))
        sock.close()
        return result == 0
    except:
        return False


class LeadData(BaseModel):
    """Extracted lead information."""
    source_url: str
    title: str
    emails: List[str] = []
    phones: List[str] = []
    social_links: Dict[str, str] = {}
    names: List[str] = []
    context: str = ""


class GreyHatScraper:
    """
    Advanced multi-engine dorking system with Playwright browser support.
    Supports: DDG, Bing, Startpage, Brave, Yahoo + Headless Chrome
    """
    
    # Extended User-Agent rotation (realistic browser fingerprints)
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36 Edg/121.0.0.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_3) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    ]
    
    # 🔥 AGGRESSIVE DORK TEMPLATES
    DORK_TEMPLATES = [
        # === EMAIL HUNTING ===
        'site:{site} "{keyword}" "@gmail.com"',
        'site:{site} "{keyword}" "@yahoo.com"',
        'site:{site} "{keyword}" "@hotmail.com"',
        'site:{site} "{keyword}" "email" "contact"',
        '"{keyword}" "@gmail.com" -site:google.com',
        '"{keyword}" "email me at"',
        '"{keyword}" "reach me at"',
        '"{keyword}" "contact:" "@"',
        
        # === FILE TYPES (GOLD MINES) ===
        'filetype:csv "{keyword}" "email"',
        'filetype:xls "{keyword}" "email" "phone"',
        'filetype:xlsx "{keyword}" "@gmail.com"',
        'filetype:pdf "{keyword}" "contact" "email"',
        'filetype:doc "{keyword}" "phone" "email"',
        'filetype:txt "{keyword}" "@"',
        'filetype:sql "{keyword}" "email"',
        'filetype:log "{keyword}" "@gmail.com"',
        'filetype:bak "{keyword}" "email"',
        'filetype:env "{keyword}"',  # Exposed .env files
        
        # === DIRECTORY LISTINGS (EXPOSED SERVERS) ===
        'intitle:"index of" "{keyword}"',
        'intitle:"index of" "email" "csv"',
        'intitle:"index of" "contacts"',
        'intitle:"index of" "leads"',
        'intitle:"index of" "customers"',
        'intitle:"index of" "database"',
        'intitle:"index of" ".sql"',
        'intitle:"index of" ".bak"',
        
        # === PASTE SITES ===
        'site:pastebin.com "{keyword}" "@gmail.com"',
        'site:paste.ee "{keyword}" "email"',
        'site:ghostbin.com "{keyword}"',
        'site:justpaste.it "{keyword}" "contact"',
        
        # === EXPOSED DATABASES ===
        'site:anonfiles.com "{keyword}"',
        'site:mega.nz "{keyword}" "email"',
        'site:drive.google.com "{keyword}" "contacts"',
        'site:docs.google.com/spreadsheets "{keyword}"',
        
        # === SOCIAL PLATFORMS ===
        'site:linkedin.com/in "{keyword}" "email"',
        'site:twitter.com "{keyword}" "@gmail.com"',
        'site:facebook.com "{keyword}" "contact"',
        'site:instagram.com "{keyword}" "DM"',
        'site:github.com "{keyword}" "@gmail.com"',
        'site:gitlab.com "{keyword}" "email"',
        'site:trello.com "{keyword}" "contact"',
        'site:notion.so "{keyword}" "email"',
        
        # === BUSINESS DIRECTORIES ===
        'site:yelp.com "{keyword}" "phone"',
        'site:yellowpages.com "{keyword}"',
        'site:crunchbase.com "{keyword}" "email"',
        'site:zoominfo.com "{keyword}"',
        
        # === CONFERENCE/EVENT LEAKS ===
        '"{keyword}" "attendee list" filetype:pdf',
        '"{keyword}" "speaker list" "email"',
        '"{keyword}" "participant" "@gmail.com"',
        
        # === FORUM SIGNATURES ===
        'site:reddit.com "{keyword}" "email me"',
        'site:quora.com "{keyword}" "contact"',
        '"{keyword}" "signature" "email"',
    ]
    
    # Target sites for site-specific dorks
    TARGET_SITES = [
        "linkedin.com", "twitter.com", "facebook.com", "instagram.com",
        "github.com", "gitlab.com", "trello.com", "notion.so",
        "yelp.com", "crunchbase.com", "angelist.com"
    ]
    
    # Regex patterns for extraction
    EMAIL_PATTERN = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
    PHONE_PATTERNS = [
        re.compile(r'\+?1?[-.\s]?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}'),  # US
        re.compile(r'\+?91[-.\s]?[0-9]{10}'),  # India
        re.compile(r'\+?44[-.\s]?[0-9]{10,11}'),  # UK
        re.compile(r'\+?[0-9]{1,4}[-.\s]?[0-9]{6,14}'),  # International
    ]
    SOCIAL_PATTERNS = {
        'linkedin': re.compile(r'linkedin\.com/in/([a-zA-Z0-9_-]+)'),
        'twitter': re.compile(r'twitter\.com/([a-zA-Z0-9_]+)'),
        'instagram': re.compile(r'instagram\.com/([a-zA-Z0-9_.]+)'),
        'facebook': re.compile(r'facebook\.com/([a-zA-Z0-9.]+)'),
        'github': re.compile(r'github\.com/([a-zA-Z0-9_-]+)'),
    }
    NAME_PATTERN = re.compile(r'\b([A-Z][a-z]+)\s+([A-Z][a-z]+)\b')
    
    def __init__(self, proxy: str = None, use_browser: bool = True, use_tor: bool = False):
        """Initialize with optional proxy, browser, and Tor support."""
        self.use_tor = use_tor
        
        # Auto-detect Tor if requested
        if use_tor:
            if is_tor_running():
                proxy = TOR_PROXY
                print("🧅 [Tor] Connected via SOCKS5 proxy")
            else:
                print("⚠️  [Tor] Not running! Start with: sudo systemctl start tor")
        
        self.proxy = proxy
        self.use_browser = use_browser and PLAYWRIGHT_AVAILABLE
        transport = None
        if proxy:
            transport = httpx.AsyncHTTPTransport(proxy=proxy)
        
        self.client = httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=True,
            verify=False,
            transport=transport
        )
        self.results_cache: Set[str] = set()  # Dedupe URLs
        
        # Playwright browser (initialized lazily)
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._context = None
    
    async def _get_browser(self):
        """Lazily initialize Playwright browser with stealth mode."""
        if not self.use_browser:
            return None
        
        if self._browser is None:
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(
                headless=True,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                    '--no-sandbox',
                    '--disable-web-security',
                    '--disable-features=IsolateOrigins,site-per-process',
                ]
            )
            self._context = await self._browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent=random.choice(self.USER_AGENTS),
                locale='en-US',
                timezone_id='America/New_York',
                geolocation={'latitude': 40.7128, 'longitude': -74.0060},
                permissions=['geolocation'],
            )
        return self._context
    
    async def _new_stealth_page(self):
        """Create a new page with stealth mode applied."""
        context = await self._get_browser()
        page = await context.new_page()
        if stealth_async:
            await stealth_async(page)
        return page
    
    async def close(self):
        await self.client.aclose()
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
    
    def _headers(self, referer: str = "https://www.google.com/") -> Dict[str, str]:
        """Generate realistic browser headers."""
        return {
            "User-Agent": random.choice(self.USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Referer": referer,
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "same-origin",
            "Sec-CH-UA": '"Chromium";v="122", "Not(A:Brand";v="24", "Google Chrome";v="122"',
            "Sec-CH-UA-Mobile": "?0",
            "Sec-CH-UA-Platform": '"Windows"',
        }
    
    def generate_dorks(self, keyword: str) -> List[str]:
        """Generate comprehensive dork list."""
        dorks = []
        
        for template in self.DORK_TEMPLATES:
            if "{site}" in template:
                for site in self.TARGET_SITES:
                    dorks.append(template.format(site=site, keyword=keyword))
            elif "{keyword}" in template:
                dorks.append(template.format(keyword=keyword))
            else:
                dorks.append(template)
        
        return list(set(dorks))
    
    # ==================== SEARCH ENGINES ====================
    
    async def search_bing(self, query: str, num_results: int = 15) -> List[str]:
        """Bing search (more lenient than Google)."""
        url = f"https://www.bing.com/search?q={urllib.parse.quote(query)}&count={num_results}"
        try:
            await asyncio.sleep(random.uniform(1, 3))
            resp = await self.client.get(url, headers=self._headers("https://www.bing.com/"))
            
            if resp.status_code != 200:
                print(f"  [Bing] HTTP {resp.status_code}")
                return []
            
            soup = BeautifulSoup(resp.text, 'html.parser')
            links = []
            
            # Bing result selectors
            for a in soup.select("li.b_algo h2 a"):
                href = a.get("href")
                if href and href.startswith("http"):
                    links.append(href)
            
            print(f"  [Bing] Found {len(links)} links")
            return links[:num_results]
        except Exception as e:
            print(f"  [Bing] Error: {e}")
            return []
    
    async def search_serpapi(self, query: str, num_results: int = 15) -> List[str]:
        """SerpApi search (guaranteed results, requires API key)."""
        import os
        api_key = SERPAPI_KEY or os.getenv("SERPAPI_KEY")
        
        if not api_key:
            print("  [SerpApi] No API key set. Set SERPAPI_KEY env variable.")
            return []
        
        try:
            url = "https://serpapi.com/search"
            params = {
                "q": query,
                "api_key": api_key,
                "engine": "google",
                "num": num_results,
            }
            
            resp = await self.client.get(url, params=params)
            if resp.status_code != 200:
                print(f"  [SerpApi] HTTP {resp.status_code}")
                return []
            
            data = resp.json()
            links = []
            
            for result in data.get("organic_results", []):
                link = result.get("link")
                if link:
                    links.append(link)
            
            print(f"  [SerpApi] Found {len(links)} links")
            return links[:num_results]
            
        except Exception as e:
            print(f"  [SerpApi] Error: {e}")
            return []
    
    async def search_bing_browser(self, query: str, num_results: int = 15) -> List[str]:
        """Bing search using headless browser with stealth mode."""
        if not self.use_browser:
            print("  [Bing-Browser] Playwright not available, falling back to HTTP")
            return await self.search_bing(query, num_results)
        
        try:
            page = await self._new_stealth_page()
            
            url = f"https://www.bing.com/search?q={urllib.parse.quote(query)}"
            print(f"  [Bing-Stealth] Navigating...")
            
            await page.goto(url, wait_until='domcontentloaded', timeout=15000)
            await asyncio.sleep(random.uniform(2, 4))  # Wait for JS to render
            
            # Scroll to load more results
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight / 2)")
            await asyncio.sleep(0.5)
            
            # Extract links
            links = []
            results = await page.query_selector_all("li.b_algo h2 a")
            for result in results:
                href = await result.get_attribute("href")
                if href and href.startswith("http"):
                    links.append(href)
            
            await page.close()
            
            print(f"  [Bing-Browser] Found {len(links)} links")
            return links[:num_results]
            
        except Exception as e:
            print(f"  [Bing-Browser] Error: {e}")
            return []
    
    async def search_ddg_browser(self, query: str, num_results: int = 15) -> List[str]:
        """DuckDuckGo search using headless browser with stealth mode."""
        if not self.use_browser:
            return await self.search_ddg(query, num_results)
        
        try:
            page = await self._new_stealth_page()
            
            url = f"https://duckduckgo.com/?q={urllib.parse.quote(query)}"
            print(f"  [DDG-Stealth] Navigating...")
            
            await page.goto(url, wait_until='domcontentloaded', timeout=15000)
            await asyncio.sleep(random.uniform(3, 5))  # DDG needs time for JS
            
            # DDG loads results via JS - try multiple selectors
            links = []
            
            # Modern DDG selectors
            selectors = [
                "article[data-testid='result'] a[data-testid='result-title-a']",
                "a.result__a",
                "div.result__body a",
                "li[data-layout='organic'] a",
            ]
            
            for selector in selectors:
                if links:
                    break
                results = await page.query_selector_all(selector)
                for result in results:
                    href = await result.get_attribute("href")
                    if href and href.startswith("http") and "duckduckgo.com" not in href:
                        links.append(href)
            
            # Fallback selector
            if not links:
                results = await page.query_selector_all("a.result__a")
                for result in results:
                    href = await result.get_attribute("href")
                    if href and href.startswith("http"):
                        links.append(href)
            
            await page.close()
            
            print(f"  [DDG-Browser] Found {len(links)} links")
            return links[:num_results]
            
        except Exception as e:
            print(f"  [DDG-Browser] Error: {e}")
            return []
    
    async def search_startpage(self, query: str, num_results: int = 15) -> List[str]:
        """Startpage search (privacy-focused, less blocking)."""
        url = "https://www.startpage.com/sp/search"
        data = {"query": query, "cat": "web", "language": "english"}
        try:
            await asyncio.sleep(random.uniform(2, 4))
            resp = await self.client.post(url, data=data, headers=self._headers("https://www.startpage.com/"))
            
            if resp.status_code != 200:
                print(f"  [Startpage] HTTP {resp.status_code}")
                return []
            
            soup = BeautifulSoup(resp.text, 'html.parser')
            links = []
            
            for a in soup.select("a.w-gl__result-url"):
                href = a.get("href")
                if href and href.startswith("http"):
                    links.append(href)
            
            print(f"  [Startpage] Found {len(links)} links")
            return links[:num_results]
        except Exception as e:
            print(f"  [Startpage] Error: {e}")
            return []
    
    async def search_brave(self, query: str, num_results: int = 15) -> List[str]:
        """Brave Search (independent index, less blocking)."""
        url = f"https://search.brave.com/search?q={urllib.parse.quote(query)}"
        try:
            await asyncio.sleep(random.uniform(1, 3))
            resp = await self.client.get(url, headers=self._headers("https://search.brave.com/"))
            
            if resp.status_code != 200:
                print(f"  [Brave] HTTP {resp.status_code}")
                return []
            
            soup = BeautifulSoup(resp.text, 'html.parser')
            links = []
            
            for a in soup.select("a.result-header"):
                href = a.get("href")
                if href and href.startswith("http"):
                    links.append(href)
            
            # Fallback selector
            if not links:
                for a in soup.select("div.snippet a"):
                    href = a.get("href")
                    if href and href.startswith("http") and "brave.com" not in href:
                        links.append(href)
            
            print(f"  [Brave] Found {len(links)} links")
            return links[:num_results]
        except Exception as e:
            print(f"  [Brave] Error: {e}")
            return []
    
    async def search_ddg(self, query: str, num_results: int = 15) -> List[str]:
        """DuckDuckGo Lite search."""
        url = "https://lite.duckduckgo.com/lite/"
        data = {"q": query, "kl": "us-en"}
        try:
            await asyncio.sleep(random.uniform(2, 5))
            resp = await self.client.post(url, data=data, headers=self._headers("https://duckduckgo.com/"))
            
            if resp.status_code != 200:
                print(f"  [DDG] HTTP {resp.status_code}")
                return []
            
            soup = BeautifulSoup(resp.text, 'html.parser')
            links = []
            
            for a in soup.select("td a"):
                href = a.get("href")
                if href and href.startswith("http") and "duckduckgo.com" not in href:
                    links.append(href)
            
            print(f"  [DDG] Found {len(links)} links")
            return links[:num_results]
        except Exception as e:
            print(f"  [DDG] Error: {e}")
            return []
    
    async def multi_engine_search(self, query: str, num_results: int = 10) -> List[str]:
        """Search across multiple engines for redundancy. Browser engines first."""
        # Browser-based engines (best success rate)
        if self.use_browser:
            engines = [
                self.search_bing_browser,
                self.search_ddg_browser,
            ]
        else:
            # HTTP-only fallback
            engines = [
                self.search_bing,
                self.search_brave,
                self.search_startpage,
                self.search_ddg,
            ]
        
        random.shuffle(engines)
        
        all_links = []
        for engine in engines[:2]:  # Use 2 engines per query
            links = await engine(query, num_results)
            all_links.extend(links)
            if len(all_links) >= num_results:
                break
        
        # Dedupe
        seen = set()
        unique = []
        for link in all_links:
            if link not in seen and link not in self.results_cache:
                seen.add(link)
                unique.append(link)
                self.results_cache.add(link)
        
        return unique[:num_results]
    
    # ==================== EXTRACTION ====================
    
    def extract_all(self, text: str, url: str = "") -> LeadData:
        """Extract emails, phones, social links, and names from text."""
        # Emails
        emails = set(self.EMAIL_PATTERN.findall(text))
        valid_emails = [
            e for e in emails 
            if len(e) < 60 and not any(x in e.lower() for x in [
                '.png', '.jpg', '.gif', '.css', '.js', 'example.com', 
                'youremail', 'email@', 'test@', 'noreply', 'no-reply'
            ])
        ]
        
        # Phones
        phones = set()
        for pattern in self.PHONE_PATTERNS:
            phones.update(pattern.findall(text))
        valid_phones = [p for p in phones if len(p) >= 10]
        
        # Social links
        social = {}
        for platform, pattern in self.SOCIAL_PATTERNS.items():
            match = pattern.search(text)
            if match:
                social[platform] = match.group(0)
        
        # Names (basic heuristic)
        names = set()
        for match in self.NAME_PATTERN.findall(text):
            full_name = f"{match[0]} {match[1]}"
            if len(full_name) > 5 and len(full_name) < 40:
                names.add(full_name)
        
        return LeadData(
            source_url=url,
            title="",
            emails=list(valid_emails),
            phones=list(valid_phones)[:5],
            social_links=social,
            names=list(names)[:10],
            context=text[:300].replace('\n', ' ').strip() + "..."
        )
    
    async def scrape_page(self, url: str) -> LeadData:
        """Scrape a page for lead data."""
        try:
            # Handle binary files
            is_binary = any(url.lower().endswith(ext) for ext in [
                '.pdf', '.xls', '.xlsx', '.doc', '.docx', '.csv', '.zip'
            ])
            
            resp = await self.client.get(url, headers=self._headers())
            
            if is_binary:
                # Scan raw bytes for emails
                text = resp.content.decode('utf-8', errors='ignore')
            else:
                text = resp.text
            
            lead = self.extract_all(text, url)
            
            # Get title
            if not is_binary:
                soup = BeautifulSoup(text, 'html.parser')
                lead.title = soup.title.string[:100] if soup.title else url.split('/')[-1]
            else:
                lead.title = f"[FILE] {url.split('/')[-1]}"
            
            return lead
            
        except Exception as e:
            return LeadData(source_url=url, title="Error", context=str(e))
    
    # ==================== MAIN ORCHESTRATOR ====================
    
    async def hunt(self, keyword: str, max_results: int = 20, max_dorks: int = 10) -> List[LeadData]:
        """
        Main hunting function.
        
        Args:
            keyword: Search term
            max_results: Maximum leads to return
            max_dorks: Number of dorks to run
        """
        dorks = self.generate_dorks(keyword)
        random.shuffle(dorks)
        
        print(f"\n🎯 TARGET: {keyword}")
        print(f"🔥 Generated {len(dorks)} dorks (running {max_dorks})")
        print("=" * 50)
        
        results: List[LeadData] = []
        
        for i, dork in enumerate(dorks[:max_dorks]):
            if len(results) >= max_results:
                break
                
            print(f"\n[{i+1}/{max_dorks}] 🔎 {dork}")
            
            # Multi-engine search
            links = await self.multi_engine_search(dork, num_results=10)
            
            for link in links:
                if len(results) >= max_results:
                    break
                
                print(f"  ⛏️  {link[:60]}...")
                lead = await self.scrape_page(link)
                
                if lead.emails or lead.phones:
                    print(f"     ✅ Emails: {len(lead.emails)} | Phones: {len(lead.phones)}")
                    results.append(lead)
                
                await asyncio.sleep(random.uniform(0.5, 1.5))
        
        print("\n" + "=" * 50)
        print(f"🏆 TOTAL LEADS FOUND: {len(results)}")
        
        return results


# Backwards compatibility alias
LeadScraper = GreyHatScraper
ScrapeResult = LeadData
