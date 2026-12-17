"""Render one post folder into Instagram cards (JPEG), vertical frames and a Shorts/Reels mp4.

Usage:
    python generator/render.py posts/2026-12-17-1239

Reads  posts/<id>/content.json
Writes posts/<id>/card_1.jpg ... card_N.jpg   (1080x1350, JPEG: Instagram API accepts JPEG only)
       posts/<id>/shorts.mp4                   (1080x1920, silent track; music is added on each platform)
       posts/<id>/preview.jpg                  (contact sheet for a quick visual check)
"""
import asyncio
import json
import pathlib
import shutil
import subprocess
import sys

from PIL import Image
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent
CSS = (ROOT / "style.css").read_text(encoding="utf-8")
BRAND = "오늘의 코인 수급"
DISCLAIMER = "참고용 데이터이며 매수·매도 추천이 아닙니다."


def page_html(card, n, total, w, h, pad):
    css = CSS.replace("__W__", str(w)).replace("__H__", str(h)).replace("__PAD__", str(pad))
    header = f'<div class="brand"><div class="dot"></div>{BRAND}<span class="page">{n} / {total}</span></div>'
    foot = f'<div class="foot">{card["footer"]}<br>{DISCLAIMER}</div>'
    return f"<html><head><meta charset='utf-8'><style>{css}</style></head><body>{header}{card['body']}{foot}</body></html>"


async def render_pngs(post_dir, cards):
    tmp = post_dir / "_tmp"
    tmp.mkdir(exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        pg = await browser.new_page(viewport={"width": 1080, "height": 1350})
        total = len(cards)
        for i, card in enumerate(cards, 1):
            await pg.set_viewport_size({"width": 1080, "height": 1350})
            await pg.set_content(page_html(card, i, total, 1080, 1350, 70))
            # Overflow guard: content must not run into the footer.
            overlap = await pg.evaluate(
                """() => { const f=document.querySelector('.foot').getBoundingClientRect().top;
                let m=0; document.querySelectorAll('body > *:not(.foot)').forEach(e=>{m=Math.max(m,e.getBoundingClientRect().bottom)});
                return m - f; }"""
            )
            if overlap > -8:
                raise SystemExit(f"card {i}: content overlaps the footer by {overlap:.0f}px — shorten it")
            await pg.screenshot(path=str(tmp / f"card_{i}.png"))
            await pg.set_viewport_size({"width": 1080, "height": 1920})
            await pg.set_content(page_html(card, i, total, 1080, 1920, 300))
            await pg.screenshot(path=str(tmp / f"vert_{i}.png"))
        await browser.close()
    return tmp


def to_jpegs(post_dir, tmp, n):
    ims = []
    for i in range(1, n + 1):
        im = Image.open(tmp / f"card_{i}.png").convert("RGB")
        im.save(post_dir / f"card_{i}.jpg", quality=92)
        ims.append(im)
    w, h = 360, 450
    cols = 3
    rows = (n + cols - 1) // cols
    sheet = Image.new("RGB", (w * cols, h * rows), "white")
    for k, im in enumerate(ims):
        t = im.copy()
        t.thumbnail((w, h))
        sheet.paste(t, ((k % cols) * w, (k // cols) * h))
    sheet.save(post_dir / "preview.jpg", quality=85)


def make_video(post_dir, tmp, n):
    if not shutil.which("ffmpeg"):
        print("ffmpeg not found — skipping shorts.mp4")
        return
    durs = [3.5] + [4.5] * (n - 1)
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for i, d in enumerate(durs, 1):
        cmd += ["-loop", "1", "-t", str(d), "-i", str(tmp / f"vert_{i}.png")]
    total = sum(durs) - 0.4 * (n - 1) + 0.4
    cmd += ["-f", "lavfi", "-t", f"{total:.2f}", "-i", "anullsrc=r=44100:cl=stereo"]
    parts, prev, offset = [], "[0]", 0.0
    for i in range(1, n):
        offset += durs[i - 1] - 0.4
        out = f"[x{i}]" if i < n - 1 else "[xv]"
        parts.append(f"{prev}[{i}]xfade=transition=slideleft:duration=0.4:offset={offset:.2f}{out}")
        prev = out
    parts[-1] = parts[-1][:-4] + ",format=yuv420p[v]"
    cmd += ["-filter_complex", ";".join(parts), "-map", "[v]", "-map", f"{n}:a",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", "30",
            "-c:a", "aac", "-shortest", str(post_dir / "shorts.mp4")]
    subprocess.run(cmd, check=True)


def main():
    post_dir = pathlib.Path(sys.argv[1]).resolve()
    content = json.loads((post_dir / "content.json").read_text(encoding="utf-8"))
    cards = content["cards"]
    tmp = asyncio.run(render_pngs(post_dir, cards))
    to_jpegs(post_dir, tmp, len(cards))
    make_video(post_dir, tmp, len(cards))
    shutil.rmtree(tmp)
    print(f"rendered {len(cards)} cards into {post_dir}")


if __name__ == "__main__":
    main()
