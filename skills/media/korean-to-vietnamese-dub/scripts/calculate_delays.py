#!/usr/bin/env python3
"""
Sequential delay calculator for Korean→Vietnamese dubbing.

Usage:
  python3 scripts/calculate_delays.py [--pause PAUSE_MS] [--durations DUR1 DUR2 ...]

Example:
  python3 calculate_delays.py --pause 250 --durations 1.992 1.776 2.040 2.088 1.176 1.800 3.744 2.184 2.016 1.512 1.536 2.064

This reads durations from ffprobe output piped in, or from --durations.
"""

import sys
import argparse
import subprocess
import re


def get_durations_from_dir(tts_dir: str = "/root/korean-dub/tts") -> list[float]:
    """Read all seg*.wav durations from a directory using ffprobe."""
    import glob
    import os

    files = sorted(glob.glob(os.path.join(tts_dir, "seg*.wav")))
    if not files:
        print(f"❌ No seg*.wav files found in {tts_dir}", file=sys.stderr)
        sys.exit(1)

    durations = []
    for f in files:
        result = subprocess.run(
            [
                "ffprobe", "-v", "quiet",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1", f,
            ],
            capture_output=True, text=True, timeout=15,
        )
        match = re.search(r"duration=([\d.]+)", result.stdout)
        if match:
            dur = float(match.group(1))
            durations.append(dur)
            print(f"  {os.path.basename(f)}: {dur:.3f}s")
        else:
            print(f"  {os.path.basename(f)}: ⚠️  could not read duration", file=sys.stderr)

    return durations


def calculate_sequential(durations: list[float], pause_ms: int = 250) -> list[int]:
    """
    Calculate sequential delays in milliseconds.
    Each segment starts after the previous one finishes + pause.
    """
    delays = []
    cumul_ms = 0
    for i, dur in enumerate(durations):
        delay = round(cumul_ms)
        delays.append(delay)
        cumul_ms = delay + round(dur * 1000) + pause_ms

    total_ms = cumul_ms - pause_ms  # last pause not needed
    return delays, total_ms


def print_ffmpeg_command(delays: list[int], total_dur_ms: int, video_path: str = "original.mp4"):
    """Print the assembled ffmpeg command."""
    n = len(delays)

    # Build -i inputs
    inputs = f"  -i {video_path} \\\n"
    for i in range(n):
        inputs += f"  -i tts/seg{i+1:02d}.wav \\\n"

    # Build filter_complex
    filters = []
    for i, delay in enumerate(delays):
        in_idx = i + 1  # 0 is video
        filters.append(f"    [{in_idx}:a]adelay={delay}|{delay}[a{i+1}]")

    # Build amix
    a_inputs = "".join(f"[a{i+1}]" for i in range(n))
    filters.append(f"    {a_inputs}amix=inputs={n}:duration=longest[audio]")

    filter_str = " \\\n".join(filters)

    total_sec = total_dur_ms / 1000.0
    print(f"\n{'='*60}")
    print(f"📊 Sequential Timing Summary")
    print(f"{'='*60}")
    print(f"  Segments: {n}")
    print(f"  Total audio: {total_sec:.1f}s")
    print(f"  Pause between: {pause_ms}ms")
    print()
    for i, (delay, dur) in enumerate(zip(delays, durations)):
        print(f"  seg{i+1:02d}: delay={delay:5d}ms | dur={dur:.3f}s | ends ~{delay/1000 + dur:.1f}s")

    print(f"\n{'='*60}")
    print(f"🚀 FFmpeg Command")
    print(f"{'='*60}")
    print()
    print(f"ffmpeg -y \\")
    print(inputs, end="")
    print(f"  -filter_complex \\")
    print(filter_str)
    print(f'  -map 0:v -map "[audio]" \\')
    print(f"  -c:v copy -c:a aac -b:a 128k \\")
    print(f"  vietnamese_dub.mp4")
    print()


def main():
    parser = argparse.ArgumentParser(description="Calculate sequential delays for dubbing")
    parser.add_argument(
        "--durations", type=float, nargs="+",
        help="List of segment durations in seconds"
    )
    parser.add_argument(
        "--pause", type=int, default=250,
        help="Natural pause between segments in ms (default: 250)"
    )
    parser.add_argument(
        "--tts-dir", default="/root/korean-dub/tts",
        help="Directory with seg*.wav files"
    )
    parser.add_argument(
        "--video", default="original.mp4",
        help="Input video file path"
    )

    args = parser.parse_args()

    global durations, pause_ms

    if args.durations:
        durations = args.durations
        print("📋 Using provided durations:")
    else:
        print(f"📋 Reading durations from {args.tts_dir}/")
        durations = get_durations_from_dir(args.tts_dir)

    pause_ms = args.pause

    if not durations:
        print("❌ No durations to process", file=sys.stderr)
        sys.exit(1)

    delays, total_ms = calculate_sequential(durations, pause_ms)
    print_ffmpeg_command(delays, total_ms, args.video)


if __name__ == "__main__":
    main()
