"""PC-only optimization of Unicorn 2.1.4 ARM translation in a clean source copy."""
from hashlib import sha256
from pathlib import Path
import sys

SOURCE='a268c608c33d7f6072f5f1720e55fdaea83cc1111baee3a680894bcd51bd1f18'
AREA=Path(__file__).resolve().parents[2]/'Workspace/astra92/engine'

# Retain the original code path for the first subscription and after deletion.
# A code and a block hook can share a callback. Only block callbacks already
# registered by this context as block hooks are eligible. No guest state or
# translation block is cached. Each call is still generated with fresh args.
REUSE=b'''    if (hk->type == UC_HOOK_BLOCK && args_len == 4) {
        TCGContext *context = uc->tcg_ctx;
        TCGHelperInfo *active = g_hash_table_lookup(
            context->custom_helper_infos, (gpointer)hk->callback);
        if (active && active->func == hk->callback && active->flags == 0 &&
            active->oasis_block && active == g_hash_table_lookup(
                context->helper_table, (gpointer)hk->callback)) {
            tcg_gen_callN(context, active->func, NULL, args_len, (TCGTemp**)args);
            return;
        }
    }
'''


def change(path):
    src=path.resolve(strict=True)
    if (src!=path or src.parents[2]!=AREA or not src.parents[1].name.startswith('single')
            or not src.parents[1].name[6:].isdecimal() or src.parent.name!='unicorn-2.1.4'
            or src.name!='src'):
        raise ValueError('new PC experiment tree required')
    unit=src/'qemu/tcg/tcg.c'
    if unit.resolve()!=unit or unit.stat().st_nlink!=1:
        raise ValueError('isolated source required')
    data=unit.read_bytes()
    if sha256(data).hexdigest()!=SOURCE:
        raise ValueError('unmodified release required')
    for old,new in (
        (b'    unsigned sizemask;\n} TCGHelperInfo;',b'    unsigned sizemask;\n    unsigned oasis_block;\n} TCGHelperInfo;'),
        (b'    TCGHelperInfo* info = g_malloc(sizeof(TCGHelperInfo));',REUSE+b'    TCGHelperInfo* info = g_malloc(sizeof(TCGHelperInfo));'),
        (b'    info->func = hk->callback;',b'    info->oasis_block = hk->type == UC_HOOK_BLOCK;\n    info->func = hk->callback;'),
    ):
        if data.count(old)!=1:
            raise ValueError('unexpected translation layout')
        data=data.replace(old,new)
    unit.write_bytes(data)


if __name__=='__main__':
    name,=sys.argv[1:]
    change(Path(name))
