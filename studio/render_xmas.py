"""Render RAFA Christmas poster, logo and app icon from xmas.html.
Usage: python3 render_xmas.py batch.json out_dir  (batch: {"items":[{id, mode: poster|logo|icon, format, kicker, headline, sub, note}]})"""
import json, pathlib, sys
from PIL import Image
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent
def main(bp, od):
    items = json.loads(pathlib.Path(bp).read_text())["items"]
    out = pathlib.Path(od); out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        for it in items:
            mode = it.get("mode", "poster")
            vw, vh = {"logo": (600, 500), "icon": (1024, 1024)}.get(mode, (1080, 1920 if it.get("format") == "story" else 1350))
            pg = b.new_page(viewport={"width": vw, "height": vh}, device_scale_factor=it.get("scale", 1))
            pg.route("http*://**", lambda r: r.abort())
            pg.goto((HERE / "xmas.html").as_uri(), wait_until="load")
            pg.evaluate("s => window.render(s)", it)
            pg.wait_for_function("[...document.images].every(i => i.complete)")
            pg.wait_for_timeout(150)
            sel = {"logo": ".logo-wrap", "icon": ".icon"}.get(mode, ".post")
            png = out / f"{it['id']}.png"
            pg.locator(sel).screenshot(path=str(png), omit_background=True)
            if mode == "poster":
                Image.open(png).convert("RGB").save(out / f"{it['id']}.jpg", quality=92, optimize=True, progressive=True); png.unlink()
            pg.close(); print("rendered", it["id"])
        b.close()
if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
