"""PC .061 exact-site guards for stock and the two A010 AV images."""
from hashlib import sha256
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from check89_path import Dispatch, SITES89, pin, STOCK, BASE, AV, APP
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R4


class DispatchTests(unittest.TestCase):
    def test_owner_and_signature(self):
        curr={}
        out=[]
        cpu=SimpleNamespace(hook_add=lambda *a,**kw:None,reg_read=lambda k:curr.get(k,0))
        g=SimpleNamespace(reverse64=True,stack80=None,owner80=7,complete89=set(),cpu=cpu,sites80={},
                          clock_units=3,gc89=SimpleNamespace(read=lambda a,n:bytes.fromhex(SITES89[a])),
                          log79=lambda kind,**kw:out.append(kw['pc']))
        with self.assertRaises(ValueError):pin({APP:bytes(32)})
        with patch('check89_path.owner_token',return_value=123) as token:
            for key in (STOCK,BASE,AV):
                g.stack80=None
                out.clear()
                d=Dispatch(g,{APP:bytes.fromhex(key)})
                d.fill(cpu)
                self.assertEqual(g.stack80,0 if key==AV else None)
                def enter(a,good=True):
                    d.enter(cpu,a,4,bytes.fromhex(SITES89[a]) if good else bytes(12))
                curr[UC_ARM_REG_R0]=curr[UC_ARM_REG_R4]=8
                enter(0x534e0)
                enter(0x5351c)
                curr[UC_ARM_REG_R0]=curr[UC_ARM_REG_R4]=7
                enter(0x26c24)
                enter(0x5351c,False)
                enter(0x5351c)
                token.return_value=456
                enter(0x26c24)
                token.return_value=123
                enter(0x26c24)
                enter(0x26c28)
                enter(0x53520)
                enter(0x26c24)
                self.assertEqual(out,['0x5351c','0x26c24','0x26c28','0x53520'])

    def test_one_show_message(self):
        from check89_path import dispatch
        def call(kind,tid=1):
            return dict(pc='0x534e0',args=[9,29,kind],thread=tid,owner=9)
        self.assertEqual(dispatch([call(3),call(4)])[0],call(4))
        for bad in ([call(3)], [call(4),call(4)], [call(4),call(3)], [call(3,2),call(4)]):
            with self.assertRaises((ValueError,AssertionError)):
                dispatch(bad)

    def test_private_files(self):
        from check89_factory_cycle import selection, read, app_files
        from check79_media import stock_data
        import pefile
        files=stock_data()[0]
        cases=[(STOCK,files["GDdmedia.exe"])]
        for key,code in [(False,BASE),(True,AV)]:
            _,folders,_,pins,_=selection(key)
            image=read(folders[0]/'USB/GD13MY',pins[0])
            cases.append((code,next(b for k,b in app_files(*image) if k.casefold()==APP)))
        for code,b in cases:
            self.assertEqual(sha256(b).hexdigest(),code)
            obj=pefile.PE(data=b,fast_load=True)
            blob=obj.get_memory_mapped_image()
            sites=SITES89|{0x78d38:pin({APP:sha256(b).digest()})}
            for pc,s in sites.items():
                a=pc-obj.OPTIONAL_HEADER.ImageBase
                self.assertEqual(blob[a:a+12],bytes.fromhex(s))
