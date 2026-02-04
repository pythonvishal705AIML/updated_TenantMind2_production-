
# import os


# MODE = os.environ.get("SCRAPER_MODE", "LOCAL")  

# # GCS config (only used when MODE == "GCS")
# GCS_BUCKET = os.environ.get("GCS_BUCKET", "rag-tenants-galaxiq")
# GCS_ROOT = os.environ.get("GCS_ROOT", "tenants")
# GOOGLE_APPLICATION_CREDENTIALS = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "creds/gcp_service_key.json")


# HEADLESS = os.environ.get("SCRAPER_HEADLESS", "True").lower() == "true"
# MAX_PAGES = int(os.environ.get("SCRAPER_MAX_PAGES", "80"))
# TIMEOUT = int(os.environ.get("SCRAPER_TIMEOUT", "12"))

# PLAYWRIGHT_ARGS = [
#     "--disable-blink-features=AutomationControlled",
#     "--no-sandbox",
#     "--disable-setuid-sandbox",
#     "--disable-dev-shm-usage"
# ]
# USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"




import os


MODE = os.environ.get("SCRAPER_MODE", "LOCAL")  

# GCS config (only used when MODE == "GCS")
GCS_BUCKET = os.environ.get("GCS_BUCKET", "rag-tenants-galaxiq")
GCS_ROOT = os.environ.get("GCS_ROOT", "tenants")
GOOGLE_APPLICATION_CREDENTIALS = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "creds/gcp_service_key.json")


HEADLESS = os.environ.get("SCRAPER_HEADLESS", "True").lower() == "true"
MAX_PAGES = int(os.environ.get("SCRAPER_MAX_PAGES", "80"))
TIMEOUT = int(os.environ.get("SCRAPER_TIMEOUT", "12"))

PLAYWRIGHT_ARGS = [
    "--disable-blink-features=AutomationControlled",
    "--no-sandbox",
    "--disable-setuid-sandbox",
    "--disable-dev-shm-usage"
]
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
