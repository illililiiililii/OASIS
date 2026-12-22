"""Exercise decisions on ARM. Hypothetical capabilities do not enable production hardware."""
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_R0
from oasis_pages26_arm import compile_probe


SOURCE = r"""
#include "oasis53_policy.h"
_Static_assert(sizeof(O53Audio) == 12 && sizeof(O53Screen) == 12, "state size");
static volatile unsigned seed;
int probe(void)
{
    O53Screen s = {0};
    if (o53_navi(&s,0)!=O53_STOCK) return 1;
    s.active=1; s.session=4;
    if (o53_navi(&s,4)!=O53_STOCK) return 2;
    s.picture_session=4;
    if (o53_navi(&s,4)!=O53_REQUEST_AA) return 3;
    s.aa_foreground=1;
    if (o53_navi(&s,4)!=O53_REQUEST_MAP) return 4;
    s.stock_priority=1;
    if (o53_navi(&s,4)!=O53_BLOCKED) return 5;
    s.stock_priority=0;
    if (o53_navi(&s,3)!=O53_BLOCKED) return 6;
    s.pending=1;
    if (o53_navi(&s,4)!=O53_BLOCKED) return 7;
    for(unsigned flags=seed;flags<16;++flags) {
        O53Audio a={.privacy_intent=1};
        O53Input i={.owner=5,.power=1,.route_known=1,.bt=1,.sleep_on=1,
            .safe_music=flags&1,.safe_sleep=(flags>>1)&1,.safe_driver=(flags>>2)&1,
            .warning=(flags>>3)&1};
        unsigned sleep=i.safe_sleep && !i.warning ? O53_SLEEP : O53_NORMAL;
        unsigned driver=i.safe_driver && !i.warning ? O53_DRIVER : O53_NORMAL;
        if(o53_review(&a,i).direction!=sleep) return 8;
        i.sleep_on=0; i.call=1;
        if(o53_review(&a,i).direction!=driver) return 9;
        i.reverse=1; i.preference=O53_SILENCE;
        O53Plan p=o53_review(&a,i);
        if(p.music || p.direction) return 10;
        i.call=0;
        for(unsigned mode=0;mode<=3;++mode){
            i.preference=mode;
            p=o53_review(&a,i);
            if(p.direction || p.music!=(i.safe_music && !i.warning && mode<3 ? mode : 0)) return 11;
        }
        i.preference=O53_DUCK; i.user_volume=1;
        if(o53_review(&a,i).music) return 12;
        i.user_volume=0;
        if(o53_review(&a,i).music) return 13;
        i.reverse=0;
        if(o53_review(&a,i).direction!=sleep || a.overridden) return 14;
        i.reverse=1;
        if(o53_review(&a,i).music!=(i.safe_music && !i.warning ? O53_DUCK : 0)) return 15;
        ++i.owner;
        if(o53_review(&a,i).music) return 16;
        i.reverse=0; i.call=1; i.bt=0;
        if(o53_review(&a,i).direction) return 17;
        i.bt=1; i.route_known=0;
        if(o53_review(&a,i).direction) return 18;
        i.power=0;
        p=o53_review(&a,i);
        if(p.direction || p.music || a.sleep || !a.privacy_intent || a.owner) return 19;
        i.power=1; i.route_known=1; i.call=0;
        if(o53_review(&a,i).direction) return 20;
        i.call=1; a.privacy_intent=0;
        if(o53_review(&a,i).direction) return 21;
    }
    return 0;
}
"""


def run():
    cpu, entry = compile_probe(SOURCE, flags=('-fno-inline',))
    cpu.reg_write(UC_ARM_REG_LR, 0x2ff00)
    cpu.reg_write(UC_ARM_REG_SP, 0x2f000)
    cpu.emu_start(entry, 0x2ff00, count=500000)
    assert cpu.reg_read(UC_ARM_REG_PC) == 0x2ff00
    result = cpu.reg_read(UC_ARM_REG_R0)
    assert result == 0, result
    print('PASS: NAVI decisions and 16 simulated capability/warning combinations')


if __name__ == '__main__':
    run()
