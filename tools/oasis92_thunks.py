"""PC-only dispatch for the 53 adjacent GLES imports in the .061 ARM image."""
from unicorn import UC_HOOK_CODE


def install(cpu, intercept, rows):
    from gd13my_software_gl import THUNK

    if not __debug__ or len(rows)!=53:
        raise ValueError('full .061 GLES table required')
    first=rows[0][0]
    if first!=0x29c234:
        raise ValueError('unreviewed GLES range')
    table={}
    for i,(address,ordinal,signature) in enumerate(rows):
        if (address!=first+16*i or type(ordinal) is not int or type(signature) is not bytes
                or len(signature)!=16 or not signature.startswith(THUNK)):
            raise ValueError('unexpected GLES import layout')
        table[address]=ordinal,signature

    def dispatch(engine,pc,size,_):
        target=table.get(pc)
        if target is not None:
            # intercept still translates the PC and checks all 16 guest bytes.
            return intercept(engine,pc,size,target)

    return cpu.hook_add(UC_HOOK_CODE,dispatch,begin=first,end=rows[-1][0])
