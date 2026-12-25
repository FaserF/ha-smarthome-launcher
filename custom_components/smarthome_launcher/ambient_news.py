"""Opt-in Google News / Custom RSS fetcher & Smart Home alert detector for HA Ambient."""

from __future__ import annotations

import asyncio
import html
import logging
import re
import time
from typing import Any
from urllib.parse import quote_plus
from xml.etree import ElementTree as ET

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

_LOGGER = logging.getLogger(__name__)
_CACHE_TTL_SEC = 900.0
_NEWS_CACHE: dict[str, tuple[float, list[dict[str, str]]]] = {}

_SECURITY_CLASSES = frozenset(
    {"smoke", "gas", "moisture", "tamper", "carbon_monoxide", "problem"}
)
_APPLIANCE_HINTS = (
    "washer",
    "washing",
    "dryer",
    "dishwasher",
    "waschmaschine",
    "trockner",
    "spülmaschine",
)
_DONE_STATES = frozenset({"done", "finished", "complete", "completed", "fertig"})


def _locale_params(hass: HomeAssistant) -> tuple[str, str, str]:
    lang = str(getattr(hass.config, "language", "en") or "en").split("-")[0].lower()
    country = str(getattr(hass.config, "country", "") or "").upper()
    if not country:
        country = "DE" if lang == "de" else "US"
    hl = "en-US" if lang == "en" and country == "US" else lang
    return hl, country, f"{country}:{lang}"


def parse_rss_xml(
    xml_text: str, category: str, fallback_source: str = "Google News", limit: int = 4
) -> list[dict[str, str]]:
    """Parse RSS 2.0 or Atom 1.0 XML into ambient news item dicts."""
    if not xml_text or not xml_text.strip():
        return []
    items: list[dict[str, str]] = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []

    nodes = root.findall(".//item")
    is_atom = not nodes
    if is_atom:
        nodes = root.findall(".//{http://www.w3.org/2005/Atom}entry") or root.findall(".//entry")

    for node in nodes:
        if is_atom:
            title_el = node.find("{http://www.w3.org/2005/Atom}title")
            if title_el is None:
                title_el = node.find("title")
            link_el = node.find("{http://www.w3.org/2005/Atom}link")
            if link_el is None:
                link_el = node.find("link")
            title = html.unescape((title_el.text or "").strip()) if title_el is not None else ""
            url = (link_el.attrib.get("href") or (link_el.text or "")).strip() if link_el is not None else ""
            source = fallback_source
        else:
            title_el = node.find("title")
            link_el = node.find("link")
            src_el = node.find("source")
            title = html.unescape((title_el.text or "").strip()) if title_el is not None else ""
            url = (link_el.text or "").strip() if link_el is not None else ""
            source = html.unescape((src_el.text or "").strip()) if src_el is not None else fallback_source
            if title and source and title.endswith(f" - {source}"):
                title = title[: -(len(source) + 3)].strip()
        if not title or not url.startswith(("http://", "https://")):
            continue
        title = re.sub(r"\s+", " ", title)[:110]
        items.append(
            {
                "category": category,
                "title": title,
                "source": source,
                "url": url,
                "qr_url": url,
                "accent": "#38BDF8",
            }
        )
        if len(items) >= limit:
            break
    return items


