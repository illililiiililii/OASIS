"""Matched .061 candidate and selective restoration only. No emulator boot or disk write."""
from unittest import TestCase
from check89_cycle import installed_factory89, installed89
from check89_factory_cycle import check,selection,OWNED
from check89_candidate import TARGET
from check89_release_trace import prefix


class Selective(TestCase):
    def test_fixed_pairs(self):
        stock=installed_factory89(1)
        self.assertEqual(stock,installed_factory89(1,enhanced=True))
        self.assertEqual(installed89(),installed_factory89(enhanced=True))
        pairs=[]
        for flavor in (False,True):
            target=installed_factory89(enhanced=flavor)
            allowed=selection(flavor)[-1]
            patch={k:target[k] for k in allowed|OWNED}
            rollback={k:stock[k] for k in allowed}
            self.assertEqual(len(stock.keys()-allowed),107 if flavor else 113)
            self.assertEqual(TARGET in allowed,flavor)
            check(stock,target,patch,rollback,enhanced=flavor)
            with self.assertRaises(ValueError):
                check(stock,target,patch,rollback,enhanced=not flavor)
            for k in allowed:
                with self.assertRaises(ValueError):
                    check(stock,target,patch,rollback|{k:target[k]},enhanced=flavor)
                with self.assertRaises(ValueError):
                    check(stock,target,patch|{k:stock[k]},rollback,enhanced=flavor)
            for k in OWNED:
                with self.assertRaises(ValueError):
                    check(stock,target,{n:v for n,v in patch.items() if n!=k},rollback,enhanced=flavor)
            pairs.append((target,patch,rollback))
        for flavor in (False,True):
            with self.assertRaises(ValueError):
                check(stock,*pairs[int(flavor)][:2],pairs[int(not flavor)][2],enhanced=flavor)

    def test_release_cannot_address_a_different_pair(self):
        for kind in (False,True):
            work,folders,_,_,_=selection(kind)
            opts=['--stop-after','applied','--volatile-writes','--staged-usb-32k',
                  '--staged-usb',str(folders[1]),'--frame',str(work/'restore-applied/oem.png'),
                  '--ram-journal',str(work/'restore-applied/writes.bin')]
            for k in (folders[0],selection(not kind)[1][1]):
                with self.assertRaisesRegex(ValueError,'workspace binding'):prefix(opts[:5]+[str(k)]+opts[6:])

    def test_live_png_rejects_single_bit_outside_signature(self):
        from av11_cold import reference
        from check89_factory_cycle import DOC
        from gd13my_display import scanout_png
        from unittest.mock import Mock
        from PIL import Image
        src=DOC/'oasis89/menu-factory89.png'
        with Image.open(src) as image:
            pixels=bytearray(image.tobytes())
        live=Mock()
        for corrupt in (False,True):
            if corrupt:pixels[-1]^=1
            live.read_bytes.return_value=scanout_png(800,480,b'P6\n800 480\n255\n'+pixels)
            if corrupt:
                with self.assertRaises(ValueError):reference('factory89',live)
            else:
                self.assertEqual(reference('factory89',live),reference('factory89',src))

    def test_compact_retains_only_matching_contents(self):
        original=installed_factory89(1)
        normal=installed_factory89(enhanced=True)
        slim=installed_factory89(enhanced='compact')
        self.assertEqual({n for n,v in normal.items() if v!=slim[n]},{TARGET})
        names=selection('compact')[-1]
        self.assertEqual(selection('compact')[1][1],selection(True)[1][1])
        def run(data,flavor):
            check(original,data,{k:data[k] for k in names|OWNED},
                  {k:original[k] for k in names},enhanced=flavor)
        run(slim,'compact')
        with self.assertRaises(ValueError):run(normal,'compact')
        with self.assertRaises(ValueError):run(slim,True)
        with self.assertRaises(ValueError):selection('unknown')
