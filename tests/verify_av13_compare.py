"""Check a local three-route run and verify rejection without modifying logs."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from av13_compare import compare


def verify(inputs):
    reference = Path(__file__).resolve().parents[1]/"docs/research/gd13my-hardware-acceleration/av13-compare.json"
    expected = json.loads(reference.read_bytes())
    if json.loads(json.dumps(compare(inputs))) != expected:
        raise ValueError("Different input evidence")
    with TemporaryDirectory() as temp:
        probe = Path(temp)
        status = probe/"virtual-phone.json"
        original = inputs[0]/status.name
        for name in ("virtual-phone.serial.log", "virtual-phone.av13.jsonl",
                     "virtual-phone-rear-camera-1.png", "virtual-phone.progress.jsonl", "field-diagnostics.log"):
            (probe/name).write_bytes((inputs[0]/name).read_bytes())
        trials = [probe, *inputs[1:]]
        status.write_bytes(original.read_bytes())
        if compare(trials) != compare(inputs):
            raise ValueError("Control copy changed")
        for case in ("hash", "clock", "neon", "stop", "duplicate", "serial"):
            doc = json.loads(original.read_bytes())
            roots = trials
            if case == "hash":
                doc["cycles"][0]["frame_timing"][12]["h264_sha256"] = "0"*64
            elif case == "clock":
                doc["usb_clock_mhz"] = 64
            elif case == "neon":
                doc["field_neon_states"] = [1]
            elif case == "stop":
                doc["stop"] = "time_limit"
            elif case == "duplicate":
                roots = [probe, probe, inputs[-1]]
            elif case == "serial":
                with (probe/"virtual-phone.serial.log").open("ab") as stream:
                    stream.write(b"FF10: open fallback")
            status.write_text(json.dumps(doc))
            try:
                compare(roots)
            except ValueError as exc:
                print(case, exc)
            else:
                raise ValueError("Accepted " + case)


if __name__ == "__main__":
    verify(list(map(Path, sys.argv[1:])))
