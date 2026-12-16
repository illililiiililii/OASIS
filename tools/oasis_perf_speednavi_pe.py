"""Inspect a local PE read-only; do not copy or publish the executable."""
import argparse
import hashlib
import json
from pathlib import Path

import pefile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('file', type=Path)
    args = parser.parse_args()
    data = args.file.read_bytes()
    pe = pefile.PE(data=data, fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
    result = {'sha256': hashlib.sha256(data).hexdigest(), 'size': len(data),
              'machine': hex(pe.FILE_HEADER.Machine), 'subsystem': pe.OPTIONAL_HEADER.Subsystem,
              'imported_dlls': [x.dll.decode('ascii', 'replace') for x in getattr(pe, 'DIRECTORY_ENTRY_IMPORT', [])],
              'speednavi_ascii_literal': b'speednavi' in data.lower(),
              'speednavi_utf16le_literal': 'speednavi'.encode('utf-16le') in data.lower()}
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
