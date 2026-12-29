#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["whisper-ctranslate2==0.5.9"]
#
# [tool.uv]
# exclude-newer = "2026-12-24T00:00:00Z"
# ///
"""Download a Douyin video without the watermark and transcribe it with Whisper.

Usage:  douyin-transcript.py [--out-dir DIR] [--model turbo] [--language zh] [--prompt TEXT]
                             [--threads N] SHARE

SHARE is the text the Douyin app copies ("3.89 复制打开抖音… https://v.douyin.com/XXXX/ …")
or just the v.douyin.com / douyin.com URL in it. Writes to DIR/douyin-<video id>/ (DIR defaults
to the current folder, and is created if missing):
  video.mp4   the video, no watermark
  info.json   video id, caption (desc), play URL
  audio.wav   16 kHz mono audio
  audio.txt / .srt / .vtt / .tsv / .json   the Whisper transcript

Deterministic: dependencies resolve as of exclude-newer, and whisper-ctranslate2 (faster-whisper)
runs on CPU in int8 at temperature 0 with no temperature fallback. The same audio gives the same
text on the same host with the same --threads; a different thread count can change a few words.
A re-run skips any step whose output file is already there.

Needs uv and ffmpeg on PATH. The first run downloads the model (turbo is 1.6 GB) to
~/.cache/huggingface. No login or cookies: it reads the public iesdouyin.com share page.
"""

import argparse
import os
import json
import re
import subprocess
import sys
import tempfile
import urllib.request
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


def has_timestamp_pair(tokens: list[int]) -> bool:
    # ids >= 50364 are timestamps (50364 is <|notimestamps|> in v3, which never appears in output)
    return any(a >= 50364 and b >= 50364 for a, b in zip(tokens, tokens[1:]))


def speech_gaps(segments: list[dict], speech: list[tuple[float, float]], end: float) -> list[tuple[float, float]]:
    """Stretches of 1.5 s or more with no segment, where the VAD hears at least 1 s of speech."""
    gaps, covered = [], 0.0
    for start, stop in [(s["start"], s["end"]) for s in segments] + [(end, end)]:
        heard = sum(max(0.0, min(start, b) - max(covered, a)) for a, b in speech)
        if start - covered >= 1.5 and heard >= 1.0:
            gaps.append((covered, start))
        covered = max(covered, stop)
    return gaps


def fill_gaps(out: Path, wav: Path, cmd: list) -> None:
    """Whisper sometimes ends a window early and skips the rest of it. Transcribe those gaps alone."""
    from faster_whisper.audio import decode_audio
    from faster_whisper.vad import get_speech_timestamps
    from whisper_ctranslate2.writers import get_writer

    audio = decode_audio(str(wav))
    speech = [(t["start"] / 16000, t["end"] / 16000)
              for t in get_speech_timestamps(audio, min_silence_duration_ms=500, speech_pad_ms=0)]
    result = json.loads((out / "audio.json").read_text())
    gaps = speech_gaps(result["segments"], speech, len(audio) / 16000)
    if not gaps:
        return
    with tempfile.TemporaryDirectory() as tmp:
        clips = [Path(tmp) / f"gap{i}.wav" for i in range(len(gaps))]
        for clip, (a, b) in zip(clips, gaps):
            subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a), "-t", str(b - a), "-i", wav, clip], check=True)
        subprocess.run([*cmd, *clips, "--output_dir", tmp], check=True, stdout=subprocess.DEVNULL)
        for clip, (a, b) in zip(clips, gaps):
            found = json.loads(clip.with_suffix(".json").read_text())["segments"]
            # Whisper can place a made-up segment past the end of a short clip
            found = [s | {"start": s["start"] + a, "end": min(s["end"] + a, b)} for s in found if s["start"] < b - a]
            text = "".join(s["text"] for s in found)
            print(f"gap {a:.1f}-{b:.1f} s had speech but no text, now: {text or 'STILL EMPTY, check it'}", file=sys.stderr)
            result["segments"] += found
    result["segments"].sort(key=lambda s: s["start"])
    result["text"] = "".join(s["text"] for s in result["segments"])
    get_writer("all", str(out))(result, str(wav), {"highlight_words": False, "max_line_count": None, "max_line_width": None})


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("share")
    ap.add_argument("--out-dir", type=Path, default=Path("."), help="parent folder for douyin-<id>/")
    ap.add_argument("--model", default="turbo")
    ap.add_argument("--language", default="zh")
    ap.add_argument("--prompt", default=DEFAULT_PROMPT, help="Whisper initial prompt")
    # 32 beat 16 and 64 on supermicro (EPYC 7742); more threads got slower
    ap.add_argument("--threads", type=int, default=min(32, os.cpu_count() or 4))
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
        cli = Path(sys.executable).parent / "whisper-ctranslate2"
        cmd = [cli, "--model", a.model, "--language", a.language, "--device", "cpu",
               "--compute_type", "int8", "--threads", str(a.threads), "--temperature", "0",
               "--temperature_increment_on_fallback", "None", "--output_format", "all",
               "--verbose", "False"]
        whole = [*cmd, wav, "--output_dir", out]
        subprocess.run(whole + (["--initial_prompt", a.prompt] if a.prompt else []), check=True)
        # A window cut off at the token cap is safe when it has timestamps: faster-whisper seeks back
        # to the last one and decodes the rest again. A window written with no timestamp pair becomes
        # one segment and is skipped whole, so a long one lost its end. The prompt makes fast speech
        # do that; redo with no prompt, which keeps the timestamps and the text but not the
        # punctuation (step 3 restores it).
        segments = json.loads((out / "audio.json").read_text())["segments"]
        if a.prompt and any(len(seg["tokens"]) >= 200 and not has_timestamp_pair(seg["tokens"]) for seg in segments):
            print("fast speech hit Whisper's token cap, transcribing again without the prompt", file=sys.stderr)
            subprocess.run(whole, check=True)
        fill_gaps(out, wav, cmd)

    print(out / "audio.txt")


if __name__ == "__main__":
    main()
