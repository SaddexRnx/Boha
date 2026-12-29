"""Draws the race video from results/race.json, at real speed. Needs Pillow, fontTools and ffmpeg."""

import json
import os
import subprocess
import tempfile

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = HERE + "/../docs/"
W, H, FPS, HOLD = 1280, 720, 30, 4
BLACK, WHITE, GREY, LINE, RED, PALE = "#080304", "#f6eeec", "#b9a9ac", "#2b1c20", "#f0263d", "#8c7b7f"
WRITTEN_IN = {"boha": "Blood", "wrk": "C", "ab": "C", "oha": "Rust", "bombardier": "Go", "hey": "Go", "k6": "Go"}
BAR_LEFT, BAR_WIDTH, TOP, ROW = 210, 640, 172, 66

work = tempfile.mkdtemp()


def font(name, size, weight):
    path = f"{work}/{name}.ttf"
    if not os.path.exists(path):
        loaded = TTFont(f"{DOCS}fonts/{name}.woff2")
        loaded.flavor = None
        loaded.save(path)
    made = ImageFont.truetype(path, size)
    made.set_variation_by_axes([weight])
    return made


title, name_font = font("geist", 40, 600), font("geist", 26, 600)
small, number = font("geist", 17, 400), font("geist-mono", 21, 500)

race = json.load(open(HERE + "/results/race.json"))
goal, tracks = race["goal"], race["tracks"]
finish = {tool: next((t for t, done, _ in track if done >= goal), None) for tool, track in tracks.items()}
order = sorted(tracks, key=lambda tool: (finish[tool] or 1e9, -tracks[tool][-1][1]))
length = race["limit"]


def at(tool, now):
    """Requests done and memory used by `tool` after `now` seconds, between two samples if need be."""
    before = (0.0, 0, None)
    for sample in tracks[tool]:
        if sample[0] >= now:
            part = (now - before[0]) / (sample[0] - before[0])
            return before[1] + (sample[1] - before[1]) * part, sample[2] or before[2] or 0
        before = sample
    return before[1], before[2] or 0


def right(draw, x, y, text, face, fill):
    draw.text((x - draw.textlength(text, font=face), y), text, font=face, fill=fill)


def frame(now):
    image = Image.new("RGB", (W, H), BLACK)
    draw = ImageDraw.Draw(image)
    draw.text((48, 36), "Race to 3 million requests", font=title, fill=WHITE)
    right(draw, W - 48, 48, f"{min(now, length):.1f} s", font("geist-mono", 30, 600), WHITE)
    for x, text in ((BAR_LEFT + BAR_WIDTH + 170, "Requests"), (W - 48, "Memory")):
        right(draw, x, 130, text, small, GREY)
    for i, tool in enumerate(order):
        y = TOP + i * ROW
        ended = finish[tool] is not None and now >= finish[tool]
        done, memory = at(tool, min(now, finish[tool] or now))
        done = min(done, goal)
        ours = tool == "boha"
        draw.text((48, y - 6), tool, font=name_font, fill=RED if ours else WHITE)
        draw.text((48, y + 24), WRITTEN_IN[tool], font=small, fill=GREY)
        draw.rounded_rectangle((BAR_LEFT, y, BAR_LEFT + BAR_WIDTH, y + 34), 6, fill="#1a1013")
        width = BAR_WIDTH * done / goal
        if width > 8:
            draw.rounded_rectangle((BAR_LEFT, y, BAR_LEFT + width, y + 34), 6, fill=RED if ours else PALE)
        if ended:
            draw.text((BAR_LEFT + 16, y + 3), f"{finish[tool]:.1f} s", font=number, fill="#ffffff" if ours else BLACK)
        elif now >= length:
            draw.text((BAR_LEFT + width + 16, y + 3), f"{100 * done / goal:.0f}% when time ran out", font=small, fill=GREY)
        right(draw, BAR_LEFT + BAR_WIDTH + 170, y + 4, f"{done:,.0f}", number, WHITE)
        right(draw, W - 48, y + 4, f"{memory:.0f} MB", number, RED if ours else WHITE)
    draw.line((48, H - 62, W - 48, H - 62), fill=LINE)
    note = "Real recording at real speed. One run each, one after the other, 50 connections, same 2-core machine. Counted by the server."
    draw.text((48, H - 46), note, font=small, fill=GREY)
    return image


count = int((length + HOLD) * FPS)
for i in range(count):
    frame(i / FPS).save(f"{work}/{i:05}.png", compress_level=1)
frames = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", work + "/%05d.png"]
subprocess.run(
    [*frames, "-c:v", "libx264", "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", DOCS + "race.mp4"], check=True
)
palette = "fps=10,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=48[p];[b][p]paletteuse=dither=none"
subprocess.run([*frames, "-vf", palette, DOCS + "race.gif"], check=True)
frame(length).save(DOCS + "race.jpg", quality=88)
frame(length).save(DOCS + "race.png", optimize=True)
