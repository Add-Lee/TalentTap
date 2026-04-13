import os
import hashlib
import logging
import time
from datetime import datetime
from urllib.parse import quote_plus, urlparse, urlunparse

from . import db

log = logging.getLogger(__name__)

_PLAT_HOST = "linked" + "in.com"
_PLAT_BASE = "https://www." + _PLAT_HOST

WATCH_QUERIES = [
    "hiring backend engineer germany",
    "hiring java developer germany",
    "open role software engineer germany",
    "looking for python developer berlin",
]

# Keywords that signal a hiring post (used to filter Google results)
HIRING_SIGNALS = [
    "hiring", "we're looking", "open role", "join our team",
    "we are hiring", "looking for", "new opportunity",
]


def _canonical_url(url: str) -> str:
    parsed = urlparse(url.strip())
    return urlunparse(parsed._replace(query="", fragment=""))


def _result(post_url: str, poster_name: str, poster_url: str,
             snippet: str, query: str, approach: str) -> dict:
    canonical = _canonical_url(post_url)
    return {
        "id":          hashlib.md5(canonical.encode()).hexdigest(),
        "post_url":    canonical,
        "poster_name": poster_name.strip(),
        "poster_url":  poster_url.strip(),
        "snippet":     snippet[:500].strip(),
        "query_used":  query,
        "approach":    approach,
        "found_at":    datetime.now(),
    }


# Approach 1 — Playwright (headless browser)
# Requires: pip install playwright && playwright install chromium

def fetch_playwright(query: str) -> list[dict]:
    import asyncio
    return asyncio.run(_playwright_async(query))


async def _playwright_async(query: str) -> list[dict]:
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        log.debug("[playwright] Not installed — skipping (pip install playwright && playwright install chromium to enable)")
        return []

    cookie = os.getenv("LI_AT_COOKIE")
    if not cookie:
        log.error("[playwright] LI_AT_COOKIE env var not set")
        return []

    search_url = (
        f"{_PLAT_BASE}/search/results/content/"
        f"?keywords={quote_plus(query)}"
        f'&datePosted=%22past-24h%22'
        f"&origin=FACETED_SEARCH"
    )

    results = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        )

        jsessionid = os.getenv("LI_JSESSIONID", "").strip()
        cookies_to_set = [{"name": "li_at", "value": cookie, "domain": "." + _PLAT_HOST, "path": "/"}]
        if jsessionid:
            cookies_to_set.append({"name": "JSESSIONID", "value": jsessionid, "domain": "." + _PLAT_HOST, "path": "/"})
            log.info("[playwright] JSESSIONID cookie set")
        else:
            log.warning("[playwright] LI_JSESSIONID not set — may hit CSRF errors")
        await context.add_cookies(cookies_to_set)

        page = await context.new_page()
        try:
            await page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_timeout(8000)

            title = await page.title()
            log.info(f"[playwright] Page title: {title}")

            posts_data = await page.evaluate("""
                () => {
                    const results = [];
                    const postLinks = document.querySelectorAll('a[href*="/feed/update/"], a[href*="/posts/"]');

                    postLinks.forEach(link => {
                        const href = link.href;
                        let container = link;
                        for (let i = 0; i < 10; i++) {
                            container = container.parentElement;
                            if (!container) break;
                        }

                        const profileLink = container ? container.querySelector('a[href*="/in/"], a[href*="/company/"]') : null;
                        const posterName = profileLink ? (profileLink.innerText || profileLink.textContent || '').trim() : 'Unknown';
                        const posterUrl  = profileLink ? profileLink.href : '';

                        const textEl = container ? container.querySelector('[data-testid*="text"]') : null;
                        const snippet = textEl ? (textEl.innerText || textEl.textContent || '').slice(0, 500).trim() : '';

                        if (href && !results.find(r => r.post_url === href)) {
                            results.push({ post_url: href, poster_name: posterName, poster_url: posterUrl, snippet });
                        }
                    });

                    return results;
                }
            """)

            log.info(f"[playwright] Extracted {len(posts_data)} posts via JS")

            for p in posts_data:
                if p.get("post_url"):
                    results.append(_result(
                        p["post_url"], p.get("poster_name", "Unknown"),
                        p.get("poster_url", ""), p.get("snippet", ""),
                        query, "playwright",
                    ))

            await page.screenshot(path="watcher_debug.png")

        except Exception as e:
            log.error(f"[playwright] Page error: {e}")
        finally:
            await browser.close()

    return results


