# # scraper/worker.py
# from scraper.crawler import crawl_domain

# def scrape_domain(tenant_id: str, domain: str):
#     """
#     Public entry used by UI or API.
#     """
#     if not domain.startswith("http"):
#         domain = "https://" + domain
#     print("=== SCRAPE START ===", tenant_id, domain)
#     crawl_domain(tenant_id, domain)
#     print("=== SCRAPE DONE ===")


from scraper.crawler import crawl_domain

def scrape_domain(tenant_id: str, domain: str):
    if not domain.startswith("http"):
        domain = "https://" + domain
    print("=== SCRAPE START ===", tenant_id, domain)
    crawl_domain(tenant_id, domain)
    print("=== SCRAPE COMPLETE ===")
