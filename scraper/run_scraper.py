# import os
# import re
# import requests
# from urllib.parse import urljoin, urlparse
# from bs4 import BeautifulSoup
# from playwright.sync_api import sync_playwright
# from google.cloud import storage

# # ---------------- CONFIG ----------------
# BUCKET_NAME = "rag-tenants-galaxiq"
# TENANT_ROOT = "tenants"

# os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "creds/gcp_service_key.json"
# client = storage.Client()
# bucket = client.bucket(BUCKET_NAME)

# HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"}
# MAX_PAGES = 50
# TIMEOUT = 12


# # ---------------- SAVE TO GCS ----------------
# def save_text(tenant_id, filename, text):
#     path = f"{TENANT_ROOT}/{tenant_id}/scraped_data/{filename}.txt"
#     blob = bucket.blob(path)
#     blob.upload_from_string(text, content_type="text/plain")
#     print("[GCS TEXT SAVED]", path)


# def save_file(tenant_id, filename, data, ext):
#     path = f"{TENANT_ROOT}/{tenant_id}/scraped_data/{filename}{ext}"
#     blob = bucket.blob(path)
#     blob.upload_from_string(data)
#     print("[GCS FILE SAVED]", path)


# def clean_filename(url):
#     return (
#         url.replace("https://", "")
#            .replace("http://", "")
#            .replace("/", "_")
#            .replace("?", "_")
#            .replace("&", "_")
#            .replace("=", "_")
#            .replace(":", "_")
#     )[:150]



# def fetch_static(url):
#     try:
#         r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
#         return r.text if r.status_code == 200 else ""
#     except:
#         return ""


# def fetch_js(browser, url):
#     try:
#         context = browser.new_context(
#             user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
#                        "AppleWebKit/537.36 (KHTML, like Gecko) "
#                        "Chrome/120.0.0.0 Safari/537.36",
#             viewport={"width": 1366, "height": 768},
#             java_script_enabled=True,
#         )

#         page = context.new_page()
#         page.goto(url, timeout=30000)

   
#         page.wait_for_load_state("networkidle")
#         page.wait_for_timeout(1500)

#         text = page.inner_text("body")
#         links = page.eval_on_selector_all("a", "els => els.map(a => a.href)")

#         page.close()
#         return text, links

#     except Exception as e:
#         print("[JS ERROR]", e)
#         return "", []



# def smart_fetch(browser, url):
#     static_html = fetch_static(url)

#     if static_html is None or len(static_html) < 200:
#         return fetch_js(browser, url)

#     soup = BeautifulSoup(static_html, "html.parser")
#     text = soup.get_text(separator="\n")

#     links = []
#     for a in soup.find_all("a", href=True):
#         links.append(urljoin(url, a["href"]))

#     return text, links


# def is_file_url(url):
#     ext = os.path.splitext(urlparse(url).path)[1].lower()
#     return ext in [".pdf", ".docx", ".xlsx", ".pptx", ".csv", ".txt"]


# def crawl_domain(tenant_id, domain):

#     visited = set()
#     queue = [domain]
#     domain_host = urlparse(domain).netloc

#     with sync_playwright() as pw:
#         browser = pw.chromium.launch(
#             headless=True,
#             args=[
#                 "--disable-blink-features=AutomationControlled",
#                 "--disable-web-security",
#                 "--no-sandbox",
#                 "--disable-setuid-sandbox",
#                 "--disable-dev-shm-usage",
#             ]
#         )

#         count = 0

#         while queue and count < MAX_PAGES:
#             url = queue.pop(0)

#             if url in visited:
#                 continue

#             visited.add(url)
#             print("\n[CRAWL]", url)

        
#             if is_file_url(url):
#                 try:
#                     r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
#                     if r.status_code == 200:
#                         save_file(tenant_id, clean_filename(url), r.content, os.path.splitext(url)[1])
#                 except:
#                     print("[FILE DOWNLOAD ERROR]", url)
#                 continue

#             text, links = smart_fetch(browser, url)
#             text = text.strip()

#             save_text(tenant_id, clean_filename(url), text)

#             for link in links:
#                 if urlparse(link).netloc == domain_host and link not in visited:
#                     queue.append(link)

#             count += 1

#         browser.close()

# def scrape_domain(tenant_id, domain):
#     if not domain.startswith("http"):
#         domain = "https://" + domain

#     print("\n========== START SCRAPING (GCS MODE) ==========\n")
#     crawl_domain(tenant_id, domain)
#     print("\n========== SCRAPING COMPLETE ==========\n")


from scraper.worker import scrape_domain

if __name__ == "__main__":
    tenant_id = input("Enter tenant_id: ").strip()
    domain = input("Enter domain (example.com): ").strip()
    scrape_domain(tenant_id, domain)
