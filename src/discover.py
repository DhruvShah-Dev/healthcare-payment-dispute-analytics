"""Create a source inventory from links on the official CMS IDR reports page."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen

PORTAL = "https://www.cms.gov/initiatives/no-surprise-billing/overview/policies-resources/independent-dispute-resolution-reports"
DISCLAIMER = "https://www.cms.gov/files/document/federal-idr-puf-data-disclaimer-user-agreement.pdf"
TERMS_SUMMARY = "Public download; use acknowledges CMS disclaimer; cite CMS; do not present altered data as CMS data."


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self.href: str | None = None
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.parts = []

    def handle_data(self, data: str) -> None:
        if self.href is not None:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href:
            label = " ".join(" ".join(self.parts).split())
            self.links.append((label, urljoin(PORTAL, self.href)))
            self.href = None
            self.parts = []


def _as_of(label: str) -> str | None:
    match = re.search(r"as of ([A-Za-z]+ \d{1,2}, \d{4})", label)
    return datetime.strptime(match.group(1), "%B %d, %Y").date().isoformat() if match else None


def _media(label: str) -> str:
    if label.endswith("(ZIP)"):
        return "application/zip"
    if label.endswith("(XLSX)"):
        return "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    if label.endswith("(PDF)") or label.endswith("(PDF) "):
        return "application/pdf"
    return "text/html"


def classify(label: str, url: str) -> tuple[str, str, str | None] | None:
    quarter = re.search(r"\b(20(?:23|24|25) Q[1-4])\b", label)
    if label.startswith("Federal IDR PUF for ") and quarter:
        return "puf", "core", quarter.group(1)
    if label.startswith("Federal IDR Supplemental Tables for ") and quarter:
        return "supplemental_tables", "core", quarter.group(1)
    if label.startswith("Supplemental Background on the Federal IDR PUF"):
        match = re.search(r"(20(?:23|24|25))-q([1-4]).*?q([1-4])", url)
        period = f"{match.group(1)} Q{match.group(2)}–Q{match.group(3)}" if match else None
        if period is None:
            year = re.search(r"\b(20(?:23|24|25))\b", label)
            if year and "January 1 - June 30" in label:
                period = f"{year.group(1)} Q1–Q2"
        return "supplemental_background", "documentation", period
    doc_names = {
        "Federal IDR PUF General Information": "puf_general_information",
        "Federal IDR Supplemental Tables General Information": "supplemental_general_information",
        "Federal IDR PUF Data Dictionary": "puf_data_dictionary",
        "Federal IDR PUF Data Disclaimer": "puf_disclaimer",
    }
    for prefix, category in doc_names.items():
        if label.startswith(prefix):
            return category, "documentation", None
    if label.startswith(("Initial Report on the Independent Dispute Resolution", "Partial Report on the Independent Dispute Resolution")):
        return "launch_report", "context", "2022"
    if label.startswith("Federal Independent Dispute Resolution Process—Status Update"):
        return "status_report", "context", "2022" if "2022" in label else "2023"
    return None


def build_inventory(html: str, retrieved_utc: str) -> dict:
    parser = LinkParser()
    parser.feed(html)
    sources = []
    seen = set()
    for label, url in parser.links:
        classified = classify(label, url)
        if not classified or url in seen:
            continue
        seen.add(url)
        category, scope, period = classified
        sources.append({
            "source_id": "cms-" + hashlib.sha256(url.encode()).hexdigest()[:16],
            "publisher": "Centers for Medicare & Medicaid Services",
            "landing_url": PORTAL,
            "direct_url": url,
            "label": label,
            "category": category,
            "scope": scope,
            "reporting_period": period,
            "date_basis": "closed quarter" if category == "puf" else None,
            "as_of_date": _as_of(label),
            "publication_revision_date": None,
            "expected_media_type": _media(label),
            "documentation_version": None,
            "access_terms": TERMS_SUMMARY,
            "terms_url": DISCLAIMER,
            "inventory_status": "listed_unverified",
        })
    sources.append({
        "source_id": "cms-idr-operations-2026-portal",
        "publisher": "Centers for Medicare & Medicaid Services",
        "landing_url": PORTAL,
        "direct_url": PORTAL,
        "label": "Federal IDR operational updates on CMS reports portal",
        "category": "operational_updates",
        "scope": "context",
        "reporting_period": "2026 updates available on portal",
        "date_basis": None,
        "as_of_date": None,
        "publication_revision_date": None,
        "expected_media_type": "text/html",
        "documentation_version": None,
        "access_terms": TERMS_SUMMARY,
        "terms_url": DISCLAIMER,
        "inventory_status": "listed_unverified",
    })
    return {"inventory_date_utc": retrieved_utc, "portal_url": PORTAL, "sources": sources}


def main() -> None:
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--output", type=Path, default=Path("data/manifests/source_inventory.json"))
    args.add_argument("--overwrite", action="store_true", help="Explicitly replace an existing inventory snapshot")
    parsed = args.parse_args()
    if parsed.output.exists() and not parsed.overwrite:
        args.error(f"Inventory exists: {parsed.output}; choose a new path or pass --overwrite")
    request = Request(PORTAL, headers={"User-Agent": "healthcare-idr-source-inventory/1.0"})
    with urlopen(request, timeout=30) as response:
        html = response.read().decode("utf-8")
    inventory = build_inventory(html, datetime.now(timezone.utc).isoformat())
    parsed.output.parent.mkdir(parents=True, exist_ok=True)
    parsed.output.write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Inventory: {len(inventory['sources'])} official links -> {parsed.output}")


if __name__ == "__main__":
    main()
