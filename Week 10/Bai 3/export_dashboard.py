"""Save the live Grafana dashboard as a PNG using headless Chromium."""

from pathlib import Path

from playwright.sync_api import sync_playwright


DASHBOARD_URL = (
    "http://127.0.0.1:3001/d/week10-red/week-10-7c-flask-red"
    "?orgId=1&from=now-5m&to=now&refresh=5s"
)
OUTPUT = Path(__file__).with_name("dashboard.png")


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1600, "height": 850}, device_scale_factor=1)
        page.goto(DASHBOARD_URL, wait_until="domcontentloaded", timeout=30000)
        for title in (
            "R | Request rate",
            "E | 5xx error rate",
            "E | 5xx error ratio",
            "D | p95 request duration",
        ):
            page.get_by_text(title, exact=True).wait_for(timeout=30000)
        page.wait_for_timeout(8000)
        page.screenshot(path=str(OUTPUT), full_page=True)
        browser.close()
    print(f"Saved {OUTPUT}")


if __name__ == "__main__":
    main()
