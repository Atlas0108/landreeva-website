#!/usr/bin/env python3
"""Build ../docs (what gets hosted) from ../site (the copy of the original site).

Links become relative, so docs/ works at a domain root or in a subfolder. Set SITE_URL to the
public address before building; it is used for social images and the 404 page. For example:
    SITE_URL=https://atlas0108.github.io/landreeva-website python3 tools/build.py
"""
import os, re, shutil
from urllib.parse import urlparse

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC, OUT = os.path.join(ROOT, "site"), os.path.join(ROOT, "docs")
URL = os.environ.get("SITE_URL", "https://www.landreeva.com").rstrip("/")


def page(text, prefix):
    text = text.replace("https://www.landreeva.com/assets/", "@@SOCIAL@@")
    text = text.replace("/assets/", prefix + "assets/").replace("@@SOCIAL@@", URL + "/assets/")

    def link(m):
        path = m[2].strip("/")
        return m[1] + prefix + (path + "/" if path else "") + '"'

    return re.sub(r'(<a\b[^>]*?href=")/([^"#?]*)"', link, text)


def contact_form(text):
    """Send the form through form.js instead of Webflow, which only accepts it on its own hosting."""
    def swap(old, new):
        nonlocal text
        assert text.count(old) == 1, old
        text = text.replace(old, new)

    swap(' data-turnstile-sitekey="0x4AAAAAAAQTptj2So4dx43e"', "")
    swap("</form>", '<input type="text" name="_honey" tabindex="-1" autocomplete="off" aria-hidden="true" style="display:none"/></form>')
    swap('class="success-message w-form-done"', 'class="success-message w-form-done" role="status" tabindex="-1"')
    swap('class="error-message w-form-fail"', 'class="error-message w-form-fail" role="alert" tabindex="-1"')
    swap("Oops! Something went wrong while submitting the form.",
         'Your message was not sent. Please email <a href="mailto:hello@landreeva.com" style="color:inherit">hello@landreeva.com</a> instead.')
    swap("</body>", '<script src="/assets/js/form.js"></script></body>')
    return text


shutil.rmtree(OUT, ignore_errors=True)
shutil.copytree(SRC, OUT)
shutil.copy(os.path.join(ROOT, "tools", "form.js"), os.path.join(OUT, "assets", "js"))
open(os.path.join(OUT, ".nojekyll"), "w").close()
if not urlparse(URL).netloc.endswith("github.io"):  # tells GitHub Pages the custom domain
    with open(os.path.join(OUT, "CNAME"), "w") as f:
        f.write(urlparse(URL).netloc + "\n")
for folder, _, files in os.walk(OUT):
    for f in files:
        dest = os.path.join(folder, f)
        rel = os.path.relpath(dest, OUT)
        if not f.endswith((".html", ".css")):
            continue
        text = open(dest, encoding="utf-8").read()
        if f.endswith(".css"):
            text = text.replace("/assets/", "../")
        elif rel == "404.html":  # served at any depth, so it needs absolute paths
            text = page(text, urlparse(URL).path + "/")
        else:
            if rel == os.path.join("contact", "index.html"):
                text = contact_form(text)
            text = page(text, "../" * rel.count(os.sep) or "./")
        open(dest, "w", encoding="utf-8").write(text)
print("built", OUT, "for", URL)
