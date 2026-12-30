"""Enable existing scalar submit markers only in an isolated receiver source copy."""
import subprocess
from unittest.mock import patch
from check188_worker import ROOT,ce,check


def observed(exercise,*,packet,trace,rejoin=False):
    if rejoin and not (packet and trace):
        raise ValueError('rejoin requires the traced split receiver')
    build=ce.build
    def selected(*args,**kw):
        path=ce.ROOT/'src/ce/ce_aa_projection.c'
        assert path.resolve()==path and ce.ROOT!=ROOT and ce.ROOT.name.startswith('receiver188-')
        assert kw['_pc_a010_sw'] and kw['_pc_idle191'] and kw['_pc_split190']
        assert kw['_pc_packet196']==packet and kw['device_identity'].parent==ce.ROOT
        source=('a903c447' if rejoin else '100463bd')+':src/ce/ce_aa_projection.c'
        path.write_bytes(subprocess.check_output(['git','cat-file','blob',source],cwd=ROOT))
        if not trace:
            return build(*args,**kw)
        src=path.read_text(encoding='utf8')
        for mark in ('o50(72,4,0,size);','o50(73,4,result,size);'):
            old='#ifdef OASIS_STAGE64\n    '+mark
            assert src.count(old)==1
            src=src.replace(old,'#ifdef OASIS_PC_IDLE191\n    '+mark)
        path.write_text(src,encoding='utf8',newline='\n')
        return build(*args,**kw)
    with patch.object(ce,'build',selected):
        return check(exercise,split=True,idle=True,packet=packet)
