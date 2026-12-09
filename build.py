#!/usr/bin/env python3
"""Build index.html from template.html and posts.json.

Run:  python3 build.py
Set SITE_URL (e.g. https://example.github.io/profile/) to also write the
canonical link, robots.txt and sitemap.xml that Google uses.
"""
import datetime
import html
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
IG = "https://www.instagram.com/"
NAMES = {"all": ("ALL", "すべて", "All"), "c": ("CASES", "症例", "Cases"),
         "m": ("MECHANICS", "メカニクス", "Mechanics"), "e": ("EVIDENCE", "エビデンス", "Evidence")}


def esc(s):
    return html.escape(s or "", quote=True)


def both(ja, en):
    """Text in both languages; the page shows one."""
    if not ja or ja == en:
        return esc(en)
    return f'<span class="ja">{esc(ja)}</span><span class="en">{esc(en)}</span>'


def reel_tile(p):
    cover = f"covers/{p['code']}.jpg"
    img = f'<img loading="lazy" src="{cover}" alt="">' if (HERE / cover).exists() else ""
    return (f'<a class="reel" data-s="{p["series"]}" href="{IG}reel/{esc(p["code"])}/">'
            f'<span class="cv">{img}<span class="k din">{NAMES[p["series"]][0]}</span></span>'
            f'<b>{both(p.get("title_ja"), p["title_en"])}</b></a>')


def photo_row(p):
    d = p.get("date") or ""
    shown = d[5:].replace("-", ".") if len(d) >= 10 else ""
    note = both(p.get("note_ja"), p.get("note_en")) if (p.get("note_en") or p.get("note_ja")) else ""
    return (f'<li data-s="{p["series"]}"><a href="{IG}p/{esc(p["code"])}/">'
            f'<time class="din" datetime="{esc(d)}">{shown}</time>'
            f'<span><b>{both(p.get("title_ja"), p["title_en"])}</b>{f"<i>{note}</i>" if note else ""}</span></a></li>')


def brackets():
    out = []
    for i in range(1, 10):
        t = i / 10
        u = 1 - t
        x = u**3 * 40 + 3 * u * u * t * 70 + 3 * u * t * t * 330 + t**3 * 360
        y = u**3 * 300 + 3 * u * u * t * 120 + 3 * u * t * t * 120 + t**3 * 300
        out.append(f'<rect x="{x-7:.1f}" y="{y-7:.1f}" width="14" height="14" rx="3" '
                   f'fill="rgb(14,45,34)" stroke="rgb(230,190,110)" stroke-width="2"/>')
    return "".join(out)


def main():
    data = json.loads((HERE / "posts.json").read_text(encoding="utf-8"))
    posts = [p for p in data["posts"] if not p.get("hide")]
    reels = [p for p in posts if p["kind"] == "reel"]
    photos = [p for p in posts if p["kind"] == "photo"]

    def count(k):
        return len(posts) if k == "all" else sum(p["series"] == k for p in posts)

    chips = "".join(
        f'<button class="chip din" data-k="{k}" aria-pressed="{str(k == "all").lower()}">{n[0]}'
        f'<small><span class="ja">{n[1]}</span><span class="en">{n[2]}</span> {count(k)}</small></button>'
        for k, n in NAMES.items())

    site = os.environ.get("SITE_URL", "").strip() or "https://yoshitsugunakamoto.github.io/"
    if site and not site.endswith("/"):
        site += "/"
    today = datetime.date.today().isoformat()
    out = (HERE / "template.html").read_text(encoding="utf-8")
    for key, val in {
        "{{LATEST}}": "".join(reel_tile(p) for p in reels[:3]),
        "{{SHELF}}": "".join(reel_tile(p) for p in reels),
        "{{PHOTOS}}": "".join(photo_row(p) for p in photos),
        "{{CHIPS}}": chips,
        "{{BRACKETS}}": brackets(),
        "{{UPDATED}}": today,
        "{{SITE_URL}}": site,
        "{{CANONICAL}}": f'<link rel="canonical" href="{site}">' if site else "",
    }.items():
        out = out.replace(key, val)
    (HERE / "index.html").write_text(out, encoding="utf-8")

    if site:
        (HERE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {site}sitemap.xml\n", encoding="utf-8")
        (HERE / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            f"<url><loc>{site}</loc><lastmod>{today}</lastmod></url>"
            f"<url><loc>{site}app/</loc><lastmod>{today}</lastmod></url></urlset>\n", encoding="utf-8")
    print(f"index.html: {len(reels)} reels, {len(photos)} photo posts")


if __name__ == "__main__":
    main()
