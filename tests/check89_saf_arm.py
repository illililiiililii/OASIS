"""Replay the actual pinned .061 stereo gain path. FPCRT calls are strict operand stubs."""
from hashlib import sha256
import json
from struct import pack,unpack,unpack_from
import sys
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_PC
from check89_live import ROM
from check89_extent import OUT
from oasis40_saf import TEXT,inspect_rom,module_details
from phase1_rom import expand

ARGS=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
CODE=0x100000
OBJ=0x200000
IN=0x210000
BUF=0x230000
RETURN=0x2e0000
STACK=0x2ff000


def verified():
    rom,reader=inspect_rom(ROM.read_bytes(),include_reader=True)
    def module(name):
        one,=[r for r in rom['contents'] if r['name'].lower()==name]
        return module_details(one,reader)
    sections=module('saf7730wav.dll')['sections']
    text,ram=sections[:2]
    blob=reader(int(text['stored_va'],16),text['size'])[0]
    assert __debug__ and text['rva']=='0x1000' and sha256(blob).hexdigest()==TEXT
    packed=reader(int(ram['stored_va'],16),ram['stored_bytes'])[0]
    data=expand(packed,int.from_bytes(packed[:3],'little'))
    assert sha256(data).hexdigest()=='0a4b7ec49ceaf905f3e89e9200a6b83008303ff7fdc4ee3849e508a593cc39cb'
    fp=module('fpcrt.dll')
    names={int(fp['virtual_base'],16)+int(e['rva'],16):e['name'] for e in fp['exports']}
    for addr,fn in ((0x9da8,'VFP_pow'),(0x9db8,'__dtoi')):
        slot=unpack_from('<I',blob,addr-4096)[0]-int(ram['runtime_va'],16)
        assert names[unpack_from('<I',data,slot)[0]]==fn
    return blob


class Replay:
    def __init__(self,text,state=1,mode=0):
        assert __debug__ and sha256(text).hexdigest()==TEXT
        cpu=self.cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
        cpu.mem_map(CODE,0x10000)
        cpu.mem_write(CODE+0x1000,text)
        cpu.mem_map(OBJ,0x100000)
        self.calls=[0,0]
        for i in (0x9d9c,0x9dac):
            cpu.hook_add(UC_HOOK_CODE,self.api,begin=CODE+i,end=CODE+i)
        for off,value in ((0x10,1),(0x60,65535),(0x64,65535),(0x68,mode),
                          (0x6c,state),(0x84,32768),(0x9c,32768)):
            self.put(off,value)

    def put(self,off,value):
        self.cpu.mem_write(OBJ+off,pack('<I',value))

    def api(self,cpu,pc,size,_):
        if pc==CODE+0x9d9c:
            a,b=unpack('<dd',pack('<4I',*(cpu.reg_read(r) for r in ARGS)))
            assert (a,b)==(2.,11.),(a,b)
            lo,hi=unpack('<II',pack('<d',a**b))
            cpu.reg_write(ARGS[0],lo)
            cpu.reg_write(ARGS[1],hi)
            self.calls[0]+=1
        else:
            val,=unpack('<d',pack('<2I',*(cpu.reg_read(r) for r in ARGS[:2])))
            assert val==2048.
            cpu.reg_write(ARGS[0],int(val))
            self.calls[1]+=1
        cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))

    def feed(self,count,value=16384):
        assert 0<count<=4096 and -32767<=value<32768
        c=self.cpu
        self.put(0x44,IN)
        self.put(0x48,IN+4*count)
        c.mem_write(IN,pack('<hh',value,-value)*count)
        c.mem_write(BUF,bytes(4*count))
        c.reg_write(UC_ARM_REG_SP,STACK)
        c.reg_write(UC_ARM_REG_LR,RETURN)
        for reg,val in zip(ARGS,(OBJ,BUF,BUF+4*count,BUF),strict=True):c.reg_write(reg,val)
        c.emu_start(CODE+0x4628,RETURN,count=count*250+1024)
        assert c.reg_read(UC_ARM_REG_SP)==STACK and c.reg_read(UC_ARM_REG_PC)==RETURN
        end=c.reg_read(ARGS[0])
        assert end==BUF+4*count
        return list(unpack('<'+'hh'*count,c.mem_read(BUF,count*4))[::2])

    def state(self):
        return list(unpack('<IIiI',self.cpu.mem_read(OBJ+0x6c,16)))


def run():
    t=verified()
    summary=dict(driver_text=TEXT,stubs={'VFP_pow':'(2.,11.) only','__dtoi':'2048. only'},
                 signal=[16384,-16384],rate=44100)
    normal=[]
    for name,mode,silence in [('start',0,0),('primed',0,1024),('alternate',1,0)]:
        replay=Replay(t,mode=mode)
        if silence:
            assert not any(replay.feed(silence,0))
            assert replay.state()==[2,1,0,1]
        rows=[]
        for n in (882,142,1024,1024,1024):
            block=replay.feed(n)
            rows.append(dict(frames=n,first=block[:4],last=block[-1],state=replay.state(),
                             calls=list(replay.calls),left=sha256(pack('<'+'h'*n,*block)).hexdigest()))
            if name=='start':
                normal.extend(block)
            elif mode:
                assert not any(block) and not any(replay.calls)
            else:
                assert rows[-1]==summary['start'][len(rows)-1]
        summary[name]=rows
    assert normal[:3]==[0]*3 and normal[3:882]==[7]*879
    assert [normal[k-1] for k in (882,1024,2048,3072)]==[7,167,8359,16383]
    assert summary['start'][3]['state']==[5,2048,0,0]
    assert summary['alternate'][0]['state']==[8,1,-7938,0]
    summary['first_reaching']={str(amp):next(i for i,v in enumerate(normal) if v>=amp)
                               for amp in (1,8,8192,16383)}
    return summary


if __name__=='__main__':
    data=run()
    print(data['first_reaching'])
    encoded=(json.dumps(data,indent=2)+'\n').encode()
    target=OUT/'saf89arm.json'
    if target.exists():assert target.read_bytes()==encoded
    else:
        with target.open('xb') as f:f.write(encoded)
