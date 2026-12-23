"""Local PC observation only. Use --preflight to avoid opening any phone."""
import sys
from tempfile import mkdtemp
from pathlib import Path
from oasis49_live import Controls, phone
from oasis50_audio import PINS

if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1] in ('--ce55','--panel55','--media55','--native55','--early-native56','--home56','--home58','--home59','--home60','--home61','--home62','--home63','--map63','--backup64','--backup63','--backup61','--direct59','--prev59'):
        phone.main(audio50='claim56' if sys.argv[1] in ('--home56','--home58','--home59','--home60','--home61','--home62','--home63','--map63','--backup64','--backup63','--backup61','--direct59','--prev59') else 'trace55' if sys.argv[1]=='--ce55' else 'resume55',offline55=sys.argv[2])
        raise SystemExit(0)
    if len(sys.argv)!=3 or sys.argv[1] not in ('--samsung','--preflight') or sys.argv[2] not in PINS:
        raise ValueError('choose --samsung or --preflight and one pinned audio profile')
    name=sys.argv[2]
    if sys.argv[1]=='--preflight':
        phone.main(audio50=name)
    else:
        root=Path(mkdtemp(prefix=name+'-',dir=phone.lab.WORK/'astra50'))
        print('control directory',root.name,flush=True)
        run=Controls(root/'controls')
        try:
            phone.main(run,audio50=name)
        finally:
            for f in ('lcd.png','lcd.tmp'):
                (run.path/f).unlink(missing_ok=True)
