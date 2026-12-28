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
          'First26':('first89','original','26','path')}


def main(name):
    if not __debug__ or name not in PROFILES:raise ValueError('unknown camera trial')
    profile,mode,when,panel=PROFILES[name]
    run(profile,mode,when,'trace','compare89sync'+name,panel,replay=True)


if __name__=='__main__':main(*sys.argv[1:])
