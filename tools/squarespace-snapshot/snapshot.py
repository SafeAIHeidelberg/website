"""Render Squarespace pages in headless Chrome, save final DOM, all fetched
resources (keyed by URL), and reference screenshots."""
import asyncio, hashlib, json, os, sys
from playwright.async_api import async_playwright

BASE = "https://saxophone-porpoise-7mfl.squarespace.com/"
PAGES = {"index": "aisafety", "past-events": "aisafety/past-events", "get-involved": "aisafety/get-involved"}
OUT = sys.argv[1]
os.makedirs(f"{OUT}/res", exist_ok=True)
os.makedirs(f"{OUT}/shots", exist_ok=True)
manifest = {}

async def save_response(resp):
    try:
        rtype = resp.request.resource_type
        if rtype not in ("stylesheet", "font", "image"):
            return
        if resp.status != 200 or resp.url in manifest:
            return
        body = await resp.body()
        name = hashlib.sha1(resp.url.encode()).hexdigest()[:16]
        with open(f"{OUT}/res/{name}", "wb") as f:
            f.write(body)
        manifest[resp.url] = {"file": name, "type": rtype,
                              "ctype": resp.headers.get("content-type", "")}
    except Exception as e:
        print("resp err", resp.url[:80], e)

async def autoscroll(page):
    h = await page.evaluate("document.body.scrollHeight")
    y = 0
    while y < h:
        y += 400
        await page.evaluate(f"window.scrollTo(0,{y})")
        await page.wait_for_timeout(150)
        h = await page.evaluate("document.body.scrollHeight")
    await page.evaluate("window.scrollTo(0,0)")
    await page.wait_for_timeout(800)

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        for vp_name, vp in (("desktop", {"width": 1440, "height": 900}), ("mobile", {"width": 390, "height": 844})):
            ctx = await browser.new_context(viewport=vp, ignore_https_errors=True)
            page = await ctx.new_page()
            page.on("response", lambda r: asyncio.ensure_future(save_response(r)))
            for key, path in PAGES.items():
                await page.goto(BASE + path, wait_until="networkidle", timeout=90000)
                await autoscroll(page)
                await page.wait_for_load_state("networkidle")
                await page.screenshot(path=f"{OUT}/shots/{key}-{vp_name}.png", full_page=True)
                if vp_name == "desktop":
                    html = await page.content()
                    adopted = await page.evaluate("""() => document.adoptedStyleSheets.length""")
                    print(key, "html", len(html), "adoptedSheets", adopted)
                    with open(f"{OUT}/{key}.html", "w") as f:
                        f.write(html)
            await ctx.close()
        await asyncio.sleep(2)
        await browser.close()
    with open(f"{OUT}/manifest.json", "w") as f:
        json.dump(manifest, f, indent=1)
    print("resources", len(manifest))

asyncio.run(main())
