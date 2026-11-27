"""Turn rendered Squarespace snapshots into a script-free static copy.
usage: clean.py SNAPDIR OUTDIR URLPREFIX   (e.g. /drafts/squarespace)"""
import hashlib, io, json, os, re, sys, urllib.request
from urllib.parse import urljoin, urlsplit
from bs4 import BeautifulSoup
from PIL import Image

SNAP, OUT, PREFIX = sys.argv[1], sys.argv[2], sys.argv[3].rstrip("/")
ORIGIN = "https://saxophone-porpoise-7mfl.squarespace.com/"
PAGES = {"index": "", "past-events": "past-events/", "get-involved": "get-involved/"}
manifest = json.load(open(f"{SNAP}/manifest.json"))
for d in ("css", "fonts", "img"):
    os.makedirs(f"{OUT}/{d}", exist_ok=True)
cache = {}
report = {"downloaded": 0, "failed": []}

def norm(u):
    u = u.strip().strip("'\"")
    if u.startswith("//"):
        u = "https:" + u
    return u

def fetch(url, accept="*/*"):
    if url in manifest and accept == "*/*":
        return open(f"{SNAP}/res/{manifest[url]['file']}", "rb").read()
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": accept})
    report["downloaded"] += 1
    return urllib.request.urlopen(req, timeout=40).read()

def short(url, ext):
    base = os.path.basename(urlsplit(url).path) or "file"
    base = re.sub(r"[^A-Za-z0-9._-]", "-", os.path.splitext(base)[0])[:40]
    return f"{base}-{hashlib.sha1(url.encode()).hexdigest()[:8]}{ext}"

def local_image(url):
    """Download a Squarespace image once (by path, ignoring size query), as web-sized WebP."""
    url = norm(url)
    key = url.split("?")[0]
    if key in cache:
        return cache[key]
    try:
        data = fetch(key + "?format=2500w", accept="image/webp,image/*")
        im = Image.open(io.BytesIO(data))
        im.load()
        if im.width > 2000:
            im.thumbnail((2000, 4000))
        name = short(key, ".webp")
        im.save(f"{OUT}/img/{name}", "WEBP", quality=75, method=6)
        cache[key] = f"{PREFIX}/img/{name}"
    except Exception as e:
        report["failed"].append((key, str(e)))
        cache[key] = key
    return cache[key]

def local_font(url):
    url = norm(url)
    if url in cache:
        return cache[url]
    try:
        ext = os.path.splitext(urlsplit(url).path)[1] or ".woff2"
        name = short(url.rsplit("/", 2)[-2] + "/" + os.path.basename(urlsplit(url).path), ext)
        open(f"{OUT}/fonts/{name}", "wb").write(fetch(url))
        cache[url] = f"{PREFIX}/fonts/{name}"
    except Exception as e:
        report["failed"].append((url, str(e)))
        cache[url] = url
    return cache[url]

def rewrite_css(css, base_url):
    def repl(m):
        raw = m.group(1).strip().strip("'\"")
        if raw.startswith(("data:", "#")) or not raw:
            return m.group(0)
        u = urljoin(base_url, norm(raw))
        if re.search(r"\.(woff2?|ttf|otf|eot)(\?|$)", u) or "/fonts/" in u:
            return f"url('{local_font(u)}')"
        if "squarespace-cdn.com/content" in u:
            return f"url('{local_image(u)}')"
        return m.group(0)
    css = re.sub(r"url\(([^)]*)\)", repl, css)
    css = re.sub(r"/\*# sourceMappingURL=[^*]*\*/", "", css)
    return css

def local_css(url):
    url = norm(url)
    if url in cache:
        return cache[url]
    css = fetch(url).decode("utf-8", "replace")
    name = short(url, ".css")
    open(f"{OUT}/css/{name}", "w").write(rewrite_css(css, url))
    cache[url] = f"{PREFIX}/css/{name}"
    return cache[url]

PAGE_LINKS = {"/aisafety": f"{PREFIX}/", "/aisafety/past-events": f"{PREFIX}/past-events/",
              "/aisafety/get-involved": f"{PREFIX}/get-involved/"}

WAVE_JS = """
// Minimal replacement for Squarespace's section-divider script: the wave paths are stored
// relative to the section's height, so rescale their y-values to the current section size.
(function () {
  var paths = Array.prototype.slice.call(document.querySelectorAll('.section-divider-clip, .section-divider-stroke'));
  paths.forEach(function (p) { p.dataset.orig = p.getAttribute('d'); });
  function scale(d, k) {
    return d.replace(/([MLCSmlcs])([^MLCSmlcsZz]*)/g, function (_, cmd, args) {
      var n = args.trim().split(/[\s,]+/).filter(Boolean).map(Number);
      for (var i = 1; i < n.length; i += 2) {
        if (cmd === cmd.toUpperCase()) { if (n[i] > 0 && n[i] <= 1) n[i] = 1 - (1 - n[i]) * k; }
        else n[i] = n[i] * k;
      }
      return cmd + n.join(',') + ' ';
    });
  }
  function update() {
    paths.forEach(function (p) {
      var sec = p.closest('section'), blk = sec && sec.querySelector('.section-divider-block');
      if (!sec || !blk) return;
      var first = /M\s*-?[\d.]+\s*,\s*([\d.]+)\s*L\s*-?[\d.]+\s*,\s*([\d.]+)\s*c/.exec(p.dataset.orig);
      if (!first) return;
      var oldD = 1 - parseFloat(first[1]);
      var box = sec.querySelector('.section-divider-svg-stroke') || sec;
      var newD = blk.getBoundingClientRect().height / box.getBoundingClientRect().height;
      if (oldD > 0 && newD > 0) p.setAttribute('d', scale(p.dataset.orig, newD / oldD));
    });
  }
  update();
  window.addEventListener('resize', update);
  if (window.ResizeObserver) new ResizeObserver(update).observe(document.body);
})();
"""

