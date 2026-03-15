#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Misst die Scrollhöhe (documentElement.scrollHeight) einer Seite mit Playwright,
Python und Chrome. Optionales Auto-Scroll bis ans Seitenende.

Nutzung:
  python measure_scrollheight.py https://example.com --autoscroll

Voraussetzungen:
  pip install playwright
  playwright install chrome
  # Wenn du explizit Google Chrome nutzen willst:
  # - Chrome installiert haben; Playwright startet ihn mit channel="chrome"
"""

import argparse
import json
import sys
from typing import Dict, Any
from playwright.sync_api import sync_playwright


def autoscroll_to_bottom(page, step_px: int = 1200, idle_ms: int = 300, max_loops: int = 50) -> None:
    """
    Scrollt schrittweise nach unten, bis keine Höhenänderung mehr festgestellt wird
    oder max_loops erreicht ist (für Seiten mit Lazy Loading nützlich).
    """
    last_height = -1
    for _ in range(max_loops):
        current_height = page.evaluate("() => document.documentElement.scrollHeight")
        if current_height == last_height:
            break
        last_height = current_height
        page.evaluate(f"(step) => window.scrollBy(0, step)", step_px)
        page.wait_for_timeout(idle_ms)
    # sicherheitshalber einmal ganz nach oben zurück
    # page.evaluate("() => window.scrollTo(0, 0)")


def measure(page) -> Dict[str, Any]:
    """
    Liest Scroll- und Viewport-Metriken aus.
    """
    return page.evaluate(
        """() => {
            const de = document.documentElement;
            const body = document.body || {};
            const max = (a,b) => Math.max(a||0, b||0);

            const scrollHeight = max(de.scrollHeight, body.scrollHeight);
            const scrollWidth  = max(de.scrollWidth,  body.scrollWidth);
            const clientHeight = max(de.clientHeight, body.clientHeight);
            const clientWidth  = max(de.clientWidth,  body.clientWidth);

            return {
                url: location.href,
                title: document.title,
                scrollHeight,
                scrollWidth,
                clientHeight,
                clientWidth,
                innerHeight: window.innerHeight,
                innerWidth: window.innerWidth,
                devicePixelRatio: window.devicePixelRatio || 1
            };
        }"""
    )


def main():
    parser = argparse.ArgumentParser(description="Miss die Scrollhöhe einer Webseite mit Playwright & Chrome.")
    parser.add_argument("url", help="Ziel-URL, z. B. https://www..de")
    parser.add_argument("--no-headless", action="store_true", help="Chrome im sichtbaren Modus starten.")
    parser.add_argument("--autoscroll", action="store_true", help="Vor der Messung bis zum Seitenende scrollen.")
    parser.add_argument("--timeout", type=int, default=30000, help="Timeout für Navigation in ms (Standard: 30000).")
    args = parser.parse_args()

    headless = not args.no_headless

    with sync_playwright() as p:
        # Versuche explizit Chrome zu starten; falls nicht vorhanden, fallback auf Chromium.
        try:
            browser = p.chromium.launch(channel="chrome", headless=headless)
        except Exception:
            browser = p.chromium.launch(headless=headless)

        context = browser.new_context()  # Standard-Viewport (passt für Messung)
        page = context.new_page()

        page.goto(args.url, wait_until="networkidle", timeout=args.timeout)

        if args.autoscroll:
            autoscroll_to_bottom(page)

        data = measure(page)
        print(json.dumps(data, ensure_ascii=False, indent=2))

        browser.close()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
