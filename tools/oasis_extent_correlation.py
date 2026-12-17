"""Correlate a pinned exfat extent with virtual MMC and read-only FAT geometry."""
import argparse
import json
from pathlib import Path


def correlate(probe, file_match, prior_probe):
    if (probe['input']['app_sha256'] != prior_probe['input']['app_sha256'] or
            probe['input']['disk_size'] != prior_probe['input']['disk_size']):
        raise ValueError('Image identity metadata differs')
    def event(doc, name):
        return next(e['data'] for e in doc['events'] if e['event'] == name)
    trace, mmc = event(probe, 'fat-extent-trace'), event(probe, 'mmc-read-trace')
    prior_mmc = event(prior_probe, 'mmc-read-trace')
    if (trace['errors'] or trace['dropped'] or trace['halted'] or trace['unmatched'] or trace['pending'] or
            mmc['errors'] or mmc['dropped'] or
            mmc['partitions']['mbr_sha256'] != prior_mmc['partitions']['mbr_sha256']):
        raise ValueError('Trace is incomplete or MBR differs')
    matches = [r for r in trace['records'] if r['first_cluster'] == file_match['first_cluster']]
    if len(matches) != 1:
        raise ValueError('Expected exactly one extent with the candidate starting cluster')
    extent = matches[0]
    rows = [r for r in mmc['records'] if extent['start_ticks'] <= r['ticks'] <= extent['end_ticks']]
    first, last = file_match['file_fat_sector_min'], file_match['file_fat_sector_max']
    hits = [r for r in rows if r['sectors'] == 1 and first <= r['lba'] - mmc['first_lba'] <= last]
    indices = [r['lba'] - mmc['first_lba'] for r in hits]
    return {'scope': 'extent and virtual MMC tick overlap, not direct file-handle attribution or physical IO time',
            'candidate_path': file_match['path'], 'candidate_head': file_match['first_cluster'],
            'candidate_eoc': file_match['eoc'], 'extent': extent,
            'extent_host_span_s': extent['host_end'] - extent['host_start'],
            'extent_guest_ticks': extent['end_ticks'] - extent['start_ticks'],
            'extent_last_matches_eoc': extent['last_cluster'] == int(file_match['eoc'], 16),
            'all_virtual_mmc_requests_in_extent': len(rows),
            'fat_single_sector_hits': len(hits), 'fat_unique_sectors': len(set(indices)),
            'fat_first_image_lba': indices[0] if indices else None,
            'fat_last_image_lba': indices[-1] if indices else None,
            'fat_covers_range_once_in_order': indices == list(range(first, last + 1)),
            'other_interleaved_requests': len(rows) - len(hits)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('probe', type=Path)
    parser.add_argument('file_match', type=Path)
    parser.add_argument('prior_probe', type=Path)
    args = parser.parse_args()
    load = lambda path: json.loads(path.read_text(encoding='utf8-sig'))
    print(json.dumps(correlate(load(args.probe), load(args.file_match), load(args.prior_probe)), indent=2))
