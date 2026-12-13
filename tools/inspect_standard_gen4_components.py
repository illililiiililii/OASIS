"""List manifest component declarations in the known Gen4 GD system image, without mounting it."""
import argparse
import hashlib
import io
from pathlib import Path
import re
import struct
import subprocess
import zipfile

SYSTEM = "e56dd7b995c922aa7a585e2d59aeaf22cb6f1b7d8a81f80c397848b6ed04b142"


def strings(chunk, header):
    count, _, flags, start = struct.unpack_from("<IIII", chunk, 8)
    for i in range(count):
        p = start + struct.unpack_from("<I", chunk, header + 4 * i)[0]
        if flags & 256:
            p += 2 if chunk[p] & 128 else 1
            n = chunk[p]
            p += 1
            if n & 128:
                n = ((n & 127) << 8) | chunk[p]
                p += 1
            yield chunk[p:p+n].decode("utf-8")
        else:
            n, = struct.unpack_from("<H", chunk, p)
            p += 2
            if n & 32768:
                n = ((n & 32767) << 16) | struct.unpack_from("<H", chunk, p)[0]
                p += 2
            yield chunk[p:p+n*2].decode("utf-16-le")


def elements(raw):
    if struct.unpack_from("<HHI", raw) != (3, 8, len(raw)):
        raise ValueError("Unexpected AXML")
    pool = []
    offset = 8
    while offset < len(raw):
        kind, h, size = struct.unpack_from("<HHI", raw, offset)
        if not 8 <= h <= size <= len(raw) - offset:
            raise ValueError("Bad chunk bounds")
        chunk = raw[offset:offset+size]
        offset += size
        if kind == 1:
            pool = list(strings(chunk, h))
        elif kind == 0x102:
            name, first, stride, count = struct.unpack_from("<IHHH", chunk, h + 4)
            attrs = {}
            for i in range(count):
                key, _, _, _, tp, val = struct.unpack_from("<IIHBBI", chunk, h + first + i * stride + 4)
                if tp == 3:
                    attrs[pool[key]] = pool[val]
            yield pool[name], attrs
        elif kind == 0x103:
            yield "/" + pool[struct.unpack_from("<I", chunk, h + 4)[0]], {}


def declarations(apk, raw):
    package = process = ""
    component = None
    for tag, values in elements(raw):
        if tag == "manifest":
            package = values["package"]
        elif tag == "application":
            process = values.get("process", package)
            yield apk, package, tag, values.get("name", ""), process, ""
        elif tag in ("service", "activity", "activity-alias", "receiver", "provider"):
            component = tag
            name = values["name"]
            proc = values.get("process", process)
            actions = []
        elif component and tag == "action":
            actions.append(values["name"])
        elif component and tag == "/" + component:
            yield apk, package, component, name, proc, "|".join(sorted(set(actions)))
            component = None
    if not package or component:
        raise ValueError(f"Incomplete manifest in {apk}")


def report(image, exe):
    with image.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != SYSTEM:
            raise ValueError("Different system.img")
    listing = subprocess.check_output([exe, "l", "-ba", "-sccUTF-8", image]).decode("utf-8")
    files = [line.split()[-1] for line in listing.splitlines() if line.endswith(".apk")]
    if len(files) != 61 or len(set(files)) != len(files):
        raise ValueError("Unexpected APK listing")
    rows = ["apk\tpackage\tkind\tname\tprocess\tactions"]
    for apk in sorted(files):
        if not re.fullmatch(r"(?:app|framework)[\\/][\w.+-]+\.apk", apk):
            raise ValueError(apk)
        data = subprocess.check_output([exe, "x", "-so", image, apk])
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            xml = archive.read("AndroidManifest.xml")
        for row in declarations(apk.replace("\\", "/"), xml):
            rows.append("\t".join(v or "-" for v in row))
    print(len(files), "APKs", len(rows) - 1, "declarations")
    return ("\n".join(rows) + "\n").encode("utf-8")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("image", type=Path)
    cli.add_argument("--sevenzip", default="7z")
    dest = cli.add_mutually_exclusive_group(required=True)
    dest.add_argument("--write", type=Path)
    dest.add_argument("--verify", type=Path)
    args = cli.parse_args()
    content = report(args.image, args.sevenzip)
    if args.write:
        with args.write.open("xb") as output:
            output.write(content)
    elif args.verify.read_bytes().replace(b"\r\n", b"\n") != content:
        cli.error("Component inventory mismatch")


if __name__ == "__main__":
    main()