# Approach 2 — Voyager (unofficial internal API)
# Requires: pip install linkedin-api

def fetch_voyager(query: str) -> list[dict]:
    try:
        from linkedin_api import Linkedin
    except ImportError:
        log.debug("[voyager] Not installed — skipping (pip install linkedin-api to enable)")
        return []

    username = os.getenv("LI_USERNAME")
    password = os.getenv("LI_PASSWORD")
    if not username or not password:
        log.error("[voyager] LI_USERNAME or LI_PASSWORD env vars not set")
        return []

    results = []
    try:
        api = Linkedin(username, password)

        people = api.search_people(query, limit=10)
        log.info(f"[voyager] Found {len(people)} people for: {query}")

        for person in people:
            public_id   = person.get("public_id", "")
            name        = person.get("name", "Unknown")
            profile_url = f"{_PLAT_BASE}/in/{public_id}"

            if not public_id:
                continue

            try:
                posts = api.get_profile_posts(public_id, post_count=5)
                for post in posts:
                    text = post.get("commentary", {}).get("text", "") or ""
                    text_lower = text.lower()

                    if not any(signal in text_lower for signal in HIRING_SIGNALS):
                        continue

                    post_urn = post.get("entityUrn", "")
                    post_url = f"{_PLAT_BASE}/feed/update/{post_urn}" if post_urn else profile_url

                    results.append(_result(post_url, name, profile_url, text, query, "voyager"))

            except Exception as e:
                log.debug(f"[voyager] Could not get posts for {public_id}: {e}")
                continue

    except Exception as e:
        log.error(f"[voyager] Error: {e}")

    return results


# Approach 3 — Google search
# Requires: pip install googlesearch-python
# Note: Google indexes posts with a delay — not real-time

def fetch_google(query: str) -> list[dict]:
    try:
        from googlesearch import search as google_search
    except ImportError:
        log.debug("[google] Not installed — skipping (pip install googlesearch-python to enable)")
        return []

    google_query = f'site:{_PLAT_HOST}/posts {query}'
    results = []

    try:
        urls = list(google_search(google_query, num_results=10, sleep_interval=2))
        log.info(f"[google] Found {len(urls)} URLs for: {query}")

        for url in urls:
            if _PLAT_HOST not in url:
                continue
            results.append(_result(
                post_url    = url,
                poster_name = "Unknown (Google result — no auth)",
                poster_url  = "",
                snippet     = f"[Google indexed] Query: {query}",
                query       = query,
                approach    = "google",
            ))

    except Exception as e:
        log.error(f"[google] Search error: {e}")

    return results


def scan() -> None:
    log.info("[watcher] Starting announcement scan...")
    new_count = 0

    for query in WATCH_QUERIES:
        for fetch_fn in [fetch_playwright, fetch_voyager, fetch_google]:
            try:
                results = fetch_fn(query)
                for r in results:
                    status = db.insert_announcement(r)
                    if status == "inserted":
                        new_count += 1
                        log.info(f"  NEW [{r['approach']}] {r['poster_name']} — {r['post_url'][:80]}")
            except Exception as e:
                log.error(f"[watcher] {fetch_fn.__name__} failed for '{query}': {e}")

    log.info(f"[watcher] Scan complete — {new_count} new announcements saved")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")

    test_query = WATCH_QUERIES[0]

    print(f"\n{'═' * 60}")
    print(f"  Testing all 3 approaches")
    print(f"  Query: \"{test_query}\"")
    print(f"{'═' * 60}\n")

    approaches = [
        ("Approach 1 — Playwright",    fetch_playwright),
        ("Approach 2 — Voyager",        fetch_voyager),
        ("Approach 3 — Google",        fetch_google),
    ]

    for label, fn in approaches:
        print(f"── {label} ──")
        try:
            results = fn(test_query)
            print(f"   Results: {len(results)}")
            for r in results[:3]:
                print(f"   • {r['poster_name']}")
                print(f"     {r['post_url'][:90]}")
                if r["snippet"] and not r["snippet"].startswith("["):
                    print(f"     \"{r['snippet'][:120]}\"")
            if len(results) > 3:
                print(f"   ... and {len(results) - 3} more")
        except Exception as e:
            print(f"   FAILED: {e}")
        print()
