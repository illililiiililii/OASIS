import unittest
from types import SimpleNamespace
from collections import Counter
from oasis64_stages import Stages, ROW, analyze


class Timing(unittest.TestCase):
    def sample(self):
        m=SimpleNamespace(stats=Counter(),clock=lambda:123,note=lambda *a:None)
        st=Stages(m)
        m.note(1,4,0,1382)
        m.stats['music_data']+=1
        for mark in [(74,4,0,1382),(11,4,4096,5),(70,4,32772,6),(71,4,28,6),(2,4,32772,0),
                     (64,1,512,4),(65,1,512,512),(68,4,30,30),(69,4,1382,0),(1,4,0,1382)]:
            m.note(*mark)
        return list(ROW.iter_unpack(st.data[:st.used]))

    def test_same_epoch(self):
        rows=self.sample()
        self.assertEqual(analyze(rows)['aac'][0],1)
        for r in [(1,4,0x8002,0),(3,4,32772,0),(77,1,0,0)]:
            with self.assertRaises(ValueError):
                analyze(rows[:3]+[(rows[2][0],123,*r,1,0)]+rows[3:])

    def test_monitor_preserves_results(self):
        m=SimpleNamespace(stats=Counter(),clock=lambda:100,note=lambda *a:None)
        port=SimpleNamespace(backend=SimpleNamespace(invoke=lambda f:f()))
        st=Stages(m)
        st.watch(port)
        def read():
            return bytes(512)
        self.assertEqual(port.backend.invoke(read),bytes(512))
        def write():
            raise TimeoutError()
        with self.assertRaises(TimeoutError):
            port.backend.invoke(write)
        self.assertEqual([r[2] for r in ROW.iter_unpack(st.data[:st.used])],[75,76,75,77])


    def test_arm_marker_after_translation(self):
        from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
        from unicorn.arm_const import UC_ARM_REG_LR
        from oasis50_audio import AudioMonitor, MARK
        # Like a version transfer executing before the first clock callback.
        u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
        u.mem_map(0x1000,4096)
        u.mem_write(0x1080,MARK)
        u.reg_write(UC_ARM_REG_LR,0x1200)
        u.emu_start(0x1080,0x1200)
        calls=[]
        m=SimpleNamespace(bound=False,lr=0x200,marker=0x80,clock_code=b'test',
                          stages64=True,observe=lambda *args:calls.append(1))
        u.mem_write(0x11f8,b'test')
        AudioMonitor.install(m,u,0x1200,u.mem_read)
        u.emu_start(0x1080,0x1200)
        self.assertEqual(calls,[1])
