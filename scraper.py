#!/usr/bin/env python3
"""Collect Verge review scores (name, year, score, pros, cons, link) into data/reviews.json.

Polite by design: one request at a time, a delay between requests, an honest
user agent, and a local cache so reruns only fetch new reviews.
Usage: python3 scraper.py [--since-year 2018] [--limit N]
"""
import argparse, html, json, re, sys, time, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).parent
CACHE = ROOT / "data" / "cache"
OUT = ROOT / "data" / "reviews.json"
UA = "verge-higher-lower-personal-project (hobby game; contact via GitHub mranthropology)"
DELAY = 0.8

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def next_data(page):
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
    return json.loads(m.group(1)) if m else None

def li_list(fragment):
    if not fragment:
        return []
    items = re.findall(r"<li[^>]*>(.*?)</li>", fragment, re.S)
    if not items:  # legacy reviews: plain text, one item per line/paragraph
        items = re.split(r"<br\s*/?>|</p>|\n", fragment)
    return [html.unescape(re.sub(r"<[^>]+>", "", i)).strip() for i in items if i.strip()]

def walk(o, fn):
    if isinstance(o, dict):
        fn(o)
        for v in o.values():
            walk(v, fn)
    elif isinstance(o, list):
        for v in o:
            walk(v, fn)

def parse_review(url, page):
    d = next_data(page)
    if not d:
        return []
    post = {}
    def find_post(o):
        if o.get("__typename") == "PostResourceType" and o.get("publishedAt") and not post:
            post.update(o)
    walk(d, find_post)
    year = int(post["publishedAt"][:4]) if post.get("publishedAt") else None
    products = []
    def find_prod(o):
        if o.get("__typename") == "ProductBlockProductType" and o.get("showScores") and o.get("score"):
            products.append({
                "name": o.get("title"),
                "year": year,
                "score": o["score"],
                "pros": li_list((o.get("pros") or {}).get("html")),
                "cons": li_list((o.get("cons") or {}).get("html")),
                "url": url,
            })
    walk(d, find_prod)
    def find_legacy(o):
        if o.get("__typename") == "LegacyProductBlockType":
            p = o.get("legacyProduct") or {}
            if p.get("score") and p.get("title"):
                products.append({
                    "name": p["title"],
                    "year": year,
                    "score": p["score"],
                    "pros": li_list((p.get("pros") or {}).get("html")),
                    "cons": li_list((p.get("cons") or {}).get("html")),
                    "url": url,
                })
    walk(d, find_legacy)
    return products

def review_urls(since_year):
    index = get("https://www.theverge.com/sitemaps")
    months = re.findall(r"https://www\.theverge\.com/sitemaps/entries/(\d{4})/(\d+)", index)
    urls = []
    for y, m in months:
        if int(y) < since_year:
            continue
        time.sleep(DELAY)
        sm = get(f"https://www.theverge.com/sitemaps/entries/{y}/{m}")
        urls += [u for u in re.findall(r"<loc>([^<]+)</loc>", sm) if re.search(r"-review/?$", u)]
        print(f"sitemap {y}/{m}: {len(urls)} review urls so far", flush=True)
    return list(dict.fromkeys(urls))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since-year", type=int, default=2018)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    urls = review_urls(a.since_year)
    if a.limit:
        urls = urls[: a.limit]
    results = []
    for i, url in enumerate(urls, 1):
        cf = CACHE / (re.sub(r"\W+", "_", url) + ".json")
        if cf.exists():
            results += json.loads(cf.read_text())
            continue
        time.sleep(DELAY)
        try:
            prods = parse_review(url, get(url))
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                print("blocked/rate-limited, stopping:", e.code); break
            prods = []
        except Exception as e:
            print("skip", url, e); continue
        cf.write_text(json.dumps(prods))
        results += prods
        print(f"[{i}/{len(urls)}] {len(prods)} scored  {url}", flush=True)
    seen, out = set(), []
    for r in results:
        k = (r["name"], r["url"])
        if k not in seen and r["name"] and r["year"]:
            seen.add(k); out.append(r)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(f"wrote {len(out)} products to {OUT}")

if __name__ == "__main__":
    main()
