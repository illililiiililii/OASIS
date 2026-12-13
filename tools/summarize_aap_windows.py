"""Summarize existing encrypted-channel counters. Never open PCM or packet bodies."""
import argparse
import json
from pathlib import Path


def summarize(lines):
    total_ms = bad = windows = video = audio = mic = 0
    runs = []
    span = count = octets = 0
    for line in lines:
        if not line.startswith("AAP USB IN {"):
            continue
        row = json.loads(line.removeprefix("AAP USB IN "))
        duration = row["window_host_ms"]
        frames = row["protected_frames"]
        size = row["protected_bytes"]
        if type(duration) is not int or duration <= 0:
            raise ValueError("Invalid window duration")
        for group in (frames, size, row["audio_frame_length_bands"]):
            if any(type(n) is not int or n < 0 for n in group.values()):
                raise ValueError("Invalid counter")
        bad += row["invalid_headers"]
        windows += 1
        total_ms += duration
        video += frames.get("3", 0)
        audio += frames.get("4", 0)
        mic += frames.get("5", 0)
        if (set(frames) == {"4"} and frames["4"] and
                frames["4"] == row["audio_frame_length_bands"].get("1024+", 0)
                and not row["invalid_headers"]):
            span += duration
            count += frames["4"]
            octets += size["4"]
        elif span:
            runs.append((span, count, octets))
            span = count = octets = 0
    if span:
        runs.append((span, count, octets))
    if not windows:
        raise ValueError("No channel windows")
    ms, packets, amount = max(runs, default=(0, 0, 0))
    return dict(windows=windows, reported_ms=total_ms, invalid_headers=bad,
                video_in=video, playback_in=audio, mic_in=mic,
                longest_only_large_playback=dict(ms=ms, frames=packets,
                                                protected_bytes=amount,
                                                bytes_per_second=amount * 1000 // ms if ms else None))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("log", type=Path)
    with cli.parse_args().log.open(encoding="utf-8-sig") as stream:
        print(json.dumps(summarize(stream), indent=2))
