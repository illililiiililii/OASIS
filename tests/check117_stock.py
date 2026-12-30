"""Read-only .061 app inventory. Confirm the WinCE output IDs, no vehicle I/O."""
import csv
from hashlib import sha256
import json
from struct import pack,unpack_from

from check96_vehicle import INDEX,SCOPE,pefile,capstone
from oasis53_arm import stock


def review():
    if not __debug__:
        raise ValueError('require checks')
    modules=json.loads((INDEX/'symbols.json').read_bytes())['modules']
    inventory={r['path']:r['sha256'] for r in csv.DictReader(
        SCOPE.read_text(encoding='utf8').splitlines(),delimiter='\t')}
    assert len(modules)==399 and all(m['sha256']==inventory[k] for k,m in modules.items())
    exports=modules['NK/module/coredll.dll']['exports']
    ordinal,=[int(i) for i,(_,s) in exports.items() if s=='waveOutOpen']
    assert ordinal==399
    files=stock()
    arm=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_ARM)
    arm.detail=True
    endpoints={}
    for filename,expected in [('SAFPlayer.exe',1),('LibMMCodec.dll',0),('GDDTDMB.exe',0)]:
        path,=[k for k in modules if k.endswith('/'+filename)]
        module=modules[path]
        assert sha256(files[filename]).hexdigest()==inventory[path]
        entry,=[int(k) for k,(dll,sym) in module['imports'].items()
                if dll.lower()=='coredll.dll' and sym==ordinal]
        with pefile.PE(data=files[filename],fast_load=True) as pe:
            image=pe.get_memory_mapped_image()
            stub=bytes.fromhex('04c09fe500c09ce51cff2fe1')+pack('<I',pe.OPTIONAL_HEADER.ImageBase+entry)
            assert image.count(stub)==1
            site=image.index(stub)
            def calls():
                for section in pe.sections:
                    if section.Characteristics&0x20000000:
                        lo=section.VirtualAddress
                        for pc in range(lo,lo+section.Misc_VirtualSize-3,4):
                            opcode=unpack_from('<I',image,pc)[0]
                            if opcode>>24==235 and ((opcode&0xffffff)<<2)==((site-pc-8)&0x3ffffff):
                                yield pc
            call,=calls()
            ops=list(arm.disasm(image[call-24:call],call-24))
            assert len(ops)==6
            from capstone.arm import ARM_REG_R1,ARM_OP_IMM,ARM_CC_AL
            last=max(i for i,op in enumerate(ops) if ARM_REG_R1 in op.regs_access()[1])
            op=ops[last]
            assert op.mnemonic=='mov' and op.cc==ARM_CC_AL and op.operands[1].type==ARM_OP_IMM
            assert op.operands[1].imm==expected
            assert all(o.mnemonic in ('str','strh','add') and o.cc==ARM_CC_AL for o in ops[last+1:])
            endpoints[filename]=dict(device=expected,immediate_argument=True,static_calls=1,
                                     sha256=inventory[path])
    return dict(physical=False,executed_stock=False,transmissions=0,profiles=endpoints)


if __name__=='__main__':
    print(json.dumps(review(),indent=2))
