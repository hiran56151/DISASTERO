"""Official alert provider adapter for NDMA SACHET CAP RSS feeds."""

from __future__ import annotations

import html
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any

import httpx

from app.core.cache import cache
from app.core.config import get_settings


class NdmaSachetAdapter:
    """Fetches official Indian CAP alerts from NDMA SACHET without fabricating fallback alerts."""

    ATTRIBUTION = "NDMA SACHET National Disaster Alert Portal (CAP 1.2) — https://sachet.ndma.gov.in"

    @staticmethod
    def _classify_severity(text_blob: str) -> str:
        low = text_blob.lower()
        if "red" in low or "extreme" in low or "severe" in low or "high danger" in low:
            return "Severe / Red"
        if "orange" in low or "warning" in low or "medium danger" in low:
            return "Warning / Orange"
        if "yellow" in low or "watch" in low or "low danger" in low or "likely" in low:
            return "Watch / Yellow"
        return "Advisory"

    @staticmethod
    def _parse_sachet_payload(raw_text: str) -> list[dict[str, str]]:
        stripped = raw_text.lstrip()
        parsed: list[dict[str, str]] = []
        if stripped.startswith("<?xml") or stripped.startswith("<rss"):
            root = ET.fromstring(raw_text.encode("utf-8"))
            for item in root.findall("./channel/item"):
                parsed.append(
                    {
                        "title": (item.findtext("title") or "").strip(),
                        "link": (item.findtext("link") or "").strip(),
                        "description": (item.findtext("description") or "").strip(),
                        "pub_date": (item.findtext("pubDate") or "").strip(),
                        "author": (item.findtext("author") or "NDMA SACHET / IMD / SDMA").strip(),
                    }
                )
            return parsed

        # NDMA SACHET serves XSLT-styled HTML with <dd><a href="...FetchXMLFile...">title</a></dd><dt>...<span class="comments">date</span></dt>
        pattern = re.compile(
            r'<dd>\s*<a\s+href="([^"]+)"[^>]*>(.*?)</a>\s*</dd>\s*<dt>.*?<span\s+class="comments"[^>]*>(.*?)</span>',
            re.IGNORECASE | re.DOTALL,
        )
        for href, raw_title, raw_date in pattern.findall(raw_text):
            title = html.unescape(re.sub(r"<[^>]+>", "", raw_title)).strip()
            pub_date = html.unescape(re.sub(r"<[^>]+>", "", raw_date)).strip()
            parsed.append(
                {
                    "title": title,
                    "link": html.unescape(href).strip(),
                    "description": title,
                    "pub_date": pub_date,
                    "author": "NDMA SACHET CAP Grid (IMD / SDMA / DGRE)",
                }
            )
        return parsed

    async def fetch_official_alerts(self, state_filter: str | None = None) -> dict[str, Any]:
        settings = get_settings()
        cache_key = f"ndma_sachet_rss:{state_filter or 'all'}"
        cached = cache.get(cache_key)
        if cached is not None:
            return cached

        try:
            async with httpx.AsyncClient(
                timeout=settings.EXTERNAL_API_TIMEOUT_SECONDS,
                follow_redirects=True,
                headers={"User-Agent": "DISASTERO/1.0 (+preparedness-decision-support)"},
            ) as client:
                resp = await client.get(settings.NDMA_SACHET_RSS_URL)
                resp.raise_for_status()
                raw_text = resp.text

            raw_items = self._parse_sachet_payload(raw_text)
            if not raw_items and "<rss" not in raw_text.lower() and "cap" not in raw_text.lower():
                raise ValueError("Unexpected SACHET response format")

            items: list[dict[str, Any]] = []
            for entry in raw_items:
                title = entry["title"] or "Official Alert Bulletin"
                desc = entry["description"]
                text_blob = f"{title} {desc}".lower()
                if state_filter and state_filter.lower() not in text_blob:
                    continue

                items.append(
                    {
                        "title": title,
                        "issuing_authority": entry["author"],
                        "affected_location": state_filter or "India (see CAP XML)",
                        "severity": self._classify_severity(text_blob),
                        "issue_time": entry["pub_date"] or "See official link",
                        "expiry_time": "Refer to official CAP XML",
                        "description": desc[:400],
                        "source_link": entry["link"] or "https://sachet.ndma.gov.in",
                    }
                )

            payload = {
                "status": "available",
                "feed_label": "Official Alert Feed (NDMA SACHET CAP)",
                "attribution": self.ATTRIBUTION,
                "last_successful_update": datetime.now(timezone.utc).isoformat(),
                "alert_count": len(items),
                "alerts": items[:40],
                "notice": (
                    "Only verified alerts returned from the official NDMA SACHET feed are shown."
                    if items
                    else "Official feed reachable; zero matching active bulletins found for the current filter."
                ),
            }
            cache.set(cache_key, payload, ttl_seconds=300)
            return payload
        except Exception as exc:
            return {
                "status": "unavailable",
                "feed_label": "Official alert feed unavailable.",
                "attribution": self.ATTRIBUTION,
                "last_successful_update": None,
                "alert_count": 0,
                "alerts": [],
                "notice": (
                    f"Official alert feed unavailable ({type(exc).__name__}). "
                    "An unavailable feed MUST NOT be interpreted as confirmation that no danger exists. "
                    "Verify directly at https://sachet.ndma.gov.in or https://mausam.imd.gov.in."
                ),
            }


ndma_sachet_adapter = NdmaSachetAdapter()
