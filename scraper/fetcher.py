
# import requests
# from bs4 import BeautifulSoup
# from urllib.parse import urljoin
# from playwright.sync_api import sync_playwright
# from scraper.config import TIMEOUT, USER_AGENT, PLAYWRIGHT_ARGS, HEADLESS
# import time

# HEADERS = {"User-Agent": USER_AGENT}

# def fetch_static(url: str) -> str:
#     try:
#         r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
#         return r.text if r.status_code == 200 else ""
#     except Exception:
#         return ""

# def fetch_js_with_human_simulation(browser, url: str):
#     """
#     Use a playwright browser (context created outside) and perform human-like actions.
#     """
#     try:
#         context = browser.new_context(
#             user_agent=USER_AGENT,
#             viewport={"width": 1600, "height": 900},
#             java_script_enabled=True,
#             ignore_https_errors=True
#         )
#         page = context.new_page()
#         page.goto(url, timeout=60000, wait_until="networkidle")

#         # Wait for hydration & animations
#         page.wait_for_timeout(2500)

#         # Simulate human interactions
#         page.mouse.move(300, 200)
#         page.wait_for_timeout(300)
#         page.keyboard.press("PageDown")
#         page.wait_for_timeout(500)

#         # Scroll to trigger lazy loads
#         for _ in range(6):
#             page.mouse.wheel(0, 800)
#             page.wait_for_timeout(400)

#         # Final wait
#         page.wait_for_timeout(1000)

#         text = page.inner_text("body")
#         links = page.eval_on_selector_all("a", "els => els.map(a => a.href)")

#         page.close()
#         context.close()
#         return text, links
#     except Exception as e:
#         print("[fetch_js error]", e)
#         try:
#             page.close()
#         except:
#             pass
#         return "", []

# def smart_fetch(browser, url: str):
#     static_html = fetch_static(url)
#     if static_html is None or len(static_html) < 200:
#         return fetch_js_with_human_simulation(browser, url)
#     soup = BeautifulSoup(static_html, "html.parser")
#     text = soup.get_text(separator="\n")
#     links = [urljoin(url, a["href"]) for a in soup.find_all("a", href=True)]
#     return text, links



import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from scraper.config import TIMEOUT, USER_AGENT

HEADERS = {"User-Agent": USER_AGENT}

def fetch_static(url: str) -> str:
    try:
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        return r.text if r.status_code == 200 else ""
    except Exception:
        return ""

def fetch_js(context, url: str):
    try:
        page = context.new_page()
        page.goto(url, timeout=60000, wait_until="networkidle")

        # human-like behavior
        page.wait_for_timeout(1500)
        page.mouse.wheel(0, 1200)
        page.wait_for_timeout(800)

        text = page.inner_text("body")
        links = page.eval_on_selector_all("a", "els => els.map(a => a.href)")
        page.close()
        return text, links
    except Exception as e:
        print("[JS FETCH ERROR]", e)
        return "", []

def smart_fetch(context, url: str):
    html = fetch_static(url)
    soup = BeautifulSoup(html, "html.parser")

    text = soup.get_text(separator="\n", strip=True)
    if len(text) < 500:  # real content check
        return fetch_js(context, url)

    links = [urljoin(url, a["href"]) for a in soup.find_all("a", href=True)]
    return text, links
