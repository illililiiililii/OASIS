"""PC-only, fixed consent input for the existing camera/boot cases."""
from check89_live import run,sys

PROFILES={'Hold':('enhanced','boot','20','gc'),
          'Path':('enhanced','boot','20','path'),
          'Stock':('stock','original','20','path'),
          'Basic':('factory89','original','20','path'),
          'Select':('select89','original','20','path'),
          'Undo':('normalselect89','original','20','path'),
          'First':('first89','original','20','path'),
          'FirstUndo':('normalfirst89','original','20','path'),
          'Select26':('select89','original','26','path'),
          'First26':('first89','original','26','path'),
          'PaintControl':('select89','original','20','path'),
          'PaintDirect':('select89','original','20','path'),
          'Reference':('enhanced','boot','20','path'),
          'Grouped':('enhanced','boot','20','path')}

# Separate fixture. Keep all previous consent trials and failures intact.
MATCHED=('Stock','Basic','Select','Undo','First','FirstUndo')
for key in MATCHED:PROFILES['Ref'+key]=PROFILES[key]


def contact(key):
    from check89_inputs import FACTORY_CONTACT,CONTACT
    if key not in PROFILES:raise ValueError('unknown trace')
    return FACTORY_CONTACT if key in {'PaintControl','PaintDirect',*('Ref'+k for k in MATCHED)} else CONTACT


def main(name):
    if not __debug__ or name not in PROFILES:raise ValueError('unknown camera trial')
    profile,mode,when,panel=PROFILES[name]
    run(profile,mode,when,'trace','compare89sync'+name,panel,replay=True)


if __name__=='__main__':main(*sys.argv[1:])
