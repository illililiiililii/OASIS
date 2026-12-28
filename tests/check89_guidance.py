"""One action per verified LCD control, including two manual My Menu selections."""
from hashlib import sha256
from pathlib import Path
import sys
from PIL import Image
from check89_route import Trace,ROOT,home,phone,RESUME,sites
from check87_icon import ICON,BOUNDS
from oasis84_menu import Guidance84,Menu,STAR,ACTIVE

LANDMARK='9a7c3bad1ffbf6ebbb7243a41317a2b459ef7690fe072de321c06203593998f2'
FOOTER='11a78cc732f296f29f3c823097816bc98870cb5905927244cffbb26fc348ebac'
COMMANDS={13:'142 34',14:'720 422',15:'89 148',16:'142 34',
          17:'720 422',18:'89 148',19:'53 32'}
# Test operator only. Never press through the OEM road warning, infer
# whether guidance is active from a timer, or issue another tap on failure.
def eligible(seq,pic):
    if pic.mode!='RGB' or pic.size!=(800,480):return False
    def match(box,pin):
        return sha256(pic.crop(box).tobytes()).hexdigest()==pin
    if seq in (14,17):return match((656,369,783,463),FOOTER)
    if not match((365,24,618,165),LANDMARK) or not match(BOUNDS,ICON):return False
    if seq in (15,18):
        return match((6,110,328,307),ACTIVE if seq==15 else RESUME)
    if seq not in (13,16,19) or not match((17,15,92,55),STAR):return False
    line=pic.crop((330,180,624,234)).tobytes()
    orange=sum(line[i]>220 and line[i+1]<130 and line[i+2]<45 for i in range(0,len(line),3))
    return orange==0 if seq==16 else orange>1750


class Quick(Trace):
    strict_publication89=True
    replace_retries89=0

    def issue65(self):
        # Keep the shared input path, not the earlier trial's 18-step stop.
        if self.plan[0][1]=='end':
            uart=self.uart.output
            print('quick89 summary',*(uart.count(k) for k in (
                b'O70 star',b'O70 volume',b'FAULT:',b'I30_HOME release failed',
                b'O70 down',b'O70 up',b'O70 revoked',b'O70 stale',b'O70 owner')),flush=True)
        Guidance84.issue65(self)

    def save(self,name):
        seq=getattr(self,'sequence65',0)
        if seq<13:return super().save(name)
        Menu.save(self,name)
        if name.startswith('before') and seq-1 in COMMANDS:
            with Image.open(self.output.parent/(name+'.png')) as im:
                if not eligible(seq-1,im):
                    raise RuntimeError('control changed before operator contact')
        if name!='lcd' or len(self.plan)!=1 or self.plan[0][1]!='end':return
        now=self.clock_ticks()
        origin=self.issued84.setdefault(seq,now)
        if seq==20:
            self.plan=[(min(self.plan[0][0],now+1500000),'end')]
            return
        if seq not in COMMANDS or now-origin>5000000:
            print('quick89 timeout',seq,now,flush=True)
            self.plan=[(now,'end')]
            return
        if self.held_contact is not None or (seq in (15,18) and
                (seq not in self.released85 or self.state84.get(seq)!=2)):
            self.ready84.pop(seq,None)
            return
        with Image.open(self.output.parent/'lcd.png') as im:
            if not eligible(seq,im):
                self.ready84.pop(seq,None)
                return
        if now-self.ready84.setdefault(seq,now)<8192:return
        print('quick89 ready',seq,now,COMMANDS[seq],flush=True)
        self.plan.insert(0,(now,'tap '+COMMANDS[seq]))


if __name__=='__main__':
    tag,=sys.argv[1:]
    if (not __debug__ or not tag.startswith('ready85menupaint87quick89') or not tag.isascii()
            or not tag.isalnum() or (ROOT/tag).exists()):
        raise ValueError('fresh, offline .061 test required')
    sites()
    home.Home=Quick
    sys.argv[1:]=['--menu80',tag]
    phone.main(audio50='claim56',offline55=tag,map65=44)
