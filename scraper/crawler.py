
# import os
# import requests
# from urllib.parse import urlparse
# from scraper.fetcher import smart_fetch
# from scraper.parser import clean_filename, clean_text, same_domain
# from scraper.storage import save_text, save_file
# from scraper.config import MAX_PAGES, PLAYWRIGHT_ARGS, HEADLESS, USER_AGENT
# from playwright.sync_api import sync_playwright

# FILE_EXTS = [".pdf", ".docx", ".xlsx", ".pptx", ".csv", ".txt"]

# def is_file_url(url):
#     ext = os.path.splitext(urlparse(url).path)[1].lower()
#     return ext in FILE_EXTS

# def download_file(url):
#     try:
#         r = requests.get(url, timeout=10)
#         return r.content if r.status_code == 200 else None
#     except:
#         return None

# def crawl_domain(tenant_id: str, domain: str):
#     visited = set()
#     queue = [domain]
#     host = urlparse(domain).netloc

#     with sync_playwright() as pw:
#         browser = pw.chromium.launch(headless=HEADLESS, args=PLAYWRIGHT_ARGS)

#         count = 0
#         while queue and count < MAX_PAGES:
#             url = queue.pop(0)
#             if url in visited:
#                 continue
#             visited.add(url)
#             print("[CRAWL]", url)

#             # file
#             if is_file_url(url):
#                 data = download_file(url)
#                 if data:
#                     save_file(tenant_id, clean_filename(url), data, os.path.splitext(url)[1])
#                 continue

#             text, links = smart_fetch(browser, url)
#             text = clean_text(text)
#             save_text(tenant_id, clean_filename(url), text)

#             for link in links:
#                 if same_domain(domain, link) and link not in visited:
#                     queue.append(link)

#             count += 1

#         browser.close()



import os
import requests
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

from scraper.fetcher import smart_fetch
from scraper.parser import (
    clean_text,
    clean_filename,
    normalize_url,
    same_domain
)
from scraper.storage import save_text, save_file
from scraper.config import MAX_PAGES, HEADLESS, PLAYWRIGHT_ARGS

FILE_EXTS = [".pdf", ".docx", ".xlsx", ".pptx", ".csv", ".txt"]

def is_file_url(url: str) -> bool:
    return os.path.splitext(urlparse(url).path)[1].lower() in FILE_EXTS

def crawl_domain(tenant_id: str, domain: str):
    visited = set()
    queue = [normalize_url(domain)]

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=HEADLESS, args=PLAYWRIGHT_ARGS)
        context = browser.new_context()

        count = 0
        while queue and count < MAX_PAGES:
            url = normalize_url(queue.pop(0))
            if url in visited:
                continue

            visited.add(url)
            print("[CRAWL]", url)

            if is_file_url(url):
                try:
                    r = requests.get(url, timeout=12)
                    if r.status_code == 200:
                        save_file(
                            tenant_id,
                            clean_filename(url),
                            r.content,
                            os.path.splitext(url)[1]
                        )
                except Exception:
                    pass
                continue

            text, links = smart_fetch(context, url)
            text = clean_text(text)

            if text:
                save_text(tenant_id, clean_filename(url), text)

            for link in links:
                link = normalize_url(link)
                if same_domain(domain, link) and link not in visited:
                    queue.append(link)

            count += 1

        context.close()
        browser.close()
