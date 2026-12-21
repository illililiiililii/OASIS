"""Read-only .061 comparison, stock ARM parsing with stubs, no installer launch."""
import ast
from configparser import ConfigParser
from difflib import unified_diff
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
import pefile

from oasis26_oem import WORK,OEM,file_hash
from av11_bind import PINS
from build_ce_recovery_reader import PIN
from stage_gd13my_media import host_files

META=['gd13my/install.ini','gd13my/install.crc','i30_2013.ver']


def functions():
    # Use just the reusable fixture functions from the legacy top-level CLI.
    tool=Path(__file__).with_name('verify_gd13my_oem_gate.py')
    tree=ast.parse(tool.read_bytes())
    tree.body=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom,ast.FunctionDef))]
    exe=(OEM/'install.exe').read_bytes()
    assert sha256(exe).hexdigest()=='cfe2ea0e84f2bc4fce518315e7e432a89321e2935bc413b0bcaef6774735272a'
    env=dict(pe=pefile.PE(data=exe),base=65536,scratch=0x800000,frame=0x808000)
    assert env['pe'].OPTIONAL_HEADER.ImageBase==env['base']
    exec(compile(tree,str(tool),'exec'),env)
    return SimpleNamespace(**env)


def marker_case(arm,mode,deck,fault):
    """Only stubbed file primitives. No disk image, USBD or media."""
    cpu=arm.machine()
    reg=cpu.reg_read
    obj,path=arm.scratch+0x400,arm.scratch+0x1000
    cpu.reg_write(arm.UC_ARM_REG_R0,obj)
    cpu.mem_write(obj+0x1b9,bytes([deck]))
    cpu.mem_write(0x59cfc,arm.pack('<I',mode))
    events=[]
    def call(uc,pc,size,data):
        a,b,c,d=(reg(r) for r in (arm.UC_ARM_REG_R0,arm.UC_ARM_REG_R1,arm.UC_ARM_REG_R2,arm.UC_ARM_REG_R3))
        result=1
        if pc==0x13f10:
            assert arm.wide(cpu,c)=='/install.a'
            cpu.mem_write(path,('/DiskA/install.a\0').encode('utf-16le'))
            cpu.mem_write(a,arm.pack('<I',path))
            result=a
        elif pc==0x38654:
            assert a==path and b==0xc0000000 and not c
            events.append('create')
            result=0xffffffff if fault=='open' else 7
        elif pc==0x38724:
            assert a==7 and c==1
            value=cpu.mem_read(b,1)[0]
            assert value==deck+1
            events.append('write '+str(value))
            cpu.mem_write(d,arm.pack('<I',int(fault not in ('short','write'))))
            result=int(fault!='write')
        elif pc in (0x38714,0x38484):
            assert a==7
            name='flush' if pc==0x38714 else 'close'
            events.append(name)
            result=int(fault!=name)
        elif pc in (0x11b0c,0x12720):
            cpu.mem_write(a,arm.pack('<I',path))
        elif pc not in (0x1b89c,0x38514,0x384b4):
            return
        arm.result(cpu,result)
    cpu.hook_add(arm.UC_HOOK_CODE,call)
    cpu.emu_start(0x1cad8,0x1cd6c,count=400)
    assert reg(arm.UC_ARM_REG_PC)==0x1cd6c
    return dict(mode=mode,deck=deck,fault=fault,events=events,result=reg(arm.UC_ARM_REG_R0))


def marker_delete(arm,success):
    cpu=arm.machine()
    events=[]
    path=arm.scratch+0x1000
    def boundary(uc,pc,size,data):
        a,b,c=(cpu.reg_read(r) for r in (arm.UC_ARM_REG_R0,arm.UC_ARM_REG_R1,arm.UC_ARM_REG_R2))
        if pc==0x13f10:
            assert b==0x59cbc and arm.wide(cpu,c)=='/install.a'
            cpu.mem_write(a,arm.pack('<I',path))
            arm.result(cpu,a)
        elif pc==0x38544:
            assert a==path
            events.append('DeleteFileW')
            arm.result(cpu,int(success))
        elif pc==0x38514:
            arm.result(cpu,1)
    cpu.hook_add(arm.UC_HOOK_CODE,boundary)
    cpu.emu_start(0x21654,0x21694,count=40)
    assert events==['DeleteFileW'] and cpu.reg_read(arm.UC_ARM_REG_PC)==0x21694
    return dict(delete_result=success,next_path='0x21694')