ACCORDION_JS = """
// Minimal replacement for Squarespace's accordion script.
document.querySelectorAll('.accordion-item__click-target').forEach(function (btn) {
  btn.addEventListener('click', function () {
    var item = btn.closest('.accordion-item');
    var open = item.getAttribute('data-is-open') !== 'true';
    // like the original: only one item open at a time
    item.parentNode.querySelectorAll('.accordion-item__click-target').forEach(function (b) { setState(b, false); });
    setState(btn, open);
  });
});
function setState(btn, open) {
  var item = btn.closest('.accordion-item');
  var drop = document.getElementById(btn.getAttribute('aria-controls'));
  item.setAttribute('data-is-open', open);
  btn.setAttribute('aria-expanded', open);
  drop.classList.toggle('accordion-item__dropdown--open', open);
  drop.style.height = open ? 'auto' : '';
}
"""

for key, rel in PAGES.items():
    soup = BeautifulSoup(open(f"{SNAP}/{key}.html").read(), "html.parser")
    # 1. scripts, noscript, iframes from trackers
    for t in soup.find_all(["script", "noscript"]):
        t.decompose()
    # 2. head links
    for l in soup.find_all("link"):
        rels = l.get("rel") or []
        href = l.get("href", "")
        if "stylesheet" in rels:
            l["href"] = local_css(href)
            for a in ("crossorigin", "referrerpolicy"):
                l.attrs.pop(a, None)
        elif "icon" in rels and href:
            l["href"] = local_image(href)
        else:
            l.decompose()
    for m in soup.find_all("meta"):
        if m.get("property", "").startswith(("og:", "twitter:")) or m.get("name", "").startswith(("twitter:",)) \
                or m.get("itemprop") or m.get("name") in ("robots",):
            m.decompose()
    robots = soup.new_tag("meta", attrs={"name": "robots", "content": "noindex, nofollow"})
    soup.head.insert(0, robots)
    # 3. inline <style> blocks
    for st in soup.find_all("style"):
        if st.string:
            st.string = rewrite_css(st.string, ORIGIN)
    # 4. inline style attributes with url()
    for el in soup.find_all(style=re.compile(r"url\(")):
        el["style"] = rewrite_css(el["style"], ORIGIN)
    # 5. images
    for img in soup.find_all("img"):
        src = img.get("data-src") or img.get("src") or img.get("data-image")
        if src:
            img["src"] = local_image(src)
        for a in ("srcset", "sizes", "data-src", "data-image", "data-load", "data-image-dimensions",
                  "data-image-focal-point", "data-image-id", "data-parent-ratio", "elementtiming"):
            img.attrs.pop(a, None)
    for src in soup.find_all("source"):
        src.decompose()
    # 6. links: cart out, internal page links rewritten
    for a in soup.find_all("a", href=True):
        h = a["href"]
        if h.startswith("/cart"):
            a.decompose()
            continue
        path = h.split("?")[0].split("#")[0].rstrip("/")
        if path in PAGE_LINKS:
            a["href"] = PAGE_LINKS[path]
        elif h.startswith("mailto:"):
            a["href"] = h.rstrip("?")
    # 7. inline event handlers and data-* attributes pointing at Squarespace
    for el in soup.find_all(True):
        for attr in list(el.attrs):
            v = el.attrs[attr]
            v = " ".join(v) if isinstance(v, list) else str(v)
            if attr.lower().startswith("on") or (attr.startswith("data-") and re.search(r"squarespace|sqspcdn", v)):
                del el.attrs[attr]
    # 7b. rectangle shapes: Squarespace's JS draws a fixed-size path; use a scalable rect instead
    for cont in soup.select('[data-shape-name="rectangle"]'):
        r = cont.get("data-border-top-left-radius", "0")
        for path in cont.select("svg.sqs-shape path"):
            rect = soup.new_tag("rect", attrs={"x": "0", "y": "0", "width": "100%", "height": "100%", "rx": r, "ry": r})
            path.replace_with(rect)
    # 8. tiny accordion script, only where needed
    js = ""
    if soup.select(".accordion-item__click-target"):
        js += ACCORDION_JS
    if soup.select(".section-divider-clip"):
        js += WAVE_JS
    if js:
        s = soup.new_tag("script")
        s.string = js
        soup.body.append(s)
    # 9. note what this is
    soup.html.insert(0, soup.new_string(
        " Static snapshot of the old Squarespace page (Nov 2026); Squarespace scripts, tracking and cart removed. ",
        __import__("bs4").Comment))
    os.makedirs(f"{OUT}/{rel}", exist_ok=True)
    open(f"{OUT}/{rel}index.html", "w").write(str(soup))

leftover = {}
for root, _, files in os.walk(OUT):
    for f in files:
        if f.endswith((".html", ".css")):
            txt = open(os.path.join(root, f), errors="ignore").read()
            hits = re.findall(r"https?:?//[a-z0-9.-]*(?:squarespace|sqspcdn)[a-z0-9.-]*", txt)
            if hits:
                leftover[os.path.relpath(os.path.join(root, f), OUT)] = sorted(set(hits))
report["leftover_squarespace_refs"] = leftover
print(json.dumps(report, indent=1))
