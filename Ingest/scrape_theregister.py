# pip install feedparser beautifulsoup4 python-dateutil requests
import requests, time, json, sys, random
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import feedparser
from datetime import datetime, timedelta, timezone

FEEDS_INDEX = "https://www.theregister.com/Design/page/feeds.html"

SESSION_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.7",
    "Referer": "https://www.theregister.com/",
    "Connection": "keep-alive",
}

class RegisterScraper:
    def __init__(self, feed_urls=None, max_items_per_feed=25, since_hours=24, delay_sec=0.5):
        """
        feed_urls: optional list of explicit feed URLs (RSS/Atom). If None, auto-discovers from FEEDS_INDEX.
        max_items_per_feed: upper bound per feed to parse/emit
        since_hours: only include items newer than now - since_hours (set None to disable time filtering)
        delay_sec: politeness delay between requests
        """
        self.feed_urls = feed_urls or []
        self.max_items_per_feed = max_items_per_feed
        self.since_dt = (datetime.now(timezone.utc) - timedelta(hours=since_hours)) if since_hours else None
        self.delay_sec = delay_sec

    def discover_feeds(self):
        """Scrape The Register's feed directory to find RSS/Atom links, with fallback."""
        print("Discovering feeds...")
        feeds = []
        url = FEEDS_INDEX

        for attempt in range(3):
            try:
                r = requests.get(url, headers=SESSION_HEADERS, timeout=15)
                if r.status_code == 403:
                    time.sleep(0.8 + random.random() * 0.6)
                    continue
                r.raise_for_status()

                soup = BeautifulSoup(r.text, "html.parser")
                for a in soup.find_all("a", href=True):
                    href = a["href"]
                    if any(tok in href.lower() for tok in (".rss", "/rss", "atom")):
                        feeds.append(urljoin(url, href))

                # de-dupe preserving order
                seen, deduped = set(), []
                for u in feeds:
                    if u not in seen:
                        seen.add(u)
                        deduped.append(u)
                if deduped:
                    self.feed_urls = deduped
                    print(f"Discovered {len(self.feed_urls)} feed(s).")
                    return self.feed_urls
            except requests.RequestException as e:
                print(f"[WARN] discovery attempt {attempt+1} failed: {e}", file=sys.stderr)
                time.sleep(0.8 + random.random() * 0.6)

        # Fallback list (add specific sections if you want)
        print("[WARN] Discovery blocked. Using fallback feed list.")
        self.feed_urls = [
            "https://www.theregister.com/headlines.rss",
            # "https://www.theregister.com/security/headlines.rss",
            # "https://www.theregister.com/software/headlines.rss",
            # "https://www.theregister.com/on_prem/headlines.rss",
            # "https://www.theregister.com/off_prem/headlines.rss",
        ]
        return self.feed_urls

    @staticmethod
    def _entry_datetime(entry):
        if getattr(entry, "published_parsed", None):
            return datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
        if getattr(entry, "updated_parsed", None):
            return datetime(*entry.updated_parsed[:6], tzinfo=timezone.utc)
        for key in ("published", "updated", "created"):
            val = getattr(entry, key, None)
            if val:
                try:
                    from email.utils import parsedate_to_datetime
                    dt = parsedate_to_datetime(val)
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=timezone.utc)
                    return dt.astimezone(timezone.utc)
                except Exception:
                    pass
        return None

    def scrape(self, output_path=None):
        """
        Returns a list of normalized items. If output_path is provided, writes JSONL there.
        """
        if not self.feed_urls:
            self.discover_feeds()

        all_items = []
        for feed_url in self.feed_urls:
            try:
                print(f"Fetching feed: {feed_url}", file=sys.stderr)

                # Fetch with browser-like headers
                r = requests.get(feed_url, headers=SESSION_HEADERS, timeout=15)
                if r.status_code == 403 and feed_url.endswith(".atom"):
                    alt = feed_url[:-5] + "rss"
                    print(f"[INFO] 403 on .atom, trying {alt}", file=sys.stderr)
                    r = requests.get(alt, headers=SESSION_HEADERS, timeout=15)
                r.raise_for_status()

                # Parse the bytes we fetched
                fp = feedparser.parse(r.content)
                print(f"HTTP {r.status_code} | bytes {len(r.content)} | entries {len(fp.entries)}", file=sys.stderr)

                feed_title = fp.feed.get("title", "The Register")
                count = 0
                for entry in fp.entries:
                    if count >= self.max_items_per_feed:
                        break

                    dt = self._entry_datetime(entry)
                    if self.since_dt and dt and dt < self.since_dt:
                        continue

                    item = {
                        "platform": "theregister",
                        "feed_url": feed_url,
                        "feed_title": feed_title,
                        "title": entry.get("title"),
                        "link": entry.get("link"),
                        "published": dt.isoformat() if dt else None,
                        "authors": [a.get("name") for a in entry.get("authors", [])] if entry.get("authors") else [],
                        "tags": [t.get("term") for t in entry.get("tags", [])] if entry.get("tags") else [],
                        "summary": entry.get("summary") or entry.get("description"),
                    }
                    all_items.append(item)
                    count += 1

                time.sleep(self.delay_sec)

            except Exception as e:
                print(f"[WARN] Failed {feed_url}: {e}", file=sys.stderr)
                continue

        if output_path:
            with open(output_path, "w", encoding="utf-8") as f:
                for it in all_items:
                    f.write(json.dumps(it, ensure_ascii=False) + "\n")
            print(f"Wrote {len(all_items)} items to {output_path}", file=sys.stderr)

        return all_items


if __name__ == "__main__":
    scraper = RegisterScraper(feed_urls=None, max_items_per_feed=15, since_hours=24, delay_sec=0.6)
    items = scraper.scrape(output_path="theregister.jsonl")
    print(f"Collected {len(items)} items")
