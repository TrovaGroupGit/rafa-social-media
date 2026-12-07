"""Render RAFA 9:16 short videos (TikTok / Reels) from a JSON batch.

Usage: python3 render_video.py batch.json out_dir
Each item in batch["videos"]: id, scenes[{kick?, lines[], sub?, end?, note?, dur}].
Output: <out_dir>/<id>.mp4 (1080x1920, 30 fps, H.264 + silent AAC) and <id>-cover.jpg
"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
FPS = 30


def render_video(browser, video: dict, out: pathlib.Path) -> None:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="rafa_frames_"))
    page = browser.new_page(viewport={"width": 1080, "height": 1920})
    page.route("http*://**", lambda r: r.abort())
    page.goto((HERE / "video.html").as_uri(), wait_until="load")
    n = 0
    for i, sc in enumerate(video["scenes"]):
        page.evaluate("([v, i]) => window.scene(v, i)", [video, i])
        page.wait_for_function("[...document.images].every(im => im.complete)")
        frames = int(round(sc["dur"] * FPS))
        for f in range(frames):
            page.evaluate("t => window.seek(t)", f / FPS)
            page.screenshot(path=str(tmp / f"{n:05d}.jpg"), type="jpeg", quality=92)
            if i == 0 and f == int(1.2 * FPS):
                shutil.copy(tmp / f"{n:05d}.jpg", out / f"{video['id']}-cover.jpg")
            n += 1
    page.close()
    mp4 = out / f"{video['id']}.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(tmp / "%05d.jpg"),
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(mp4)], check=True)
    shutil.rmtree(tmp)
    print("video", video["id"], f"{n / FPS:.1f}s")


def main(batch_path: str, out_dir: str) -> None:
    batch = json.loads(pathlib.Path(batch_path).read_text(encoding="utf-8"))
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        for v in batch.get("videos", []):
            render_video(browser, v, out)
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
