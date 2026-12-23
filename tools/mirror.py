#!/usr/bin/env python3
"""Mirror the published landreeva.com Webflow site into ../site (no Webflow CDN needed).

Re-running fetches the live site again and overwrites site/. It stops without writing if the
live site is down. Run build.py afterwards to regenerate docs/.
"""
import concurrent.futures as cf, hashlib, html, os, re, sys, urllib.error, urllib.request
from urllib.parse import unquote, urljoin, urlparse

BASE = "https://www.landreeva.com"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
ASSET = re.compile(r"https://(?:cdn\.prod\.website-files\.com|d3e54v103j8qbb\.cloudfront\.net)/[^\s\"'<>&\\]+")
FOLDERS = {".css": "css", ".js": "js", ".woff2": "fonts", ".woff": "fonts", ".ttf": "fonts", ".otf": "fonts"}


def get(url, ok=(200,)):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code in ok:
            return e.read()
        raise


def crawl():
    pages, queue = {}, ["/", "/404"]
    while queue:
        path = queue.pop(0)
        if path in pages:
            continue
        pages[path] = get(BASE + path, ok=(200, 404) if path == "/404" else (200,)).decode("utf-8")
        for href in re.findall(r'<a\b[^>]*?href="([^"]*)"', pages[path]):
            u = urlparse(urljoin(BASE + path, html.unescape(href)))
            if u.netloc in ("www.landreeva.com", "landreeva.com"):
                queue.append(u.path.rstrip("/") or "/")
    return pages


def clean(url):
    url = url.rstrip(",;")
    while url.endswith(")") and url.count(")") > url.count("("):
        url = url[:-1]
    return url


def local(url):
    """Remote asset URL -> root-relative local path with a plain ASCII name."""
    name = unquote(os.path.basename(urlparse(url).path))
    stem, ext = os.path.splitext(name)
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip("-")
    if safe != stem:  # keep renamed files unique
        safe += "-" + hashlib.md5(url.encode()).hexdigest()[:6]
    return f"/assets/{FOLDERS.get(ext.lower(), 'images')}/{safe}{ext}"


def assets_in(text):
    return {u for u in map(clean, ASSET.findall(text)) if len(urlparse(u).path) > 1}


def rewrite(text, urls):
    for u in sorted(urls, key=len, reverse=True):
        text = text.replace(u, local(u))
    return text


def write(path, data):
    dest = os.path.join(OUT, path.lstrip("/"))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "wb") as f:
        f.write(data)


def main():
    pages = crawl()
    todo, done, failed = set().union(*map(assets_in, pages.values())), {}, []
    while todo:
        with cf.ThreadPoolExecutor(8) as ex:
            jobs = {ex.submit(get, u): u for u in todo}
            for j in cf.as_completed(jobs):
                try:
                    done[jobs[j]] = j.result()
                except Exception as e:
                    failed.append((jobs[j], e))
        found = set()
        for u in todo & done.keys():
            if urlparse(u).path.endswith((".css", ".js")):
                found |= assets_in(done[u].decode("utf-8"))
        todo = found - done.keys() - {u for u, _ in failed}

    for u, data in done.items():
        if urlparse(u).path.endswith((".css", ".js")):
            text = data.decode("utf-8")
            data = rewrite(text, assets_in(text) & done.keys())
            data = data.encode("utf-8")
        write(local(u), data)

    for path, text in pages.items():
        text = rewrite(text, assets_in(text) & done.keys())
        text = re.sub(r'<link href="https://cdn\.prod\.website-files\.com"[^>]*>', "", text)
        # Hashes no longer apply to edited files; scripts and styles are same-origin now.
        text = re.sub(r'(<(?:script|link)\b[^>]*?)\s+integrity="[^"]*"', r"\1", text)
        text = re.sub(r'(<(?:script|link)\b[^>]*?)\s+crossorigin="[^"]*"', r"\1", text)
        # Social cards need absolute image URLs.
        text = re.sub(r'(<meta content=")(/assets/)', rf"\g<1>{BASE}\2", text)
        name = {"/": "index.html", "/404": "404.html"}.get(path, path + "/index.html")
        write(name, text.encode("utf-8"))

    print(f"{len(pages)} pages, {len(done)} assets, {sum(map(len, done.values())) / 1e6:.1f} MB")
    for u, e in failed:
        print("FAILED", u, e)
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
