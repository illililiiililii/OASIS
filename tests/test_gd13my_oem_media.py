from contextlib import ExitStack
from hashlib import sha256
from importlib.util import find_spec
import json
from pathlib import Path
from struct import pack, pack_into, unpack_from
from tempfile import TemporaryDirectory
import sys
from threading import Event
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from view_gd13my import DISK_START_LBA, NAVIGATION_MENU_ACK, WindowedRun

if find_spec('pyfatfs') is not None:
    from audit_gd13my_fat16_recovery import audit_allocation, audit_geometry
    from audit_gd13my_oem_app import av_layout, fat32_inventory, verify_allocation
    from gd13my_usb_32k import staged_usb_32k
    from stage_gd13my_media import inventory, verify_copy, verify_pinned_manifest
    from verify_gd13my_oem_media import (AppSnapshots, OemMediaRun, installer_stage_passed, read_partition_journal,
                                        read_recovery_journal, read_recovery_series, read_update_journal)
else:
    OemMediaRun = None


@unittest.skipIf(OemMediaRun is None, 'Requires the OEM bench PyFatFS dependency')
class OemMediaRunTests(unittest.TestCase):
    def test_av_extent_gate(self):
        with self.assertRaises(ValueError):
            av_layout(iter(()))
        self.assertEqual(av_layout(range(14812, 167579)),
                         dict(clusters=152767, breaks=0, contiguous=True))
        self.assertEqual(av_layout(iter((393214, 393215, 3, 5, 6))),
                         dict(clusters=5, breaks=2, contiguous=False))

    def test_app_snapshots_capture_completed_blocks_at_separate_boundaries(self):
        with TemporaryDirectory() as folder:
            directory = Path(folder)
            card = Mock(write_outcomes={'completed': 20}, overlay={10: b'a' * 512})
            capture = AppSnapshots(directory, card)
            capture.poll(1)
            capture.checkpoint('app_member_dispatch', {'ticks': 2})
            card.write_outcomes['completed'] += 1024
            capture.poll(3)
            card.overlay[10] = b'b' * 512
            capture.checkpoint('component_cleanup', {'ticks': 4})
            self.assertEqual((directory / 'partial-app.bin').read_bytes(), pack('<I', 10) + b'a' * 512)
            self.assertEqual((directory / 'before-marker-removal.bin').read_bytes(),
                             pack('<I', 10) + b'b' * 512)

    def test_panel_attachment_is_deferred_and_only_runs_once(self):
        run = OemMediaRun.__new__(OemMediaRun)
        run.attach_with_panel = True
        run.usb_attached_ticks = None
        run.usb = Mock(high_speed=True)
        run.ui_commands = []
        run.clock_ticks = lambda: 150
        run.usb.controller.set_cable.assert_not_called()
        run.send_panel_command(['usb', 'attach'])
        self.assertEqual(run.usb_attached_ticks, 150)
        run.usb.controller.set_cable.assert_called_once_with(True, high_speed=True)
        with self.assertRaises(ValueError):
            run.send_panel_command(['usb', 'attach'])

    def test_staged_media_readback_rejects_changed_bytes_and_extra_files(self):
        with TemporaryDirectory() as folder:
            usb = Path(folder)
            stock = usb / 'install.exe'
            stock.write_bytes(b'stock')
            expected = inventory(usb)
            self.assertEqual(verify_copy(usb, expected), 1)
            stock.write_bytes(b'error')
            with self.assertRaisesRegex(ValueError, 'install.exe'):
                verify_copy(usb, expected)
            stock.write_bytes(b'stock')
            (usb / 'extra.bin').write_bytes(b'extra')
            with self.assertRaisesRegex(ValueError, 'extra.bin'):
                verify_copy(usb, expected)

    def test_pinned_hold_manifest_rejects_changed_hash_role_and_incomplete_media(self):
        row = {'bytes': 1, 'sha256': sha256(b'x').hexdigest()}
        required = ('install.exe', 'gd13my/app.hdr', 'gd13my/app.spd.000', 'gd13my/install.ini')
        files = dict.fromkeys(required, row) | {f'data/{index}.bin': row for index in range(40)}
        install = {'model': 'GD13MY.KOR.SOP.00.061', 'mode': 'install',
                   'installation_status': 'HOLD', 'files': files}
        raw = json.dumps(install).encode()
        pin = sha256(raw).hexdigest()
        self.assertEqual(verify_pinned_manifest(raw, 'install', pin), files)
        with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
            verify_pinned_manifest(raw + b' ', 'install', pin)
        with self.assertRaisesRegex(ValueError, 'role'):
            verify_pinned_manifest(raw, 'recovery', pin)
        for changes, error in (
            ({'model': 'GD14MY'}, 'model'),
            ({'installation_status': 'READY'}, 'installation status'),
            ({'files': {}}, 'Incomplete'),
            ({'files': {k: v for k, v in files.items() if k != 'data/0.bin'} | {'tfat16.exe': row}},
             'Recovery entries'),
        ):
            modified = json.dumps(install | changes).encode()
            with self.subTest(changes=changes.keys()), self.assertRaisesRegex(ValueError, error):
                verify_pinned_manifest(modified, 'install', sha256(modified).hexdigest())

    def test_usb_extent_rejects_short_or_invalid_reads(self):
        from gd13my_usb_32k import FileExtent
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as folder:
            file=Path(folder)/'source'
            file.write_bytes(b'01234567')
            with file.open('r+b',buffering=0) as writer:
                with self.assertRaisesRegex(ValueError,'read-only'):
                    FileExtent(writer,8)
                with file.open('rb',buffering=0) as f:
                    with self.assertRaises(ValueError):
                        FileExtent(f,9)
                    extent=FileExtent(f,8)
                    self.assertEqual(extent[5:8], b'567')
                    self.assertEqual(extent[0:2], b'01')
                    for key in (slice(-1,2),slice(3,2),slice(None,4),slice(0,9)):
                        with self.assertRaises(ValueError):
                            extent[key]
                    writer.truncate(4)
                    with self.assertRaisesRegex(OSError,'Short staged'):
                        extent[2:8]

    def test_32k_reserved_entries_at_16gib_boundary(self):
        from gd13my_usb_32k import empty_volume
        from struct import unpack_from

        with TemporaryDirectory() as folder:
            carrier = Path(folder)/'synthetic.img'
            mbr = bytearray(512)
            mbr[450] = 12
            mbr[510:] = bytes.fromhex('55aa')
            for sectors, expected in ((33554432, 4096), (33554368, 4095)):
                pack_into('<II', mbr, 454, 2048, sectors)
                carrier.write_bytes(mbr)
                size = SimpleNamespace(st_size=(2048 + sectors)*512)
                with carrier.open('rb') as source, patch('gd13my_shell_recovery_usb.fstat', return_value=size):
                    metadata, offset, clusters = empty_volume(source)
                fat, = unpack_from('<I', metadata, offset + 36)
                self.assertEqual(fat, expected)
                self.assertEqual(clusters, (sectors - 32 - 2*fat)//64)
                self.assertLessEqual(clusters + 2, fat * 128)
                self.assertEqual(metadata[offset:offset+512], metadata[offset+3072:offset+3584])

    def test_32k_virtual_media_has_one_read_only_partition_and_verified_payload(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            tree = root / 'USB' / 'GD13MY'
            tree.mkdir(parents=True)
            member = tree / 'APP.spd.000'
            member.write_bytes(bytes(range(251)) * 173)
            (root / 'manifest.json').write_text(json.dumps({'files': inventory(root / 'USB')}))
            start, sectors = 2048, 6 * 1024 * 1024
            mbr = bytearray(512)
            mbr[450] = 0x0c
            pack_into('<II', mbr, 454, start, sectors)
            mbr[510:] = b'\x55\xaa'
            carrier = root / 'carrier.img'
            carrier.write_bytes(mbr)
            size = SimpleNamespace(st_size=(start + sectors) * 512)
            with (carrier.open('rb') as source, patch('gd13my_usb_32k.fstat', return_value=size),
                  patch('gd13my_shell_recovery_usb.fstat', return_value=size), ExitStack() as stack):
                usb, stats = staged_usb_32k(source, root, stack)
                self.assertEqual((stats['files_verified'], stats['partition_count'], stats['cluster_bytes']),
                                 (1, 1, 32768))
                usb.seek(start * 512)
                bpb = usb.read(512)
                self.assertEqual(bpb[13], 64)
                usb.seek((start + 6) * 512)
                self.assertEqual(usb.read(512), bpb)
                usb.seek((start + 1) * 512)
                info = usb.read(512)
                self.assertEqual(info[:4], b'RRaA')
                self.assertEqual(info[484:488], b'rrAa')
                self.assertEqual(info[496:508], bytes(12))
                self.assertEqual(info[508:], bytes.fromhex('000055aa'))
                usb.seek((start + 7) * 512)
                self.assertEqual(usb.read(512), info)
                fat_bytes = unpack_from('<I', bpb, 36)[0] * 512
                usb.seek((start + 32) * 512)
                self.assertEqual(usb.read(fat_bytes), usb.read(fat_bytes))
                self.assertFalse(usb.writable())
            member.write_bytes(b'X' * member.stat().st_size)
            with (carrier.open('rb') as source, patch('gd13my_usb_32k.fstat', return_value=size),
                  patch('gd13my_shell_recovery_usb.fstat', return_value=size), ExitStack() as stack):
                with self.assertRaisesRegex(ValueError, 'readback failed'):
                    staged_usb_32k(source, root, stack)

    def test_preparation_requires_both_micom_returns(self):
        trace = {'files_verified': {}, 'prepare_after_checks': {}, 'handoff_second_send': {},
                 'handoff_first_return': {'r0': '0x1'}}
        report = {'stop': 'guest_stopped', 'media': {'write_outcomes': {'started': 1, 'completed': 1}},
                  'native_installer': trace}
        self.assertFalse(installer_stage_passed('prepared', report))
        trace['handoff_second_return'] = {'r0': '0x0'}
        self.assertFalse(installer_stage_passed('prepared', report))
        trace['handoff_second_return']['r0'] = '0x1'
        self.assertTrue(installer_stage_passed('prepared', report))
        report['first_backing_error'] = [18, 42, 2, 'short', 512]
        self.assertFalse(installer_stage_passed('prepared', report))

    def test_completion_branch_does_not_hide_failed_marker_removal(self):
        report = {'stop': 'guest_stopped', 'media': {'write_outcomes': {'started': 10, 'completed': 10}},
                  'native_installer': {
            'apply_completion_status': {}, 'apply_common_return_one': {'r0': '0x1'},
            'marker_delete_return': {'r0': '0x0'}}}
        self.assertFalse(installer_stage_passed('applied', report))
        report['native_installer']['marker_delete_return']['r0'] = '0x1'
        self.assertFalse(installer_stage_passed('applied', report))
        report['native_installer']['app_member_dispatch'] = {}
        self.assertFalse(installer_stage_passed('applied', report))
        report['native_installer']['app_header_md5_ok'] = {}
        self.assertTrue(installer_stage_passed('applied', report))
        for line in ('[DoDiskWrite] Disk write error(4098, 1) = 0x800003ec',
                     '[DoDiskWrite] Write failed! argument nStartSecNo = 4113'):
            report['serial'] = [line]
            self.assertFalse(installer_stage_passed('applied', report))
        from gd13my_mmio import DebugUart
        uart = DebugUart(trace_limit=8)
        for byte in b'starting trace\n[DoDiskWrite] Disk write error(4098, 1) = 0x800003ec\r\n':
            uart.write(0, 1, byte)
        self.assertEqual(uart.disk_write_errors, 1)
        report['serial'] = uart.output.decode().splitlines()
        report['disk_write_errors'] = uart.disk_write_errors
        self.assertFalse(installer_stage_passed('applied', report))
        report['disk_write_errors'] = 0
        self.assertFalse(installer_stage_passed('unknown', report))
        report['media']['write_outcomes']['completed'] = 9
        self.assertFalse(installer_stage_passed('applied', report))
        report['media']['write_outcomes']['completed'] = 10
        report['stop'] = 'timeout'
        self.assertFalse(installer_stage_passed('applied', report))

    def test_mirror_inventory_identifies_disk_relative_lbas_without_repair(self):
        volume = bytearray((32 + 2 * 520 + 65525) * 512)
        pack_into('<HBHB', volume, 11, 512, 1, 32, 2)
        pack_into('<IIHHI', volume, 32, len(volume) // 512, 520, 0, 0, 2)
        volume[510:512] = bytes.fromhex('55aa')
        self.assertTrue(fat32_inventory(volume, 2048)['fats_equal'])
        volume[32 * 512 + 127 * 4] = 1
        volume[(32 + 520 + 16) * 512] = 2
        result = fat32_inventory(volume, 2048)
        self.assertFalse(result['fats_equal'])
        self.assertEqual(result['first_last_different_entries'], [127, 2048])
        self.assertEqual(result['first_copy_different_lbas'], [2080, 2096])
        self.assertEqual(volume[32 * 512 + 127 * 4], 1)
        self.assertEqual(volume[(32 + 520 + 16) * 512], 2)
        pack_into('<H', volume, 40, 0x81)
        with self.assertRaises(ValueError):
            fat32_inventory(volume, 2048)

    def test_identical_fats_are_not_sufficient_for_clean_allocation(self):
        fs = Mock()
        fs.fs.root_dir.get_cluster.return_value = 2
        fs.walk.dirs.return_value = []
        fs._get_dir_entry.return_value.get_cluster.return_value = 3
        fs.fs.get_cluster_chain.side_effect = lambda n: [n]
        fs.fs.fat = [0, 0, 0xfffffff, 0xfffffff, 0]
        self.assertEqual(verify_allocation(fs, ['/x'], 3), 2)
        fs.fs.fat[4] = 0xfffffff
        with self.assertRaisesRegex(ValueError, '1 unowned'):
            verify_allocation(fs, ['/x'], 3)
        with self.assertRaisesRegex(ValueError, 'shared'):
            verify_allocation(fs, ['/x', '/y'], 3)

    def test_settings_journal_rejects_torn_duplicate_or_outside_records(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.bin'
            data = b'S' * 512
            first = pack('<I', 100) + data
            second = pack('<I', 102) + data
            path.write_bytes(first + second)
            self.assertEqual(read_partition_journal(path, 100, 102), {100: data, 102: data})
            for invalid in (first + second[:-1], first * 2, second + first, pack('<I', 99) + data,
                            pack('<I', 103) + data):
                with self.subTest(length=len(invalid)):
                    path.write_bytes(invalid)
                    with self.assertRaises(ValueError):
                        read_partition_journal(path, 100, 102)

    def test_incomplete_inventory_is_not_terminal(self):
        for final in (b'GD13MY 57 files match, unit unknown, HOLD',b'GD13MY inventory rejected, HOLD'):
            run=OemMediaRun.__new__(OemMediaRun)
            run.ui_commands,run.ui_replay,run.ui_control=[],(),None
            run.stop_at_installer=None
            run.uart=SimpleNamespace(output=bytearray(b'GD13MY inventory only, unit unknown, HOLD\r\n'))
            run.send_panel_command=Mock()
            run.inventory_cursor=0
            self.assertFalse(run.service_panel())
            run.uart.output.extend(final[:-1])
            self.assertFalse(run.service_panel())
            run.send_panel_command.assert_not_called()
            run.uart.output.extend(final[-1:])
            self.assertFalse(run.service_panel())
            run.uart.output.extend(b'\r')
            self.assertFalse(run.service_panel())
            run.send_panel_command.assert_not_called()
            run.uart.output.extend(b'\n')
            self.assertTrue(run.service_panel())
            run.send_panel_command.assert_called_once_with(['stop'])

    def test_inventory_stop_ignores_extra_text_on_the_terminal_line(self):
        run = OemMediaRun.__new__(OemMediaRun)
        run.ui_commands, run.ui_replay, run.ui_control = [], (), None
        run.stop_at_installer = None
        final = b'GD13MY 57 files match, unit unknown, HOLD'
        run.uart = SimpleNamespace(output=bytearray(b'echo: ' + final + b'\r\n' + final + b' (preview)\r\n'))
        run.send_panel_command = Mock()
        run.inventory_cursor = 0
        self.assertFalse(run.service_panel())
        run.send_panel_command.assert_not_called()
        run.uart.output.extend(final + b'\r\n')
        self.assertTrue(run.service_panel())
        run.send_panel_command.assert_called_once_with(['stop'])

    def test_handoff_can_finish_when_guest_ticks_stop_advancing(self):
        run = OemMediaRun.__new__(OemMediaRun)
        run.ui_commands, run.ui_replay, run.ui_control = [], (), None
        trace = {}
        run.stop_at_installer = trace, 'handoff_second_send', 100
        run.closing = Event()
        run.clock_ticks = lambda: 51
        run.idle_blocked = True
        run.service_panel()
        self.assertFalse(run.closing.is_set())

        trace['handoff_second_send'] = {'ticks': 50}
        run.idle_blocked = False
        run.service_panel()
        self.assertFalse(run.closing.is_set())
        run.idle_blocked = True
        run.service_panel()
        self.assertTrue(run.closing.is_set())

    def test_recovery_journal_only_replays_disk_a_and_its_mbr_entry(self):
        original = bytearray(512)
        original[510:] = b'\x55\xaa'
        pack_into('<II', original, 454, 8, 20)
        pack_into('<II', original, 470, 28, 20)
        recovered = bytearray(original)
        pack_into('<II', recovered, 454, 8, 19)

        def record(lba, data):
            return pack('<I', DISK_START_LBA + lba) + data

        with TemporaryDirectory() as folder:
            path = Path(folder) / 'recovery.bin'
            path.write_bytes(record(0, recovered) + record(8, bytes(512)))
            self.assertEqual(read_recovery_journal(path, original, 48)[DISK_START_LBA], recovered)
            moved = bytearray(recovered)
            pack_into('<II', moved, 454, 7, 20)
            changed_table = bytearray(recovered)
            pack_into('<I', changed_table, 470, 27)
            for invalid in (record(8, bytes(512)), record(0, moved), record(0, changed_table),
                            record(0, recovered) + record(7, bytes(512)),
                            record(0, recovered) + record(27, bytes(512)),  # old tail, outside new DiskA
                            record(0, recovered) + record(28, bytes(512))):
                path.write_bytes(invalid)
                with self.assertRaises(ValueError):
                    read_recovery_journal(path, original, 48)

    def test_strict_recovery_audit_preserves_original_geometry_on_every_attempt(self):
        media = bytearray(64 * 512)
        media[510:512] = b'\x55\xaa'
        media[450] = 6
        pack_into('<II', media, 454, 8, 40)
        pack_into('<II', media, 470, 48, 16)
        boot = bytearray(512)
        boot[510:512] = b'\x55\xaa'
        pack_into('<HBHBHH', boot, 11, 512, 1, 1, 2, 16, 40)
        pack_into('<H', boot, 22, 1)
        boot[54:62] = b'TFAT16  '
        media[8 * 512:9 * 512] = boot

        def record(lba, data):
            return pack('<I', DISK_START_LBA + lba) + data

        with TemporaryDirectory() as folder:
            source, first, retry = (Path(folder) / name for name in ('media', 'first', 'retry'))
            source.write_bytes(media)
            first.write_bytes(record(12, b'A' * 512))
            retry.write_bytes(record(13, b'B' * 512))
            report = audit_geometry(source, [first, retry], require_preserved_geometry=True)
            self.assertEqual([row['sectors'] for row in report['stages']], [40, 40])
            self.assertFalse(any(row['mbr_written'] for row in report['stages']))
            changed = bytearray(boot)
            changed[13] = 2
            compact = Path(folder) / 'compact'
            compact_image = bytearray(media[:48 * 512])
            compact_image[8 * 512:9 * 512] = changed
            compact.write_bytes(compact_image)
            retry.write_bytes(record(8, changed))
            self.assertEqual(audit_geometry(source, [retry], require_preserved_geometry=True,
                                            disk=compact)['stages'][0]['sectors_per_cluster'], 2)
            with self.assertRaisesRegex(ValueError, 'compact DiskA'):
                audit_geometry(source, [retry], require_preserved_geometry=True, disk=source)
            for data in (record(0, media[:512]), record(7, bytes(512)), record(8, changed),
                         record(48, bytes(512)), record(13, b'B' * 511), b''):
                retry.write_bytes(data)
                with self.subTest(lba=data[:4]), self.assertRaises(ValueError):
                    audit_geometry(source, [first, retry], require_preserved_geometry=True)

            shrunk_mbr = bytearray(media[:512])
            shrunk_boot = bytearray(boot)
            pack_into('<I', shrunk_mbr, 458, 39)
            pack_into('<H', shrunk_boot, 19, 39)
            retry.write_bytes(record(0, shrunk_mbr) + record(8, shrunk_boot))
            self.assertEqual(audit_geometry(source, [retry])['total_partition_bytes_lost'], 512)
            with self.assertRaises(ValueError):
                audit_geometry(source, [first, retry], require_preserved_geometry=True)

    def test_raw_fat_allocation_and_guard_intersection(self):
        root = 33 * 512
        data = root + 32 * 512
        volume = bytearray(data + 4094 * 512)
        volume[21] = 0xf8
        pack_into('<4H', volume, 512, 0xfff8, 0xffff, 3, 0xffff)
        volume[root:root + 11] = b'FIRST   BIN'
        pack_into('<HI', volume, root + 26, 2, 900)

        def check():
            return audit_allocation(volume, data, 512, 512, 16 * 512, 4032)

        result = check()
        self.assertEqual(result['owned_clusters'], 2)
        self.assertEqual(result['guard_intersections'],
                         [{'short_path': '/FIRST   BIN', 'cluster': 3, 'overlap_lbas': [4098, 4098]}])
        for tail in (0, 2, 4096, 0xfff7):
            pack_into('<H', volume, 518, tail)
            with self.subTest(tail=tail), self.assertRaises(ValueError):
                check()
        pack_into('<H', volume, 518, 0xffff)
        pack_into('<H', volume, 520, 0xffff)
        with self.assertRaisesRegex(ValueError, 'Unowned'):
            check()
        pack_into('<H', volume, 520, 0)
        volume[root + 32:root + 43] = b'SECOND  BIN'
        pack_into('<HI', volume, root + 58, 3, 388)
        with self.assertRaisesRegex(ValueError, 'shared'):
            check()

    def test_journals_refuse_ambiguous_or_out_of_image_ownership(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'overlap.bin'
            for adjacent in (0, 27, 29):
                mbr = bytearray(512)
                mbr[510:] = bytes.fromhex('55aa')
                pack_into('<II', mbr, 454, 8, 20)
                pack_into('<II', mbr, 470, adjacent, 20)
                path.write_bytes(pack('<I', DISK_START_LBA) + mbr)
                with self.subTest(adjacent=adjacent), self.assertRaises(ValueError):
                    read_recovery_journal(path, mbr, 48)
            path.write_bytes(pack('<I', DISK_START_LBA + 27) + bytes(512))
            with self.assertRaises(ValueError):
                read_update_journal(path, [{'index': 0, 'lba': [DISK_START_LBA + 8, DISK_START_LBA + 27]},
                                           {'index': 1, 'lba': [DISK_START_LBA + 27, DISK_START_LBA + 49]}])

    def test_followup_journal_excludes_mbr_and_maps(self):
        partitions = [{'index': index, 'lba': [DISK_START_LBA + x for x in bounds]} for index, bounds in
                      enumerate(((101, 119), (120, 139), (140, 159)))]
        data = bytes(512)
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'normal-update.bin'
            path.write_bytes(pack('<I', DISK_START_LBA + 105) + data + pack('<I', DISK_START_LBA + 142) + data)
            self.assertEqual(read_update_journal(path, partitions), {DISK_START_LBA + 105: data, DISK_START_LBA + 142: data})
            for lba in (100, 120, 139, 160):
                with self.subTest(lba=lba):
                    path.write_bytes(pack('<I', DISK_START_LBA + lba) + data)
                    with self.assertRaises(ValueError):
                        read_update_journal(path, partitions)

    def test_stock_relocation_is_limited_to_the_new_diska(self):
        original = bytearray(512)
        original[510:] = b'\x55\xaa'
        original[450] = 0x0c
        pack_into('<II', original, 454, 2048, 524288)
        pack_into('<II', original, 470, 526336, 20)
        relocated = bytearray(original)
        relocated[450] = 6
        pack_into('<II', relocated, 454, 1, 524287)
        boot = pack('<I', DISK_START_LBA + 1) + bytes(512)
        mbr = pack('<I', DISK_START_LBA)
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'stock-relocation.bin'
            path.write_bytes(mbr + relocated + boot)
            self.assertEqual(len(read_recovery_journal(path, original, 526356)), 2)
            path.write_bytes(mbr + relocated + boot + pack('<I', DISK_START_LBA + 524288) + bytes(512))
            with self.assertRaisesRegex(ValueError, 'outside DiskA'):
                read_recovery_journal(path, original, 526356)
            pack_into('<I', original, 470, 2000)
            pack_into('<I', relocated, 470, 2000)
            path.write_bytes(mbr + relocated + boot)
            with self.assertRaisesRegex(ValueError, 'overlaps'):
                read_recovery_journal(path, original, 526356)

    def test_recovery_series_checks_the_latest_partition_boundary(self):
        def table(length):
            mbr = bytearray(512)
            mbr[510:] = b'\x55\xaa'
            pack_into('<II', mbr, 454, 8, length)
            pack_into('<II', mbr, 470, 30, 20)
            return mbr

        with TemporaryDirectory() as folder:
            first, second = [Path(folder) / name for name in ('first.bin', 'second.bin')]
            mbr_lba = pack('<I', DISK_START_LBA)
            data_lba = pack('<I', DISK_START_LBA + 8)
            first.write_bytes(mbr_lba + table(19) + data_lba + b'a' * 512)
            second.write_bytes(mbr_lba + table(18) + data_lba + b'b' * 512)
            sectors, final = read_recovery_series([first, second], table(20), 50)
            self.assertEqual(final, table(18))
            self.assertEqual(sectors[DISK_START_LBA + 8], b'b' * 512)
            with self.assertRaisesRegex(ValueError, 'outside the original partition'):
                read_recovery_series([second, first], table(20), 50)

    def test_menu_and_disk_both_required_without_moving_first_picture_tick(self):
        run = OemMediaRun.__new__(OemMediaRun)
        run.stock_menu = {'consent_tap': 30, 'menu': 40}
        run.uart = Mock(output=NAVIGATION_MENU_ACK + b'\nCShotMngr::CreateShot(24)')
        run.display = Mock()
        run.display.scanout_matches.side_effect = [True, False, True]
        run.cold_menu_confirmed = Mock(side_effect=[False, True])
        run.clock_ticks = Mock(side_effect=[50, 70, 100])
        run.closing = Event()
        with patch.object(WindowedRun, 'publish_frame'):
            run.publish_frame()
            self.assertFalse(run.closing.is_set())
            run.publish_frame()
            self.assertFalse(run.closing.is_set())
            run.publish_frame()
            self.assertTrue(run.closing.is_set())
        self.assertEqual(run.stock_menu['menu_rendered'], 50)
        self.assertEqual(run.cold_menu_confirmed.call_count, 2)
        run.cold_menu_confirmed.assert_called_with(100)

    def test_menu_event_without_menu_pixels_does_not_finish(self):
        run = OemMediaRun.__new__(OemMediaRun)
        run.stock_menu = {'consent_tap': 30, 'menu': 40}
        run.uart = Mock(output=NAVIGATION_MENU_ACK + b'\nCShotMngr::CreateShot(24)')
        run.display = Mock()
        run.display.scanout_matches.side_effect = [False, True]
        run.clock_ticks = lambda: 50
        run.closing = Event()
        with patch.object(WindowedRun, 'publish_frame'):
            run.publish_frame()
            self.assertEqual(run.stock_menu['menu_event'], 50)
            self.assertFalse(run.closing.is_set())
            run.publish_frame()
            self.assertEqual(run.stock_menu['menu_rendered'], 50)
            self.assertTrue(run.closing.is_set())
