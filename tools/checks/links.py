"""Link check for the built site.

    python tools/checks/links.py            internal links only (every href/src in _site resolves,
                                             and every #fragment exists on its page)
    python tools/checks/links.py --external also fetch every outside URL (run in GitHub Actions,
                                             which can reach the web; see .github/workflows/link-check.yml)
"""
import concurrent.futures as cf
import html
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

SITE = Path(__file__).resolve().parents[2] / "_site"
OWN = "https://learn.creativemodecounseling.com/"
SKIP = ("mailto:", "tel:", "javascript:", "data:")
ATTR = re.compile(r'\b(?:href|src|srcset)="([^"]+)"')
IDS = re.compile(r'\bid="([^"]+)"')

pages = {p.relative_to(SITE).as_posix(): p.read_text(encoding="utf-8") for p in SITE.rglob("*.html")}
ids = {rel: set(IDS.findall(t)) for rel, t in pages.items()}
broken, external = [], defaultdict(set)

for rel, text in pages.items():
    base = OWN + rel
    for raw in ATTR.findall(text):
        for ref in ([u.strip().split(" ")[0] for u in raw.split(",")] if " " in raw and raw.count(",") else [raw]):
            ref = html.unescape(ref)
            if not ref or ref.startswith(SKIP) or rel == "404.html":
                continue
            url = urljoin(base, ref)
            parts = urlsplit(url)
            if not url.startswith(OWN):
                if parts.scheme in ("http", "https"):
                    external[url.split("#")[0]].add(rel)
                continue
            path = unquote(parts.path[len("/"):]) or "index.html"
            if path.endswith("/"):
                path += "index.html"
            target = SITE / path
            if not target.exists():
                broken.append((rel, ref, "missing file"))
                continue
            if parts.fragment and path.endswith(".html"):
                frag = parts.fragment
                if frag.startswith("t=") or frag.startswith("s") and frag[1:].isdigit() and f"s{frag[1:]}" in ids.get(path, set()):
                    continue
                if frag not in ids.get(path, set()):
                    broken.append((rel, ref, "missing #" + frag))

print(f"Internal: {len(pages)} pages checked, {len(broken)} broken")
for b in broken:
    print("  BROKEN", *b)

if "--external" in sys.argv:
    def fetch(url):
        if url.startswith("https://doi.org/"):
            # Publishers block automated requests, so ask the DOI registry whether the DOI exists.
            doi = url[len("https://doi.org/"):]
            try:
                api = "https://doi.org/api/handles/" + urllib.parse.quote(unquote(doi), safe="/")
                with urllib.request.urlopen(api, timeout=25) as r:
                    code = __import__("json").load(r).get("responseCode")
                return url, 200 if code == 1 else 404, ""
            except urllib.error.HTTPError as e:
                return url, 404 if e.code == 404 else e.code, ""
            except Exception as e:  # noqa: BLE001
                return url, type(e).__name__, ""
        hdr = {"User-Agent": "Mozilla/5.0 (link check for learn.creativemodecounseling.com)", "Accept": "text/html,*/*"}
        for method in ("HEAD", "GET"):
            try:
                req = urllib.request.Request(url, headers=hdr, method=method)
                with urllib.request.urlopen(req, timeout=25) as r:
                    return url, r.status, r.geturl()
            except urllib.error.HTTPError as e:
                if method == "GET" or e.code not in (403, 405, 429, 400, 404):
                    return url, e.code, ""
            except Exception as e:  # noqa: BLE001
                if method == "GET":
                    return url, type(e).__name__, ""
        return url, "?", ""
    with cf.ThreadPoolExecutor(16) as ex:
        results = list(ex.map(fetch, sorted(external)))
    bad = [(u, s, f) for u, s, f in results if not (isinstance(s, int) and s < 400)]
    print(f"External: {len(results)} URLs checked, {len(bad)} not OK")
    for u, s, f in sorted(bad, key=lambda x: str(x[1])):
        print(f"  {s}\t{u}\t(on {sorted(external[u])[0]}{' +' + str(len(external[u]) - 1) if len(external[u]) > 1 else ''})")
sys.exit(1 if broken else 0)
