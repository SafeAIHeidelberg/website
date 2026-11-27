"""Screenshot the local copy with all external requests blocked, diff against originals."""
import asyncio, sys
from PIL import Image, ImageChops
from playwright.async_api import async_playwright

SNAP, OUTDIR, BASE = sys.argv[1], sys.argv[2], sys.argv[3]
PAGES = {"index": "", "past-events": "past-events/", "get-involved": "get-involved/"}
blocked = set()

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        for vpn, vp in (("desktop", {"width": 1440, "height": 900}), ("mobile", {"width": 390, "height": 844})):
            ctx = await b.new_context(viewport=vp)
            async def route(r):
                if r.request.url.startswith("http://localhost"):
                    await r.continue_()
                else:
                    blocked.add(r.request.url[:100]); await r.abort()
            await ctx.route("**/*", route)
            page = await ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            for k, rel in PAGES.items():
                await page.goto(BASE + rel, wait_until="networkidle")
                await page.wait_for_timeout(500)
                out = f"{OUTDIR}/{k}-{vpn}.png"
                await page.screenshot(path=out, full_page=True)
                a = Image.open(f"{SNAP}/shots/{k}-{vpn}.png").convert("RGB")
                c = Image.open(out).convert("RGB")
                h = min(a.height, c.height)
                diff = ImageChops.difference(a.crop((0, 0, a.width, h)), c.crop((0, 0, c.width, h)))
                px = sum(1 for v in diff.convert("L").getdata() if v > 40)
                print(f"{k:13s} {vpn:7s} orig {a.size} copy {c.size} changed-pixels {px/(a.width*h):.2%}")
            print("js errors:", errs)
            await ctx.close()
        await b.close()
    print("blocked external requests:", sorted(blocked))

asyncio.run(main())
