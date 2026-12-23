"""Rebuild public counters for the six 66 captures. No raw frames, PCM or device data."""

import ast
import json
from pathlib import Path

from oasis65_overlap import ROW, streaming, wait_budget
from oasis66_ledger import ledger

workspace = Path(__file__).resolve().parents[2] / "Workspace"


def session(name):
    s = workspace / "astra64"
    base = workspace / ("astra61" if name.startswith("b") else "astra62") / name
    lines = (
        (s / (name + ".log")).read_text(encoding="utf8", errors="ignore").splitlines()
    )

    def fields(label, *keys):
        r = ast.literal_eval(
            next(t[len(label) + 1 :] for t in lines if t.startswith(label + " "))
        )
        return {k: r[k] for k in keys if k in r}

    end = json.loads((base / "events.jsonl").read_text().splitlines()[-1])
    if end["event"] != "end":
        raise ValueError("missing exit record")
    capture = next(t for t in lines if t.startswith("stages64 "))
    snap = {
        "stats": fields(
            "stats58",
            "lc_frames",
            "music_data",
            "music_ack_sent",
            "guide_data",
            "wave_nonzero",
            "lc_congestion_loss",
            "lc_unload",
            "lc_max_ms",
            "full_loss",
            "video_data",
            "video_ack_sent",
        ),
        "flow": fields(
            "flow59",
            "gap_us",
            "gap_in_ns",
            "gap_outside_ns",
            "gap_failures",
            "goodbye_sent",
            "goodbyes",
            "rx_failure",
            "poll_failure",
            "cancel_failure64",
            "status_release",
        ),
        "gap": fields("gap63", "resume", "last"),
        "end": {
            key: end[key]
            for key in [
                "ack",
                "pictures",
                "verified",
                "reason",
                "stop",
                "released",
                "sw",
                "received",
                "acknowledged",
                "retired",
                "irq26",
            ]
        },
        "capture": capture,
    }
    if capture.endswith("truncated 0"):
        r = list(ROW.iter_unpack((base / "stages64.bin").read_bytes()))
        if capture != f"stages64 {len(r)} truncated 0":
            raise ValueError("capture length")
        if snap["stats"].get("lc_frames"):
            snap["ledger"] = ledger(r)
        snap["cleanup"] = [x[2:6] for x in r if x[2] in (80, 81)]
        snap["worker_wave"] = [sum(x[2:5] == (73, 4, v) for x in r) for v in (0, 33)]
        snap["post_stop_ms"] = [
            round((v[0] - x[0]) / 1e6, 3)
            for i, x in enumerate(r)
            if x[2:5] == (1, 4, 0x8002)
            for v in [next((y for y in r[i:] if y[2:5] == (1, 3, 0)), None)]
            if v
        ]
        snap["peak_video_data_gap_ms"] = round(
            max(
                (b[0] - a[0]) / 1e6
                for a, b in zip(
                    [x for x in r if x[2:5] == (1, 3, 0)],
                    [x for x in r if x[2:5] == (1, 3, 0)][1:],
                )
            ),
            3,
        )
        if (
            "ledger" in snap
            and snap["ledger"]["decoded"] == snap["ledger"]["counts"]["data"]
        ):
            snap["stream"] = streaming(r)
            snap["waits"] = wait_budget(
                [[x for x in r if 1 < x[6] < snap["ledger"]["decoded"]]]
            )
        snap["min_progress_free"] = min(
            row["resources"]["guest_available_bytes"]
            for row in map(json.loads, (base / "events.jsonl").read_text().splitlines())
            if row["event"] == "progress58" and row.get("resources") and row["ack"] > 0
        )
    events = [json.loads(s) for s in (base / "events.jsonl").read_text().splitlines()]
    snap["display_faults"] = [
        {key: v[key] for key in ("seq", "owner", "no_target", "matches_start")}
        for v in events
        if v["event"] == "unverified-primary61"
    ]
    if "ledger" in snap:
        a = snap["ledger"]
        if (
            a["decoded"] != snap["stats"]["lc_frames"]
            or a["counts"]["data"] != snap["stats"]["music_data"]
            or a["grants"] + a["counts"]["non_fifo_ack"]
            != snap["stats"]["music_ack_sent"]
        ):
            raise ValueError("stage and session counters disagree")
        first = next(x[1] for x in r if x[2:4] == (78, 4))
        last = next(x[1] for x in reversed(r) if x[2:4] == (79, 4))
        shown = [
            e for e in events if e["event"] == "ack" and "submit" in e and "reply" in e
        ]
        # A synchronous host decoder can take wall time without advancing guest ticks.
        snap["lcd_evidence"] = {
            "sampled": len(shown),
            "reply_after_submit": sum(e["reply"] > e["submit"] for e in shown),
            "submits_between_first_and_last_worker": sum(
                first < e["submit"] < last for e in shown
            ),
        }
    snap["proof66"] = [
        {
            key: v[key]
            for key in (
                "seq",
                "phase",
                "fm",
                "numbered",
                "camera_active",
                "no_target",
                "previous",
            )
        }
        for v in events
        if v["event"] == "owner66"
    ]
    snap["transitions"] = [
        {
            key: v[key]
            for key in ("event", "ticks", "numbers", "fm", "unresolved")
            if key in v
        }
        for v in events
        if v["event"] in ("rear", "clear", "fm", "nav")
    ]
    return snap


if __name__ == "__main__":
    print(
        json.dumps(
            {n: session(n) for n in ("r66a", "r66b", "r66c", "b66a", "b66b", "b66c")},
            indent=2,
        )
    )
