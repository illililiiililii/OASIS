"""Projection regressions with isolated CE leases, no handset or DSP."""
from array import array
from hashlib import sha256
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory
import unittest

import test_ce_audio_preemption as arm


@unittest.skipUnless(arm.CC.is_file(), 'ARM GNU compiler required')
class Resume61(unittest.TestCase):
    def test_stale_window_without_renewal(self):
        for case in (0,1):
            with self.subTest(case=case):
                arm.AudioPreemption.run_arm(self,'ce_resume61.c',f'-DCASE61={case}')

    def test_fresh_barrier_and_fail_closed(self):
        for case in range(12):
            with self.subTest(case=case):
                arm.AudioPreemption.run_arm(self,'ce_resume61.c',f'-DCASE61={case}','-DOASIS_RESUME61')

    def test_peer_release_and_transient_then_gain(self):
        for case in (1, 2, 3, 4, 10, 11):
            with self.subTest(case=case):
                arm.AudioPreemption.run_arm(self, 'ce_resume61.c', f'-DCASE61={case}',
                                             '-DOASIS_RESUME61', '-DOASIS_PEER70')

    def test_late_start_requires_retained_picture(self):
        for case in (71, 72, 73, 74):
            with self.subTest(case=case):
                arm.AudioPreemption.run_arm(self, 'ce_resume61.c', f'-DCASE61={case}',
                                             '-DOASIS_RESUME61', '-DOASIS_PEER70',
                                             '-DTEST_LATE71', '-DOASIS_LATE71')

    def test_late_start_with_arm_lc(self):
        self.run_lc('-DOASIS_PEER70', '-DTEST_LATE71', '-DOASIS_LATE71')

    def test_peer_with_arm_lc(self):
        self.run_lc('-DOASIS_PEER70')

    def test_projection_with_arm_lc(self):
        self.run_lc()

    def run_lc(self, *flags, sat84=False):
        from verify_ff10 import WORK
        from oasis50_compare import wrap, packets
        from oasis50_dll import Library
        import av

        path = WORK/('astra84/sat84' if sat84 else 'astra50/prepared')/'i30lc50.dll'
        if not path.is_file():
            self.skipTest('local AAC ARM fixture required')
        self.assertEqual(sha256(path.read_bytes()).hexdigest(),
                         '05aeb401263fac2bb639cd1502ceccf2bcc1b2fc199de7b12d9c18396f0365c9' if sat84 else
                         'a4368089f10f1573046e8ef1a26c09db4cc9b27b942b6e7685948f6d620ab6a0')
        au = bytes(list(packets())[3])
        ref = av.CodecContext.create('aac_fixed','r')
        ref.extradata = bytes.fromhex('1190')
        frame, = ref.decode(av.Packet(au))
        expected = [x >> 16 for pair in zip(*(array('i',bytes(p)) for p in frame.planes))
                    for x in pair][:2048]
        self.assertTrue(any(expected))

        with TemporaryDirectory() as tmp:
            elf = Path(tmp)/'resume61.elf'
            binary = elf.with_suffix('.bin')
            subprocess.run([arm.CC, '-mcpu=cortex-a8', '-marm', '-Os', '-ffunction-sections',
                            '-fdata-sections', '-fshort-wchar', '-nostartfiles',
                            '-Wl,--gc-sections,-e,exercise,-Ttext=0x10000',
                            '-DOASIS_RESUME61', '-DCASE61=1', '-DREAL_LC61', *flags,
                            arm.ROOT/'tests/ce_resume61.c', '-o', elf], check=True)
            subprocess.run([arm.CC.with_name('arm-none-eabi-objcopy.exe'), '-O', 'binary',
                            elf, binary], check=True)
            entry, = struct.unpack_from('<I',elf.read_bytes(),24)
            lc = Library(path)
            lc.cpu.mem_map(0x10000,0x100000)
            lc.cpu.mem_write(0x10000,binary.read_bytes())
            lc.sym['exercise50'] = entry
            api = struct.pack('<6I', lc.base, *(lc.sym[name+'50']
                              for name in ('start','step','stop','used')), 0)
            packet = bytes(10) + wrap(au)
            lc.cpu.mem_write(lc.buf,api)
            lc.cpu.mem_write(lc.buf+32,packet)
            self.assertEqual(lc.call('exercise',lc.buf,lc.buf+32,len(packet),lc.buf+4096), 0)
            self.assertEqual(bytes(lc.cpu.mem_read(lc.buf+4096,4096)),array('h',expected).tobytes())
            lc.detach()
            self.assertEqual((lc.reserved,lc.committed),(0,0))
