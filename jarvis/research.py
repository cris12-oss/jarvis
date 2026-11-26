from html.parser import HTMLParser

import httpx


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


async def search(query):
    async with httpx.AsyncClient(timeout=15, trust_env=False) as client:
        response = await client.get("https://api.crossref.org/works",
            params={"query.bibliographic": query, "rows": 5,
                    "select": "DOI,title,author,published,abstract"})
        response.raise_for_status()
    sources = []
    for entry in response.json()["message"]["items"]:
        title = (entry.get("title") or ["Sin título"])[0]
        doi = entry.get("DOI", "")
        if not doi.startswith("10.") or any(ch.isspace() for ch in doi):
            continue
        abstract = PlainText()
        abstract.feed(entry.get("abstract", "")[:12000])
        sources.append({"title": title, "url": "https://doi.org/" + doi,
                        "abstract": " ".join(" ".join(abstract.parts).split())[:2500]})
    return sources
