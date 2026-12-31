#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["rapidocr-onnxruntime==1.4.4", "numpy<2.3"]
#
# [tool.uv]
# exclude-newer = "2026-12-24T00:00:00Z"
# ///
"""Read the subtitles burned into a video. Usage: subtitle-ocr.py VIDEO

Finds the subtitle line by itself: the height where centered text keeps changing. Writes
subtitles.txt next to VIDEO, one "seconds<TAB>text" line per subtitle, and prints its path.
Exits with 3 when the video has no burned-in subtitles. Needs uv and ffmpeg on PATH.
"""

import os
import subprocess
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

import numpy as np

WIDTH, FPS, WORKERS = 960, 2, min(32, os.cpu_count() or 4)

ocr: Any = None  # one engine per worker process, set by init()


def init() -> None:
    global ocr
    from rapidocr_onnxruntime import RapidOCR

    # the default scales a thin strip up until its short side is 736 px, which is very slow
    ocr = RapidOCR(intra_op_num_threads=1, inter_op_num_threads=1, det_limit_type="max", det_limit_side_len=WIDTH)


def read(img: np.ndarray) -> list[tuple[float, float, float, float, str]]:
    """(left, right, y center, height, text) per text box; x as a share of the width, y in pixels."""
    boxes, _ = ocr(img)
    out = []
    for pts, text, score in boxes or []:
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        if float(score) > 0.6:
            out.append((min(xs) / WIDTH, max(xs) / WIDTH, (min(ys) + max(ys)) / 2, max(ys) - min(ys), text))
    return sorted(out)


def frames(video: str, vf: str, height: int) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"{vf},format=bgr24", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, height, WIDTH, 3)


def centered(left: float, right: float, center: float, slack: float = 0.04) -> bool:
    return abs((left + right) / 2 - center) < slack


def similar(a: str, b: str) -> bool:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio() > 0.8


def find_line(pages: list) -> tuple[float, float, float] | None:
    """(y center, text height, x center) of the subtitle line, or None."""
    # some creators center their subtitles on a column that is not the middle of the picture
    boxes = [(y, h, t, (l + r) / 2) for page in pages for l, r, y, h, t in page if centered(l, r, 0.5, 0.1) and len(t) > 1]
    best, texts = [], 0
    for y, h, _, x in boxes:
        near = [b for b in boxes if abs(b[0] - y) < h / 2 and 0.7 < b[1] / h < 1.4 and abs(b[3] - x) < 0.04]
        if len({b[2] for b in near}) > texts:
            best, texts = near, len({b[2] for b in near})
    if texts < max(3, len(pages) * 0.4):
        return None
    y, h, x = (float(np.median([b[i] for b in best])) for i in (0, 1, 3))
    return y, h, x


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        sys.exit(__doc__)
    video = sys.argv[1]
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height:format=duration", "-of", "default=nk=1:nw=1", video],
                           capture_output=True, text=True, check=True).stdout.split()
    w, h, seconds = int(probe[0]), int(probe[1]), float(probe[2])
    height = round(h * WIDTH / w / 2) * 2

    with ProcessPoolExecutor(WORKERS, initializer=init) as pool:
        pages = list(pool.map(read, frames(video, f"fps={48 / seconds},scale={WIDTH}:{height}", height)))
        line = find_line(pages)
        if not line:
            print("no burned-in subtitles found", file=sys.stderr)
            sys.exit(3)
        y, size, x = line
        band = round(size * 2.2 / 2) * 2
        top = int(min(max(0, y - band / 2), height - band))
        strips = frames(video, f"fps={FPS},scale={WIDTH}:{height},crop={WIDTH}:{band}:0:{top}", band)
        keep = [0] + [i for i in range(1, len(strips))
                      if (np.abs(strips[i].astype(int) - strips[i - 1]).max(axis=2) > 60).mean() > 0.002]
        rows = pool.map(read, [strips[i] for i in keep], chunksize=4)

        subs: list[tuple[float, str]] = []
        for i, row in zip(keep, rows):
            # text of the subtitle's size on its line; anything else is the picture behind it
            row = [b for b in row if abs(b[2] - (y - top)) < size / 2 and 0.6 < b[3] / size < 1.5]
            if row and not centered(row[0][0], row[-1][1], x):
                row = [b for b in row if centered(b[0], b[1], x)]
            text = " ".join(b[4] for b in row)
            if not text:
                continue
            if subs and similar(subs[-1][1], text):
                if len(text) > len(subs[-1][1]):  # a line that types itself out
                    subs[-1] = (subs[-1][0], text)
            else:
                subs.append((i / FPS, text))

    # a watermark or a title that stays on the line is not speech
    counts = Counter(t for _, t in subs)
    subs = [(t, s) for t, s in subs if counts[s] <= max(5, len(subs) * 0.1)]
    out = Path(video).with_name("subtitles.txt")
    out.write_text("".join(f"{t:.1f}\t{s}\n" for t, s in subs))
    print(f"{len(subs)} subtitles at {y / height:.0%} of the height", file=sys.stderr)
    print(out)


if __name__ == "__main__":
    main()
