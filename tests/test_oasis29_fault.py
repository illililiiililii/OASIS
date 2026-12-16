"""OASIS virtual MMC. Preserve the first source failure even after a retry."""
from io import BytesIO
import tempfile
import unittest
from gd13my_mmio import ReadOnlyHsMmc


class Faults(unittest.TestCase):
    def test_error_path(self):
        for cmd,count in ((17,1),(18,2)):
            for kind in ('host','short'):
                with self.subTest(command=cmd,kind=kind), tempfile.TemporaryFile() as src:
                    src.write(b'a'*1024)
                    src.flush()
                    card=ReadOnlyHsMmc(src)
                    card.state=4
                    card.write(0x104,4,512|(count<<16))
                    flags=(cmd<<24)|(1<<21)|1
                    card.write(0x10c,4,flags)
                    self.assertTrue(card.payload and card.dma_enabled)
                    card.write(0x130,4,0xffffffff)

                    class Error(BytesIO):
                        def read(self,n):
                            raise OSError(5,'isolated host read error')

                    if kind=='host':
                        card.image=Error()
                        with self.assertRaises(OSError):
                            card.write(0x10c,4,flags)
                        self.assertEqual(card.read(0x130,4),0)
                    else:
                        card.image=BytesIO(b'x')
                        card.write(0x10c,4,flags)
                        self.assertEqual(card.read(0x130,4),card.CC|card.DTO|card.ERRI)
                    fault=(cmd,0,count,kind,5 if kind=='host' else 1)
                    self.assertEqual(card.first_backing_error,fault)
                    self.assertFalse(card.dma_enabled or card.payload or card.overlay)
                    card.write(0x10,4,2)
                    card.state=4
                    card.image=src
                    card.write(0x104,4,512|(count<<16))
                    card.write(0x10c,4,flags)
                    self.assertEqual(card.payload,b'a'*(count*512))
                    self.assertEqual(card.first_backing_error,fault)

    def test_protected_response_and_data(self):
        with tempfile.TemporaryFile() as f:
            f.write(b'a'*512)
            f.flush()
            for mask,enable,signal,rsp in ((0,1,1,2),(1,0,1,2),(1,1,0,2),(1,1,1,2),
                                           (1,1,1,3),(1,1,1,0),(1,1,1,1)):
                with self.subTest(mask=mask,enable=enable,signal=signal,rsp=rsp):
                    c=ReadOnlyHsMmc(f)
                    c.state=4
                    c.write(0x024,4,mask<<26)
                    c.write(0x134,4,enable*(c.CERR|c.BADA))
                    c.write(0x138,4,signal*(c.CERR|c.BADA))
                    c.write(0x10c,4,(24<<24)|(1<<21)|(rsp<<16))
                    status=lambda: c.read(0x130,4)
                    error=bool(enable and mask and rsp in (2,3))
                    self.assertEqual(status(),c.CC|((c.CERR|c.ERRI) if error else 0))
                    self.assertEqual(c.irq_pending(),bool(signal and error))
                    c.write(0x130,4,c.CC|c.ERRI)
                    self.assertEqual(status(),c.CERR|c.ERRI if error else 0)
                    c.write(0x120,4,123)
                    c.write(0x130,4,c.CERR)
                    self.assertEqual(status(),c.BADA|c.ERRI if enable else 0)
                    self.assertEqual(c.irq_pending(),bool(enable and signal))
                    c.write(0x130,4,c.BADA)
                    self.assertFalse(status() or c.irq_pending() or c.overlay)
                    self.assertIsNone(c.write_lba)
                    self.assertEqual(c.read(0x120,4),0)
