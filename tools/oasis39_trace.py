"""Check observed PC stock TV order. A site hit or a complete footprint is not a fence."""
import ast
from collections import Counter
from pathlib import Path
import sys


def replay(path):
    def require(condition):
        if not condition:
            raise ValueError(f"trace divergence at {line_no}, state {state}")

    state = "idle"
    statuses, flips, targets, actions, markers = Counter(), Counter(), Counter(), Counter(), set()
    counts = Counter()
    producers, callers = Counter(), Counter()
    allocation = None
    selected = {}
    last = None
    session = seq = 0
    flip = False
    with Path(path).open(encoding="utf-8", errors="replace") as file:
        for line_no, line in enumerate(file, 1):
            parts = line.split()
            if len(parts) < 4 or not parts[1].isdigit():
                continue
            event, data = parts[2], parts[3:]
            if event == "arm":
                event, data = data[1], data[2:]
            if event == "buffer":
                key = bytes.fromhex(data[1])
                require(len(key) == 12 and state == "idle" and not flip)
                if data[0] == "alloc-reply":
                    require(allocation is None)
                    allocation = key
                elif data[0] == "free-request":
                    require(key == allocation)
                    allocation = None
                else:
                    raise ValueError("unknown allocation event")
                last = None
                counts[data[0] + " descriptor"] += 1
            elif event == "action":
                actions[" ".join(data)] += 1
            elif event == "lock":
                require(state == "idle")
                last = None  # even a skipped decode invalidates the previous correlation
                state = "lock"
                counts["lock"] += 1
            elif event == "post" and data[0] == "0x803":
                require(state == "lock" and data[1] == "32")
                state = "post"
            elif event == "frame":
                number, src, dst, length, pitch = (int(v, 0) for v in data)
                if number == 1:
                    seq = 0
                    session += 1
                require(state == "post" and number == seq + 1 and pitch == 704)
                require(allocation is not None and dst not in selected.values())
                base = int.from_bytes(allocation[4:8], "little")
                size = int.from_bytes(allocation[8:], "little")
                require(0 < base <= src < src + length <= base + size <= 1 << 32)
                seq = number
                targets[hex(dst)] += 1
                state = "frame"
            elif event == "written":
                require(state == "frame" and int(data[0]) == seq)
                info = ast.literal_eval(line[line.index("{"):])
                reply = bytes.fromhex(info["reply_data"])
                require(len(reply) == 28 and reply[:2] == b"\x03H")
                status = int.from_bytes(reply[4:6], "little")
                flag = int.from_bytes(reply[20:22], "little")
                full = not info["missing"] and not info["outside"]
                producers[status, info["first_pc"], info["last_pc"]] += 1
                statuses[status, info["stores"], full, length == info["consumed"]] += 1
                require(not info["outside"] and not info["dma_bytes"])
                if status == 0 and info["id"] is not None:
                    markers.add(info["id"])
                state = "written"
            elif event == "irq-ack":
                require(state == "written" and int(data[0]) == seq)
                state = "ack"
            elif event == "unlock":
                require(state in ("lock", "ack"))
                if state == "ack":
                    counts["reply cycles"] += 1
                    last = (dst, status, flag, full)
                state = "idle"
            elif event == "flip":
                require(state == "idle" and last and not flip)
                callers[data[0], last[1], last[2]] += 1
                flips[last[1:]] += 1
                flip = True
            elif event == "plane" and data[0] in ("0x54c", "0x550"):
                addr = int(data[1], 0)
                selected[data[0]] = addr
                if data[0] == "0x54c" and flip:
                    require(addr == last[0])
                    counts["matching BA0"] += 1
                    flip = False
                    last = None
            elif event in ("free-request", "deinit", "close"):
                counts[event] += 1
    require(allocation is None)
    print("writer sites by reply", producers, "flip callers by status/flag", callers)
    require(session and not flip and state == "idle")
    print("runs", session, "controls", actions)
    print(counts, targets)
    print("status/stores/full/input consumed", statuses)
    print("flip by latest status/+20/full", flips, "distinct marker candidates", len(markers))


if __name__ == "__main__":
    replay(sys.argv[1])
