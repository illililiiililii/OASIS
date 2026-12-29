"""Exact PE shape for the disconnected owner-only AAC test build."""
import pefile


def fixed_extent(raw):
    if not __debug__ or len(raw) != 258048:
        raise ValueError('unexpected PC90 image')
    with pefile.PE(data=raw, fast_load=True) as p:
        assert p.FILE_HEADER.Machine == 0x1c2 and p.OPTIONAL_HEADER.SizeOfImage == 274432
        assert p.OPTIONAL_HEADER.FileAlignment == 512 and not p.get_overlay()
        names = (b'.text', b'.rdata', b'.idata', b'.data', b'.edata', b'.reloc')
        assert tuple(s.Name.rstrip(b'\0') for s in p.sections) == names
        assert [s.SizeOfRawData for s in p.sections] == [211968,40960,1024,512,512,2048]
        assert max(s.PointerToRawData+s.SizeOfRawData for s in p.sections) == len(raw)
        assert not p.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size
        result = raw + bytes(512)
        with pefile.PE(data=result, fast_load=True) as q:
            assert q.get_overlay() == bytes(512)
            assert p.get_memory_mapped_image() == q.get_memory_mapped_image()
        return result