async def async_fetch_ambient_news(
    hass: HomeAssistant,
    enabled: bool = False,
    topics: list[str] | None = None,
    custom_query: str = "",
    custom_rss_urls: list[str] | None = None,
) -> list[dict[str, str]]:
    """Fetch cached Google News & Custom RSS items. Makes 0 requests when disabled."""
    if not enabled:
        return []
    hl, gl, ceid = _locale_params(hass)
    norm_topics = [t.strip().upper() for t in (topics or ["TOP", "TECHNOLOGY"]) if t.strip()]
    norm_rss = [u.strip() for u in (custom_rss_urls or []) if u.strip().startswith(("http://", "https://"))]
    cache_key = f"{hl}:{gl}:{','.join(norm_topics)}:{custom_query}:{','.join(norm_rss)}"
    now = time.monotonic()
    cached = _NEWS_CACHE.get(cache_key)
    if cached and now - cached[0] < _CACHE_TTL_SEC:
        return cached[1]

    urls: list[tuple[str, str, str]] = []
    for topic in norm_topics[:3]:
        if topic == "TOP":
            u = f"https://news.google.com/rss?hl={hl}&gl={gl}&ceid={ceid}"
        else:
            u = f"https://news.google.com/rss/headlines/section/topic/{quote_plus(topic)}?hl={hl}&gl={gl}&ceid={ceid}"
        urls.append((u, f"NEWS • {topic}", "Google News"))
    if custom_query.strip():
        q = quote_plus(custom_query.strip())
        urls.append((f"https://news.google.com/rss/search?q={q}&hl={hl}&gl={gl}&ceid={ceid}", "NEWS • TOPIC", "Google News"))
    for idx, rss_url in enumerate(norm_rss[:4]):
        urls.append((rss_url, f"RSS • {idx + 1}", "RSS"))

    session = async_get_clientsession(hass)

    async def _fetch_one(url: str, cat: str, fallback_src: str) -> list[dict[str, str]]:
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=4.0)) as resp:
                if resp.status != 200:
                    return []
                body = await resp.text()
                return parse_rss_xml(body, cat, fallback_src, limit=3)
        except (aiohttp.ClientError, TimeoutError) as err:
            _LOGGER.debug("Ambient news fetch skipped (%s): %s", cat, err)
            return []

    batches = await asyncio.gather(*(_fetch_one(u, c, s) for u, c, s in urls))
    seen: set[str] = set()
    merged: list[dict[str, str]] = []
    for batch in batches:
        for item in batch:
            key = item["title"].lower()
            if key not in seen:
                seen.add(key)
                merged.append(item)
    merged = merged[:6]
    if merged:
        _NEWS_CACHE[cache_key] = (now, merged)
    return merged


def collect_smarthome_alerts(hass: HomeAssistant, german: bool = False) -> list[dict[str, str]]:
    """Collect prioritized window/door/security/appliance alerts from HA state machine."""
    alerts: list[dict[str, str]] = []
    for st in hass.states.async_all():
        eid = st.entity_id
        state = str(st.state or "").lower()
        if state in {"unavailable", "unknown", ""}:
            continue
        attrs = st.attributes or {}
        name = str(attrs.get("friendly_name") or eid)
        low_text = f"{eid} {name}".lower()
        dc = str(attrs.get("device_class") or "").lower()
        domain = eid.split(".", 1)[0]

        if domain == "lock" and state == "unlocked":
            alerts.append(
                {
                    "severity": "critical",
                    "title": f"{'Entriegelt' if german else 'Unlocked'}: {name}",
                    "detail": "Smart Home",
                }
            )
        elif domain == "binary_sensor" and state == "on":
            if dc in _SECURITY_CLASSES:
                alerts.append(
                    {
                        "severity": "critical",
                        "title": name,
                        "detail": "Sicherheitsalarm" if german else "Security alert",
                    }
                )
            elif dc == "window" or "fenster" in low_text or "window" in low_text:
                alerts.append(
                    {
                        "severity": "warning",
                        "title": f"{'Offen' if german else 'Open'}: {name}",
                        "detail": "Fensterkontakt" if german else "Window contact",
                    }
                )
            elif dc in {"door", "garage_door"}:
                alerts.append(
                    {
                        "severity": "warning",
                        "title": f"{'Offen' if german else 'Open'}: {name}",
                        "detail": "Türkontakt" if german else "Door contact",
                    }
                )
        elif domain == "sensor" and state in _DONE_STATES and any(k in low_text for k in _APPLIANCE_HINTS):
            alerts.append(
                {
                    "severity": "info",
                    "title": f"{'Fertig' if german else 'Done'}: {name}",
                    "detail": "Gerät bereit" if german else "Appliance finished",
                }
            )
    prio = {"critical": 0, "warning": 1, "info": 2}
    alerts.sort(key=lambda a: prio.get(a["severity"], 3))
    return alerts[:5]