def compare():
    idx=json.loads((WORK.parent/'Reports/renew-27-media-index.json').read_text(encoding='utf-8-sig'))
    def profile(key,pin):
        meta=idx[key]
        manifest=Path(meta['manifest'])
        assert file_hash(manifest)==pin
        files=json.loads(manifest.read_bytes())['files']
        actual=host_files(Path(meta['tree']))
        assert files.keys()==actual.keys()
        for key,p in actual.items():
            assert file_hash(p)==files[key]['sha256']
        return actual,files

    rollback,old=profile('normal_restore',PINS['official'])
    emergency,backup=profile('independent_recovery',PIN)
    original=host_files(OEM)
    assert len(backup)==57 and len(original)==44 and original.keys()==old.keys()
    for name in old:
        if name not in META:
            assert file_hash(original[name])==old[name]['sha256']
    diff=[]
    config={}
    arm=functions()
    report={}
    for key in META:
        a,b=original[key].read_bytes(),rollback[key].read_bytes()
        assert a!=b and sha256(b).hexdigest()==old[key]['sha256']
        report[key]=dict(factory=sha256(a).hexdigest(),rollback=sha256(b).hexdigest(),
                         lengths=[len(a),len(b)])
        diff.extend(unified_diff(a.decode().splitlines(True),b.decode().splitlines(True),
                                 'factory/'+key,'pc-rollback/'+key,n=0))
    for label,tree in [('factory',original),('rollback',rollback),('independent',emergency)]:
        ini=tree[META[0]]
        cfg=ConfigParser()
        cfg.read(ini,encoding='utf-8')
        reads,flags=arm.ini_component_flags(ini)
        fmt=cfg.getint('app','format')
        crc=tree[META[1]].read_bytes()
        checks=arm.manifest_crc(crc,parent=True)
        assert checks['accepted']
        damaged=bytearray(crc)
        damaged[-8]^=1
        negative=arm.manifest_crc(bytes(damaged))
        assert not negative['accepted']
        config[label]=dict(install=reads,flags=flags,selected=arm.selected_components(flags),
            app_format=arm.app_format_branch(0,fmt),emergency=arm.app_format_branch(1,fmt),
            protected_volumes=arm.write_protection_prep(cfg.getint('map','install')),crc=checks,damaged_manifest=negative)
    assert config['rollback']['selected']==['APP']
    assert config['rollback']['app_format']['reached']=='0x14404'
    assert config['factory']['app_format']['reached']=='0x144ac'
    model=original['gd13my/model.bin'].read_bytes()
    gates={v:arm.native_model_gate(model,model.replace(b'.061',v.encode()))
           for v in ('.060','.061','.062')}
    gates['GD14MY']=arm.native_model_gate(model,original['gd14my/model.bin'].read_bytes())
    assert list(gates.values())==[1,1,1,0]
    source={}
    for k,item in backup.items():
        origin=k if k in original else 'gd13my/'+k
        if origin not in original:
            assert k=='tfat16.exe'
            source[k]='separate service utility'
            continue
        # OASIS 43 checked both manifests. Compare to the actual factory
        # source for the only three files whose factory data differs.
        ref=report[origin]['factory'] if origin in META else old[origin]['sha256']
        source[k]=origin if item['sha256']==ref else 'distinct from '+origin
    for k in backup:
        if k not in old and k!='tfat16.exe':
            assert backup[k]['sha256']==backup['gd13my/'+k]['sha256']
    cases=[marker_case(arm,mode,deck,fault) for mode,deck,fault in
           [(0,0,f) for f in ('none','open','write','short','flush','close')]+[(0,1,'none'),(1,0,'open')]]
    assert [c['result'] for c in cases]==[1,0,0,1,0,1,1,1]
    return dict(metadata=report,branches=config,model_prefix_gate=gates,
                startup_no_marker_then_present={k:[arm.startup_phase(k,v) for v in (False,True)]
                                               for k in (r'\Temp\install.exe',r'\DiskB\install.exe')},
                marker_delete=[marker_delete(arm,v) for v in (False,True)],
                rollback_apply={i:arm.app_format_branch(i,0) for i in (3,4)},
                emergency_manifest_sha256=PIN,emergency_files=backup,marker_cases=cases,
                dispatch={k:arm.dispatch(m,ok) for k,m,ok in
                          [('phase0',0,True),('phase1',1,True),('phase2_valid',2,True),('phase2_fail',2,False),('phase3',3,True),('phase4',4,True)]},
                marker=arm.install_flag_open(),emergency_source=source),''.join(diff)


if __name__=='__main__':
    if not __debug__:raise ValueError()
    data,delta=compare()
    target=WORK/'astra44'
    (target/'restore.json').write_text(json.dumps(data,indent=2)+'\n')
    (target/'restore.diff').write_bytes(delta.encode('utf-8'))
    print(data['model_prefix_gate'])
    print({k:v for k,v in data['emergency_source'].items() if 'distinct' in v})
