#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["openai-whisper==20250625"]
#
# [tool.uv]
# exclude-newer = "2026-12-24T00:00:00Z"
# ///
"""Download a Douyin video without the watermark and transcribe it with Whisper.

Usage:  douyin-transcript.py [--out-dir DIR] [--model turbo] [--language zh] [--prompt TEXT] SHARE

SHARE is the text the Douyin app copies ("3.89 复制打开抖音… https://v.douyin.com/XXXX/ …")
or just the v.douyin.com / douyin.com URL in it. Writes to DIR/douyin-<video id>/ (DIR defaults
to the current folder, and is created if missing):
  video.mp4   the video, no watermark
  info.json   video id, caption (desc), play URL
  audio.wav   16 kHz mono audio
  audio.txt / .srt / .vtt / .tsv / .json   the Whisper transcript

Deterministic: dependencies resolve as of exclude-newer, Whisper runs on CPU in fp32 at
temperature 0 with no temperature fallback, so the same audio gives the same text.
A re-run skips any step whose output file is already there.

Needs uv and ffmpeg on PATH. The first run downloads the Whisper model (turbo is 1.5 GB) to
~/.cache/whisper. No login or cookies: it reads the public iesdouyin.com share page.
"""

import argparse
import json
import re
import subprocess
import sys
import urllib.request
from collections import Counter
from pathlib import Path

UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148"
DEFAULT_PROMPT = "以下是普通话的句子，使用简体中文和标点符号。"


def get(url: str):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60)


def video_id(share: str) -> str:
    m = re.search(r"https?://\S+", share)
    if not m:
        sys.exit(f"no URL in: {share!r}")
    with get(m.group(0)) as r:  # urllib follows the short-link redirect
        final = r.url
    m = re.search(r"/(?:video|note)/(\d+)", final)
    if not m:
        sys.exit(f"no video id in redirect target: {final}")
    return m.group(1)


def video_info(vid: str) -> dict:
    with get(f"https://www.iesdouyin.com/share/video/{vid}/") as r:
        page = r.read().decode()
    uri = re.search(r'"play_addr":\{"uri":"([^"]+)"', page)
    if not uri:
        sys.exit("no play_addr on the share page: deleted, private, or Douyin changed the page")
    desc = re.search(r'"desc":("(?:[^"\\]|\\.)*")', page)
    # shortcut: "play" instead of "playwm" drops the watermark; unofficial, swap in yt-dlp if Douyin closes it
    play = f"https://aweme.snssdk.com/aweme/v1/play/?video_id={uri.group(1)}&ratio=720p&line=0"
    return {"id": vid, "desc": json.loads(desc.group(1)) if desc else "", "play_url": play}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("share")
    ap.add_argument("--out-dir", type=Path, default=Path("."), help="parent folder for douyin-<id>/")
    ap.add_argument("--model", default="turbo")
    ap.add_argument("--language", default="zh")
    ap.add_argument("--prompt", default=DEFAULT_PROMPT, help="Whisper initial prompt")
    a = ap.parse_args()

    vid = video_id(a.share)
    out = a.out_dir / f"douyin-{vid}"
    out.mkdir(parents=True, exist_ok=True)

    info = video_info(vid)
    (out / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n")
    print(f"{vid}: {info['desc'].splitlines()[0] if info['desc'] else '(no caption)'}", file=sys.stderr)

    mp4 = out / "video.mp4"
    if not mp4.exists():
        tmp = mp4.with_suffix(".part")
        with get(info["play_url"]) as r, tmp.open("wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
        if tmp.stat().st_size < 10_000:
            sys.exit(f"download too small ({tmp.stat().st_size} B): Douyin refused the play URL")
        tmp.rename(mp4)

    wav = out / "audio.wav"
    if not wav.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp4, "-vn", "-ac", "1", "-ar", "16000", wav], check=True)

    if not (out / "audio.txt").exists():
        import whisper  # heavy import (torch), only when needed
        from whisper.utils import get_writer

        model = whisper.load_model(a.model, device="cpu")
        opts = dict(language=a.language, initial_prompt=a.prompt or None, temperature=0.0, fp16=False, verbose=None)
        result = model.transcribe(str(wav), **opts)
        # Whisper stops at 224 tokens per 30 s window, which silently drops the end of fast speech.
        # Redo with the full 448-token context, prompting with only the initial prompt to leave room.
        # Not the default: it makes the subtitle blocks longer.
        per_window = Counter()  # the cap is per window, and "seek" is the window a segment came from
        for s in result["segments"]:
            per_window[s["seek"]] += len(s["tokens"])
        if any(n >= 220 for n in per_window.values()):
            print("fast speech hit Whisper's token cap, transcribing again", file=sys.stderr)
            result = model.transcribe(
                str(wav), **opts, sample_len=448, condition_on_previous_text=False, carry_initial_prompt=True,
            )
        get_writer("all", str(out))(result, str(wav))

    print(out / "audio.txt")


if __name__ == "__main__":
    main()
