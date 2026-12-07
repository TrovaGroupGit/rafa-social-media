"""Render RAFA post images from a JSON batch using the feed.html template.

Usage: python3 render_posts.py batch.json out_dir
Each item in batch["images"] needs: id, format (feed|story|wide), theme, tag,
headline (may contain <em>), sub, visual, note. Output: <out_dir>/<id>.jpg
"""
import json
import pathlib
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
SIZES = {"feed": (1080, 1350), "story": (1080, 1920), "wide": (1600, 900)}


def main(batch_path: str, out_dir: str) -> None:
    batch = json.loads(pathlib.Path(batch_path).read_text(encoding="utf-8"))
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        for item in batch["images"]:
            w, h = SIZES[item.get("format", "feed")]
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
            page.route("http*://**", lambda r: r.abort())
            page.goto((HERE / "feed.html").as_uri(), wait_until="load")
            page.evaluate("s => window.render(s)", item)
            page.wait_for_function("[...document.images].every(i => i.complete)")
            page.wait_for_timeout(150)
            png = out / f"{item['id']}.png"
            page.locator(".post").screenshot(path=str(png))
            Image.open(png).convert("RGB").save(out / f"{item['id']}.jpg", quality=92, optimize=True, progressive=True)
            png.unlink()
            page.close()
            print("rendered", item["id"])
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
