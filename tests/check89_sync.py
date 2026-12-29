"""PC-only, fixed consent input for the existing camera/boot cases."""
from check89_live import run,sys

PROFILES={'Restore90':('normalselect89','restore90','20','path'),
          'FirstRestore90':('normalfirst89','restore90','20','path'),
          'Hold':('enhanced','boot','20','gc'),
          'Path':('enhanced','boot','20','path'),
          'Stock':('stock','original','20','path'),
          'Basic':('factory89','original','20','path'),
          'Select':('select89','original','20','path'),
          'Undo':('normalselect89','original','20','path'),
          'First':('first89','original','20','path'),
          'FirstUndo':('normalfirst89','original','20','path'),
          'Select26':('select89','original','26','path'),
          'First26':('first89','original','26','path'),
          'Reference':('enhanced','boot','20','path'),
          'Grouped':('enhanced','boot','20','path'),
          'Scalars':('enhanced','boot','20','path'),
          'Writes':('enhanced','boot','20','path'),
          'Registers':('enhanced','boot','20','path'),
          'Serial':('enhanced','boot','20','path'),
          'SerialCells':('enhanced','boot','20','path'),
          'Cadence':('enhanced','boot','20','path'),
          'CadenceFast':('enhanced','boot','20','path'),
          'Publish':('enhanced','boot','20','path'),
          'PublishFast':('enhanced','boot','20','path'),
          'Tail':('enhanced','boot','20','path'),
          'RepeatFast':('enhanced','boot','20','path'),
          'CacheOnly':('enhanced','boot','20','path'),
          'RepeatPlain':('enhanced','boot','20','path'),
          'Tables':('enhanced','boot','20','path')}

# Same RAM-only binaries. Repeat at the established 26M input phase
# independently of the result at 20M, including any early failure.
PAINT={name+suffix:(when,direct)
       for suffix,when in (('','20'),('26','26'))
       for name,direct in (('PaintControl',False),('PaintDirect',True))}
for key,(when,_) in PAINT.items():PROFILES[key]=('select89','original',when,'path')

# Separate fixture. Keep all previous consent trials and failures intact.
MATCHED=('Stock','Basic','Select','Undo','First','FirstUndo')
for key in MATCHED:PROFILES['Ref'+key]=PROFILES[key]


def contact(key):
    from check89_inputs import FACTORY_CONTACT,CONTACT
    if key not in PROFILES:raise ValueError('unknown trace')
    return FACTORY_CONTACT if key in {'Restore90','FirstRestore90',*PAINT,*('Ref'+k for k in MATCHED)} else CONTACT


def main(name):
    if not __debug__ or name not in PROFILES:raise ValueError('unknown camera trial')
    profile,mode,when,panel=PROFILES[name]
    run(profile,mode,when,'trace','compare89sync'+name,panel,replay=True)


if __name__=='__main__':main(*sys.argv[1:])
