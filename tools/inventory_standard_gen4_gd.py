"""Read-only inventory of the Korean standard Gen4 GD package. No updater code is executed."""
from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path, PureWindowsPath
import os
import stat
import struct
import zipfile
import zlib

MANIFEST = "The_New_i30_BlueLink.ver"
MANIFEST_HASH = "1f5895339cd089d5f85604ad6abdcbd1c7e9ce30f4dd18e9165467163080fb01"
VERSION = "ST.GD.KOR.E553.251022"


def references(root: Path) -> dict[str, tuple[int, int]]:
    manifest = (root / MANIFEST).read_bytes()
    if sha256(manifest).hexdigest() != MANIFEST_HASH:
        raise ValueError("Unknown manifest")
    header, *rows = manifest.decode("utf-8").splitlines()
    if header != f"+|24059|{VERSION}|HM|The_New_i30_BlueLink|251|1":
        raise ValueError("Wrong version or incomplete package")
    expected = {}
    for row in rows:
        directory, name, _, crc, length, status = row.split("|")
        path = PureWindowsPath(directory, name)
        rel = "/".join(path.parts[1:])
        if (path.parts[0] != "The_New_i30_BlueLink" or ".." in path.parts or
                rel in expected or status != "1"):
            raise ValueError(f"Unexpected entry {path}")
        expected[rel] = int(length), int(crc) & 0xffffffff
    if len(expected) != 305:
        raise ValueError("Expected 305 payload entries")
    return expected


def scan(root: Path):
    for parent, dirs, names in os.walk(root, onerror=raise_io):
        for name in dirs + names:
            path = Path(parent) / name
            st = path.lstat()
            if stat.S_ISLNK(st.st_mode) or getattr(st, "st_file_attributes", 0) & 0x400:
                raise ValueError(f"Link in package {path}")
            if stat.S_ISREG(st.st_mode):
                yield path.relative_to(root).as_posix(), path


def raise_io(exc):
    raise exc


def inventory(root: Path) -> bytes:
    files = dict(scan(root))
    expected = references(root)
    if set(files) != set(expected) | {MANIFEST}:
        raise ValueError("Extra or missing files")
    result = ["path\tbytes\tsha256\tcrc32"]
    for name, p in sorted(files.items()):
        h = sha256()
        count = crc = 0
        before = p.stat()
        with p.open("rb") as stream:
            while block := stream.read(1024 * 1024):
                count += len(block)
                h.update(block)
                crc = zlib.crc32(block, crc)
        if before.st_mtime_ns != p.stat().st_mtime_ns or before.st_size != count:
            raise ValueError(f"File changed during check {name}")
        if name == MANIFEST:
            if h.hexdigest() != MANIFEST_HASH:
                raise ValueError("Manifest changed")
        elif expected[name] != (count, crc):
            raise ValueError(f"Size or CRC mismatch {name}")
        result.append(f"{name}\t{count}\t{h.hexdigest()}\t{crc:08x}")
    return ("\n".join(result) + "\n").encode("utf-8")


def image_info(root: Path):
    with zipfile.ZipFile(root / "update/system/update.zip") as archive:
        with archive.open("system.img") as stream:
            first = stream.read(4096)
            if first[1080:1082] != b"\x53\xef":
                raise ValueError("Unexpected superblock")
            blocks, = struct.unpack_from("<I", first, 1028)
            shift, = struct.unpack_from("<I", first, 1048)
            if shift > 6 or blocks * (1024 << shift) != archive.getinfo("system.img").file_size:
                raise ValueError("Image geometry mismatch")
            h = sha256(first)
            while data := stream.read(1024 * 1024):
                h.update(data)
            print("system.img", h.hexdigest(), blocks, 1024 << shift, first[1144:1160].rstrip(b"\0"))
        with archive.open("META-INF/com/google/android/update-binary") as stream:
            header = stream.read(20)
            if header[:6] != b"\x7fELF\x01\x01" or header[18:20] != b"\x28\x00":
                raise ValueError("Expected ELF32 little-endian ARM")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    dest = parser.add_mutually_exclusive_group(required=True)
    dest.add_argument("--write", type=Path, help="New inventory outside the package")
    dest.add_argument("--verify", type=Path, help="Existing checked-in inventory")
    args = parser.parse_args()
    root = args.package.resolve(strict=True)
    report = inventory(root)
    image_info(root)
    if args.write:
        if args.write.resolve().is_relative_to(root):
            parser.error("Refusing to write into the package")
        with args.write.open("xb") as target:
            target.write(report)
    elif args.verify.read_bytes().replace(b"\r\n", b"\n") != report:
        parser.error("SHA-256 inventory does not match")
    print("306 files, 305 payload CRCs, inventory SHA-256", sha256(report).hexdigest())


if __name__ == "__main__":
    main()
