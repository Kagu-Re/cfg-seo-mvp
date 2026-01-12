from __future__ import annotations
from typing import List, Dict
from xml.etree.ElementTree import Element, SubElement, tostring

def build_sitemap(base_url: str, paths: List[str]) -> str:
    urlset = Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for p in paths:
        url = SubElement(urlset, "url")
        loc = SubElement(url, "loc")
        loc.text = base_url.rstrip("/") + p
    return tostring(urlset, encoding="unicode")
