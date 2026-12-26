"""Control: untouched My Menu without a saved shortcut, single contact."""
import sys
from oasis85_cold import Reopen, home, phone, EMPTY, MAP, slot


class Empty85(Reopen):
    expected85=EMPTY


if __name__=='__main__':
    tag=sys.argv[1]
    if not __debug__ or not tag.startswith('empty85') or not tag.isascii() or not tag.isalnum():
        raise ValueError('fresh empty85 tag')
    home.Home=Empty85
    sys.argv[1:]=['--menu80',tag]
    phone.main(audio50='claim56',offline55=tag,map65=22)
    root=home.lab.WORK/'astra62'/tag
    if (slot(root/'persisted.png')!=EMPTY or slot(root/'lcd.png')!=MAP or
            (root/'timeout85.txt').read_text()!='set slot expiry kill map'):
        raise ValueError('unexpected timeout control')
