#!/usr/bin/env python3
"""Pull the account's posts from the official Instagram API into posts.json.

Needs IG_TOKEN: the system-user token from the Meta app "Nakamoto Profile Page"
(Instagram API, unified login; it does not expire). An Instagram-login token
(starts with "IG") also works. Run:  IG_TOKEN=... python3 update_instagram.py

- New posts are added at the top with a guessed series and a title taken from
  the caption's first line; they are marked "auto": true until you edit them.
- Your own edits in posts.json (series, titles, notes, "hide") are kept.
- Posts without a caption are skipped; posts deleted on Instagram are hidden.
- Reel covers for new reels are saved to covers/<code>.jpg.
- With --refresh-token the token's 60-day life is extended; the new token is
  written to the file named by IG_TOKEN_OUT (never printed).
"""
import io
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
API = "https://graph.instagram.com"
FIELDS = "id,caption,media_type,permalink,thumbnail_url,media_url,timestamp"


def get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()


FB_API = "https://graph.facebook.com/v21.0"
HANDLE = "yoshitsugu_nakamoto_phd_ortho"
IG_USER_ID = os.environ.get("IG_USER_ID") or "17841444197208379"  # @yoshitsugu_nakamoto_phd_ortho (public account id, not a secret)


def fb_ig_user_id(token):
    """Instagram account id for a Facebook-login / system-user token."""
    if IG_USER_ID:
        return IG_USER_ID
    q = urllib.parse.urlencode({"fields": "instagram_business_account{id,username}", "access_token": token})
    pages = json.loads(get(f"{FB_API}/me/accounts?{q}")).get("data", [])
    for p in pages:
        ig = p.get("instagram_business_account") or {}
        if ig.get("username") == HANDLE or len(pages) == 1:
            if ig.get("id"):
                return ig["id"]
    sys.exit("Could not find the Instagram account id. Set IG_USER_ID.")


def first_page_url(token):
    """Works with both token kinds: Instagram-login tokens and Facebook/system-user tokens."""
    q = urllib.parse.urlencode({"fields": FIELDS, "limit": 50, "access_token": token})
    if not token.startswith("IG"):
        return f"{FB_API}/{fb_ig_user_id(token)}/media?{q}"
    return f"{API}/me/media?{q}"


def fetch_all(token):
    url = first_page_url(token)
    items = []
    while url:
        page = json.loads(get(url))
        items += page.get("data", [])
        url = page.get("paging", {}).get("next")
    return items


def code_of(permalink):
    m = re.search(r"/(?:p|reel|tv)/([A-Za-z0-9_-]+)", permalink or "")
    return m.group(1) if m else None


def title_of(caption):
    for line in caption.splitlines():
        line = line.strip(" ・—-–|")
        if not line or line.startswith("@") or line.startswith("←") or line.startswith("#"):
            continue
        return line[:90] + ("…" if len(line) > 90 else "")
    return ""


def guess_series(caption):
    head = caption[:600]
    if re.search(r"Age at initial exam|初診時|Chief complaint|Diagnosis:|主訴", head):
        return "c"
    if re.search(r"\(\w[\w .&-]*\d{4}\)|\bRCT\b|randomi[sz]ed|meta-analys|systematic review|\btrial|\bstudy\b|論文", head, re.I):
        return "e"
    return "m"


def save_cover(url, path):
    raw = get(url)
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        w, h = im.size
        tw = min(w, int(h * 9 / 16))  # centre-crop to 9:16
        left = (w - tw) // 2
        im = im.crop((left, 0, left + tw, h)).resize((360, 640))
        im.save(path, "JPEG", quality=72)
    except ImportError:
        path.write_bytes(raw)


def refresh(token):
    url = f"{API}/refresh_access_token?" + urllib.parse.urlencode({"grant_type": "ig_refresh_token", "access_token": token})
    new = json.loads(get(url)).get("access_token")
    out = os.environ.get("IG_TOKEN_OUT")
    if new and out:
        Path(out).write_text(new)
    print("token refreshed")


def main():
    token = os.environ.get("IG_TOKEN")
    if not token:
        sys.exit("IG_TOKEN is not set")
    if "--refresh-token" in sys.argv and token.startswith("IG"):  # system-user tokens never expire
        refresh(token)

    path = HERE / "posts.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    posts = data["posts"]
    by_code = {p["code"]: p for p in posts}
    items = fetch_all(token)
    live = set()
    new_posts = []
    for it in items:
        code = code_of(it.get("permalink"))
        if not code:
            continue
        live.add(code)
        date = (it.get("timestamp") or "")[:10] or None
        caption = it.get("caption") or ""
        if code in by_code:
            p = by_code[code]
            p["date"] = p.get("date") or date
            continue
        if not caption.strip():
            continue
        kind = "reel" if it.get("media_type") == "VIDEO" or "/reel/" in it.get("permalink", "") else "photo"
        p = {"code": code, "kind": kind, "series": guess_series(caption), "date": date,
             "title_en": title_of(caption), "title_ja": "", "note_en": "", "note_ja": "", "auto": True}
        if kind == "reel":
            cover = HERE / "covers" / f"{code}.jpg"
            src = it.get("thumbnail_url") or it.get("media_url")
            if src and not cover.exists():
                cover.parent.mkdir(exist_ok=True)
                save_cover(src, cover)
        new_posts.append(p)

    known = [p for p in posts if not p.get("hide")]
    if known and sum(p["code"] in live for p in known) < len(known) / 2:
        sys.exit("Most known posts are missing from the API answer (wrong account or partial fetch?). Nothing changed.")
    for p in posts:  # hide posts that were deleted on Instagram
        if p["code"] not in live and not p.get("hide"):
            p["hide"] = True
            p["hidden_reason"] = "not on Instagram any more"
    posts = new_posts + posts
    if all(p.get("date") for p in posts):
        posts.sort(key=lambda p: p["date"], reverse=True)
    data["posts"] = posts
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(items)} on Instagram, {len(new_posts)} new")


if __name__ == "__main__":
    main()
