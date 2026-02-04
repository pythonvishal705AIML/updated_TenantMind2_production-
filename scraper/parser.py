# # scraper/parser.py
# import re
# from urllib.parse import urlparse

# def clean_text(text: str) -> str:
#     text = re.sub(r"\n\s*\n", "\n", text)
#     return text.strip()

# def clean_filename(url: str) -> str:
#     safe = (
#         url.replace("https://", "")
#            .replace("http://", "")
#            .replace("/", "_")
#            .replace("?", "_")
#            .replace("&", "_")
#            .replace("=", "_")
#            .replace(":", "_")
#     )
#     return safe[:150]

# def same_domain(base: str, target: str) -> bool:
#     try:
#         return urlparse(base).netloc == urlparse(target).netloc
#     except:
#         return False


import re
from urllib.parse import urlparse

BAD_CHARS = ["\x00", "\u200b", "\ufeff", "\u2028", "\u2029", "\r", "\t"]

def clean_text(text: str) -> str:
    for ch in BAD_CHARS:
        text = text.replace(ch, " ")
    text = re.sub(r"\n\s*\n+", "\n", text)
    return text.strip()

def clean_filename(url: str) -> str:
    safe = re.sub(r"[^\w\-_.]", "_", url)
    return safe[:150]

def normalize_url(url: str) -> str:
    url = url.split("#")[0]
    url = re.sub(r"[?&](utm_|ref=).*", "", url)
    return url.rstrip("/")

def same_domain(base: str, target: str) -> bool:
    return urlparse(base).netloc == urlparse(target).netloc
