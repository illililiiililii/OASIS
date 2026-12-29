"""Real offline map -> current FM screen without selecting a source."""
import json
import sys

from check92_panel import Panel,check
from check92_panel_report import audit,ROOT
from check92_thunk_report import panels


class Current(Panel):
    @staticmethod
    def station(guest):
        radio=guest.micom.radio
        assert radio is guest.radio and radio.selected and radio.band==129
        return dict(band=radio.band,frequency_khz=radio.frequencies[radio.band])

    def command(self,guest,name):
        if len(self.runs)==5:
            assert name=='radio' and self.runs[-2]['name']=='position'
            self.row['before']=self.station(guest)
            self.row['button']='current-av'
            guest.controls.put('current-av')
        else:
            super().command(guest,name)

    def after_poll(self,guest):
        if len(self.runs)==5:
            self.row['after']=self.station(guest)
            assert self.row['after']==self.row['before']
        super().after_poll(guest)


def run(number,edition='bt-uyvy'):
    if not __debug__ or not number.isascii() or not number.isdecimal() or int(number)<6:
        raise ValueError('new offline test number required')
    if edition not in ('bt-uyvy','bt-guide'):
        raise ValueError('packed comparison guest required')
    check(number,panel_cls=Current,edition=edition)
    data=audit(number)
    folder=ROOT/('panel'+number)
    row=json.loads((folder/'results.json').read_bytes())['runs'][4]
    assert row['button']=='current-av' and row['after']==row['before']
    comparison=panels(audit('2'),data)
    with (folder/'current92.json').open('x') as out:
        json.dump(dict(edition=edition,button=row['button'],before=row['before'],after=row['after'],**comparison),
                  out,indent=2,allow_nan=False)


if __name__=='__main__':
    run(*sys.argv[1:])
