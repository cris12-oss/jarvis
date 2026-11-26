"""Búsqueda pública de solo lectura con destino fijo."""
from urllib.parse import urlsplit

import httpx


async def search(query):
    endpoint = "https://es.wikipedia.org/w/api.php"
    async with httpx.AsyncClient(timeout=15, trust_env=False) as client:
        response = await client.get(endpoint, headers={"User-Agent": "JarvisPersonalAssistant/0.1"},
            params={"action": "query", "generator": "search", "gsrsearch": query, "gsrlimit": 5,
                    "prop": "extracts|info", "inprop": "url", "exintro": 1, "explaintext": 1,
                    "exlimit": 5, "format": "json", "formatversion": 2})
        response.raise_for_status()
    records = response.json().get("query", {}).get("pages", [])
    sources = []
    for page in sorted(records, key=lambda row: row.get("index", 999)):
        url = page.get("fullurl", "")
        parsed = urlsplit(url)
        if parsed.scheme == "https" and parsed.netloc == "es.wikipedia.org" and parsed.path.startswith("/wiki/"):
            sources.append({"title": page["title"], "url": url, "abstract": page.get("extract", "")[:800]})
    return sources
