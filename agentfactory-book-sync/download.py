"""
Agent Factory Book Downloader & Syncer
=======================================
Downloads all chapters from https://agentfactory.panaversity.org/docs/
and saves them as clean, readable HTML files for offline use.

Run it ANY TIME to sync — it will ONLY download NEW chapters.
Existing chapters are never re-downloaded unless you use --force.

Usage:
    python download.py              # Smart sync (only new chapters)
    python download.py --force      # Re-download everything
    python download.py --check      # Just check how many new chapters exist
"""

import os
import sys
import json
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from datetime import datetime

BASE_URL    = "https://agentfactory.panaversity.org"
START_URL   = f"{BASE_URL}/docs/about"
OUTPUT_DIR  = "AgentFactory_Book"
MANIFEST    = os.path.join(OUTPUT_DIR, "manifest.json")
DELAY       = 1.2  # seconds between requests

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

# ── Templates ──────────────────────────────────────────────────────────────────

CHAPTER_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
  body {{
    font-family: Georgia, 'Times New Roman', serif;
    max-width: 860px; margin: 0 auto;
    padding: 2rem 1.5rem 4rem;
    background: #fafaf8; color: #1a1a1a;
    line-height: 1.8; font-size: 1.05rem;
  }}
  h1 {{ font-size: 2rem; margin-top: 2rem; border-bottom: 2px solid #333; padding-bottom: .5rem; }}
  h2 {{ font-size: 1.5rem; margin-top: 2rem; color: #2c2c2c; }}
  h3 {{ font-size: 1.2rem; color: #444; }}
  a  {{ color: #1a56db; }}
  code {{ background: #f0f0ec; padding: 2px 6px; border-radius: 4px; font-size: .92em; }}
  pre  {{ background: #f0f0ec; display: block; padding: 1rem; overflow-x: auto; border-radius: 6px; }}
  blockquote {{ border-left: 4px solid #ccc; margin: 1rem 0; padding: .5rem 1rem; color: #555; }}
  table {{ border-collapse: collapse; width: 100%; margin: 1rem 0; }}
  th, td {{ border: 1px solid #ccc; padding: .5rem .8rem; text-align: left; }}
  th {{ background: #eee; }}
  img {{ max-width: 100%; height: auto; }}
  nav.top-nav {{
    background: #1e293b; color: white; padding: .8rem 1.2rem;
    margin: -2rem -1.5rem 2rem;
    display: flex; gap: 1rem; align-items: center;
    font-family: sans-serif; font-size: .9rem; flex-wrap: wrap;
  }}
  nav.top-nav a {{ color: #93c5fd; text-decoration: none; }}
  nav.top-nav a:hover {{ text-decoration: underline; }}
  .prev-next {{
    display: flex; justify-content: space-between;
    margin-top: 3rem; padding-top: 1rem;
    border-top: 1px solid #ddd; font-family: sans-serif;
  }}
  .prev-next a {{
    background: #1e293b; color: white;
    padding: .5rem 1rem; border-radius: 6px;
    text-decoration: none; font-size: .9rem;
  }}
</style>
</head>
<body>
<nav class="top-nav">
  <a href="index.html">📚 Index</a>
  {prev_link}
  {next_link}
</nav>
{content}
<div class="prev-next">
  <div>{prev_btn}</div>
  <div>{next_btn}</div>
</div>
</body>
</html>"""

INDEX_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Agent Factory — Offline Book</title>
<style>
  body {{ font-family: Georgia, serif; max-width: 800px; margin: 0 auto; padding: 2rem; background: #fafaf8; }}
  h1   {{ font-size: 2rem; border-bottom: 2px solid #333; padding-bottom: .5rem; }}
  ul   {{ list-style: none; padding: 0; }}
  li   {{ margin: .4rem 0; }}
  a    {{ color: #1a56db; text-decoration: none; font-size: 1rem; }}
  a:hover {{ text-decoration: underline; }}
  .chapter {{ padding-left: 1.2rem; }}
  .meta    {{ color: #666; font-size: .85rem; font-family: sans-serif; margin: .5rem 0 1.5rem; }}
  .new-badge {{
    display: inline-block; background: #16a34a; color: white;
    font-size: .7rem; padding: 2px 7px; border-radius: 999px;
    font-family: sans-serif; vertical-align: middle; margin-left: .4rem;
  }}
  .sync-box {{
    background: #f0fdf4; border: 1px solid #86efac; border-radius: 8px;
    padding: 1rem 1.2rem; margin-bottom: 1.5rem;
    font-family: sans-serif; font-size: .9rem;
  }}
  .sync-box strong {{ color: #15803d; }}
  footer {{ margin-top: 3rem; font-size: .8rem; color: #999; font-family: sans-serif; }}
  footer code {{ background: #eee; padding: 2px 6px; border-radius: 4px; }}
</style>
</head>
<body>
<h1>📚 AI Agent Factory — Offline Book</h1>
{sync_box}
<p class="meta">Last synced: {last_sync} &nbsp;|&nbsp; {count} chapters saved.</p>
<ul>
{items}
</ul>
<footer>To sync new chapters: <code>python download.py</code></footer>
</body>
</html>"""


# ── Helpers ────────────────────────────────────────────────────────────────────

def slugify(url: str) -> str:
    path = urlparse(url).path.strip("/")
    return path.replace("/", "__") + ".html"


def load_manifest() -> dict:
    if os.path.exists(MANIFEST):
        with open(MANIFEST, encoding="utf-8") as f:
            return json.load(f)
    return {"downloaded": {}, "last_sync": None, "order": []}


def save_manifest(m: dict) -> None:
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(m, f, indent=2)


def get_all_links(session) -> list[tuple[str, str]]:
    """Return ordered list of (title, url) from the sidebar."""
    print("  Fetching chapter list from site...")
    resp = session.get(START_URL, headers=HEADERS, timeout=15)
    soup = BeautifulSoup(resp.text, "html.parser")

    seen, result = set(), []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if "/docs/" in href:
            full = urljoin(BASE_URL, href).split("#")[0].rstrip("/")
            if full not in seen:
                seen.add(full)
                result.append((a.get_text(strip=True), full))
    return result


def fetch_page(session, url: str) -> tuple[str, str]:
    """Download one page → (title, content_html)."""
    try:
        resp = session.get(url, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        t = soup.find("title")
        title = t.get_text().split("|")[0].strip() if t else "Untitled"

        body = (
            soup.find("article")
            or soup.find("main")
            or soup.find(class_="theme-doc-markdown")
            or soup.find(class_="markdown")
        )
        if body:
            for tag in body.find_all(["nav", "footer", "aside"]):
                tag.decompose()
            return title, str(body)

        return title, "<p>⚠️ Content could not be extracted (site may require JavaScript).</p>"
    except Exception as e:
        return "Error", f"<p>Failed: {url} — {e}</p>"


def nav_link(label: str, filename: str, arrow: str) -> str:
    return f'<a href="{filename}">{arrow} {label[:45]}</a>' if filename else ""


def write_chapter(title, filename, content, prev=None, nxt=None):
    html = CHAPTER_HTML.format(
        title=title,
        content=content,
        prev_link=nav_link(prev[0], prev[1], "←") if prev else "",
        next_link=nav_link(nxt[0],  nxt[1],  "→") if nxt  else "",
        prev_btn=f'<a href="{prev[1]}">← {prev[0][:50]}</a>' if prev else "",
        next_btn=f'<a href="{nxt[1]}">{nxt[0][:50]} →</a>'   if nxt  else "",
    )
    with open(os.path.join(OUTPUT_DIR, filename), "w", encoding="utf-8") as f:
        f.write(html)


def write_index(chapters, new_urls, last_sync):
    items = ""
    for title, filename, url in chapters:
        badge = '<span class="new-badge">NEW</span>' if url in new_urls else ""
        items += f'  <li class="chapter"><a href="{filename}">{title}</a>{badge}</li>\n'

    box = (
        f'<div class="sync-box">✅ <strong>{len(new_urls)} new chapter(s)</strong> added!</div>'
        if new_urls else
        '<div class="sync-box">✅ <strong>Up to date.</strong> No new chapters found.</div>'
    )
    with open(os.path.join(OUTPUT_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(INDEX_HTML.format(sync_box=box, last_sync=last_sync,
                                  count=len(chapters), items=items))


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    force      = "--force" in sys.argv
    check_only = "--check" in sys.argv

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    manifest = load_manifest()
    session  = requests.Session()

    # 1. Discover
    print("\n🔍 Checking site for chapters...")
    all_links = get_all_links(session)

    if not all_links:
        print("\n⚠️  No chapters found — site may need JavaScript. Try HTTrack instead.")
        return

    already   = set(manifest["downloaded"].keys())
    all_urls  = [u for _, u in all_links]
    new_urls  = [u for u in all_urls if u not in already]

    print(f"\n  📚 On site        : {len(all_links)} chapters")
    print(f"  ✅ Already saved  : {len(already)}")
    print(f"  🆕 New to fetch   : {len(new_urls)}")

    # 2. --check mode
    if check_only:
        if new_urls:
            print("\n  New chapters:")
            for u in new_urls:
                print(f"    • {u.split('/docs/')[-1]}")
            print("\n  Run  python download.py  to download them.")
        else:
            print("\n  ✨ You are fully up to date!")
        return

    # 3. Nothing to do
    if not new_urls and not force:
        print("\n  ✨ Already up to date! Use --force to re-download everything.\n")
        chapters = [
            (manifest["downloaded"][u]["title"], slugify(u), u)
            for u in all_urls if u in manifest["downloaded"]
        ]
        write_index(chapters, set(), manifest.get("last_sync", "—"))
        return

    # 4. Download
    to_fetch = all_links if force else [(t, u) for t, u in all_links if u in new_urls]
    cache    = {}

    print(f"\n⬇️  Downloading {len(to_fetch)} chapter(s)...\n")
    for i, (_, url) in enumerate(to_fetch):
        label = url.split("/docs/")[-1]
        print(f"  [{i+1:>3}/{len(to_fetch)}] {label}")
        title, content = fetch_page(session, url)
        cache[url] = (title, content)
        manifest["downloaded"][url] = {
            "title":         title,
            "filename":      slugify(url),
            "downloaded_at": datetime.now().isoformat(),
        }
        time.sleep(DELAY)

    # 5. Build ordered chapter list
    chapters = [
        (manifest["downloaded"][u]["title"], slugify(u), u)
        for u in all_urls if u in manifest["downloaded"]
    ]

    # 6. Write HTML files with prev/next
    print("\n🔗 Writing files...")
    for i, (title, filename, url) in enumerate(chapters):
        prev = (chapters[i-1][0], chapters[i-1][1]) if i > 0 else None
        nxt  = (chapters[i+1][0], chapters[i+1][1]) if i < len(chapters)-1 else None

        if url in cache:
            content = cache[url][1]
        else:
            # Re-read existing file, strip outer wrapper to get raw content
            fp = os.path.join(OUTPUT_DIR, filename)
            if not os.path.exists(fp):
                continue
            with open(fp, encoding="utf-8") as f:
                soup = BeautifulSoup(f.read(), "html.parser")
            # Grab everything between top-nav and prev-next
            body = soup.find("body")
            parts, inside = [], False
            for tag in (body.children if body else []):
                cls = getattr(tag, "attrs", {}).get("class", [])
                if "top-nav" in cls:
                    inside = True; continue
                if "prev-next" in cls:
                    break
                if inside:
                    parts.append(str(tag))
            content = "".join(parts).strip() or str(body)

        write_chapter(title, filename, content, prev=prev, nxt=nxt)

    # 7. Save manifest & index
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    manifest["last_sync"] = now
    manifest["order"]     = all_urls
    save_manifest(manifest)
    write_index(chapters, set(cache.keys()), now)

    print(f"\n{'='*52}")
    print(f"  ✅ Done!  {len(chapters)} chapters total, {len(cache)} new this run")
    print(f"  📂 Folder : {OUTPUT_DIR}/")
    print(f"  🌐 Open   : {OUTPUT_DIR}/index.html")
    print(f"{'='*52}\n")
    print("  Run again anytime to pick up new chapters.\n")


if __name__ == "__main__":
    main()
