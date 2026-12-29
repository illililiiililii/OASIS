"""Opt-in translation of the PC clock fast path. Use only in a fresh test tree."""
from hashlib import sha256
from pathlib import Path
import sys

AREA=Path(__file__).resolve().parents[2]/'Workspace/astra92/engine'
PINS={'uc.c':'af8d8281594036b2d3e7d65940999b444761e4410d3b5801c998667f59331364',
      'include/uc_priv.h':'622e9eda4160f8f1c9d1b02730f11d8bcf352d3df0fc8b5732e353b31f43ab78',
      'qemu/accel/tcg/translator.c':'04dcdbb2877f29c97d05395f6d4896e3c996dbb12101634126d5421fb4458e4d'}

BIND=b'''UNICORN_EXPORT
int uc_oasis_bind_clock92(uc_engine *uc, void *callback, void *clock)
{
    struct list_item *item = uc->hook[UC_HOOK_BLOCK_IDX].head;
    struct hook *hk;
    if (sizeof(void *) != 8 || !callback || !clock || !item || item->next ||
        uc->hooks_count[UC_HOOK_BLOCK_IDX] != 1) {
        return 0;
    }
    hk = item->data;
    if (hk->to_delete || hk->type != UC_HOOK_BLOCK ||
        hk->callback != callback || hk->user_data != clock ||
        hk->begin != 1 || hk->end != 0 || hk->oasis_clock92) {
        return 0;
    }
    hk->oasis_clock92 = true;
    return 1;
}

'''

# No reads of guest memory. The only cached value is the bound host pointer,
# whose lifetime is already required by the ordinary Unicorn hook. Use the
# existing native callback for every service, prefetch and VFP observation.
DISPATCH=b'''static bool oasis_clock92(uc_engine *uc, uint64_t pc)
{
    TCGContext *c = uc->tcg_ctx;
    struct list_item *item = uc->hook[UC_HOOK_BLOCK_IDX].head;
    struct hook *hk;
    if (!item || item->next || uc->hooks_count[UC_HOOK_BLOCK_IDX] != 1) {
        return false;
    }
    hk = item->data;
    if (!hk->oasis_clock92 || hk->to_delete) {
        return false;
    }
    // Preserve translator_loop's first movi fixup for the actual block size.
    TCGv_i32 size = tcg_const_local_i32(c, 0xf8f8f8f8);
    TCGv_ptr clock = tcg_const_ptr(c, hk->user_data);
    TCGv_i64 next = tcg_temp_local_new_i64(c);
    TCGv_i64 work = tcg_temp_new_i64(c);
    TCGv_i64 due = tcg_temp_new_i64(c);
    TCGLabel *service = gen_new_label(c);
    TCGLabel *done = gen_new_label(c);
    tcg_gen_extu_i32_i64(c, next, size);
    tcg_gen_shri_i64(c, next, next, 2);
    tcg_gen_ld_i64(c, work, clock, 0);
    tcg_gen_add_i64(c, next, next, work);
    tcg_gen_ld_i64(c, work, clock, 8);
    tcg_gen_setcond_i64(c, TCG_COND_GEU, due, next, work);
    tcg_gen_ld_i64(c, work, clock, 16);
    tcg_gen_setcondi_i64(c, TCG_COND_EQ, work, work, pc);
    tcg_gen_or_i64(c, due, due, work);
    tcg_gen_ld_i64(c, work, clock, 24);
    tcg_gen_or_i64(c, due, due, work);
    tcg_gen_brcondi_i64(c, TCG_COND_NE, due, 0, service);
    tcg_temp_free_i64(c, work);
    tcg_temp_free_i64(c, due);
    tcg_temp_free_ptr(c, clock);
    clock = tcg_const_ptr(c, hk->user_data);
    tcg_gen_st_i64(c, next, clock, 0);
    tcg_temp_free_ptr(c, clock);
    tcg_temp_free_i64(c, next);
    tcg_gen_br(c, done);
    gen_set_label(c, service);
    // Original handler increments once and resolves all watches at run time.
    TCGv_ptr owner = tcg_const_ptr(c, uc);
    TCGv_i64 address = tcg_const_i64(c, pc);
    clock = tcg_const_ptr(c, hk->user_data);
    TCGTemp *args[] = {tcgv_ptr_temp(c, owner), tcgv_i64_temp(c, address),
                       tcgv_i32_temp(c, size), tcgv_ptr_temp(c, clock)};
    uc->add_inline_hook(uc, hk, (void **)args, 4);
    tcg_temp_free_ptr(c, clock);
    tcg_temp_free_i64(c, address);
    tcg_temp_free_ptr(c, owner);
    tcg_temp_free_i32(c, size);
    gen_set_label(c, done);
    return true;
}

'''


def change(path):
    if (path!=path.resolve(strict=True) or path.parents[2]!=AREA or path.name!='src'
            or path.parent.name!='unicorn-2.1.4' or not path.parents[1].name.startswith('dispatch')
            or not path.parents[1].name[8:].isdecimal()):
        raise ValueError('new dispatch tree required')
    replacements={}
    for rel,pin in PINS.items():
        f=path/rel
        if f.resolve()!=f or f.stat().st_nlink!=1 or sha256(f.read_bytes()).hexdigest()!=pin:
            raise ValueError('source mismatch')
        replacements[rel]=f.read_bytes()

    def replace(rel,old,new):
        if replacements[rel].count(old)!=1:
            raise ValueError('unexpected source structure')
        replacements[rel]=replacements[rel].replace(old,new)
    marker=b'    GHashTable *hooked_regions;'
    replace('include/uc_priv.h',marker,b'    bool oasis_clock92;\n'+marker)
    marker=b'UNICORN_EXPORT\nunsigned int uc_version('
    replace('uc.c',marker,BIND+marker)
    unit='qemu/accel/tcg/translator.c'
    marker=b'void translator_loop('
    replace(unit,marker,DISPATCH+marker)
    marker=b'        gen_uc_tracecode(tcg_ctx, 0xf8f8f8f8, UC_HOOK_BLOCK_IDX, uc, db->pc_first);'
    replace(unit,marker,b'        if (!oasis_clock92(uc, db->pc_first)) {\n    '+marker+b'\n        }')
    for rel,data in replacements.items():
        (path/rel).write_bytes(data)


if __name__=='__main__':
    name,=sys.argv[1:]
    change(Path(name))
