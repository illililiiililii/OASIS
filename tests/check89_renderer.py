"""Build a Home-only PC renderer trial. No installer, device or key material."""
from hashlib import sha256
from pathlib import Path
import os
import sys

from check89_display import NAV, PIN, Observed, unconnected
from check89_navikey import Navi, BUTTON, PARK, RESUME, screen
from check89_live import lab, mount, read_files, v
from media17_lab import (ROOT, HOME_SOURCE_SHA, ARCHIVE_NAMES, app_files, NAVI_EXE,
                         rom_exports, patch_navigation, center_map_clock)

FOLDER=lab.WORK/'astra89'
CANDIDATE=FOLDER/'renderer89.pc'
EXPECTED='11f81313346129b15c1a3aba5524292862954c756fdde39948a9d9822a659171'


SIBLING=FOLDER/'sibling89.pc'
OFFSET='eda93a9eb5a2d9b4c8db3a91e532640b4184e05d53b9fc162f9977fa40fdf853'


SESSION=FOLDER/'session89.pc'
LAUNCH='a75baea4fc4cc029e4cf5e7b391c626e454405e4c8aecca255cdd88a09aa0bfe'
AUDIO=FOLDER/'soundcard89.pc'
AUDIO_PIN='7290a5ad480cac41e4b4ff285b037bb732c117e532303c8b712d692ffb5667b7'
PLAYER=FOLDER/'player89.pc'
PLAYER_PIN='317b5cd5842b5c92912b27b6169aa0b4934ce3f3b095cc8a3ed911900303e607'
SAMPLE=FOLDER/'sample89.pc'
SAMPLE_PIN='6d34e308d8b6585eff0d187c788c8287bbdd7116b9a63438269a489b082880e2'
STATUS=FOLDER.parent/'astra92/status92.pc'
STATUS_PIN='f781f769b389c54eddd083ed8d1cd851dcc0f6bf0a505b64f41a76df1559a9c2'
CONTROLS=(STATUS.with_name('controls111.pc'),
          '016cab70c318cfe6aa9d8ee4f9c5db89bb8e5b0d26f861c1b098538ca65b331d',8)
RETIRED=(STATUS.with_name('controls112.pc'),
         '1069e48d2614ef143c6c640db747ce493ec884645b1a3066d98f489e5aae4314',8)
FRESH=(STATUS.with_name('controls113.pc'),
       '9acecba7ce52b635e10cc8fa9c93131bff8d74b5981df02d99325dc140ac1c8f',8)
FOOTER=(STATUS.with_name('footer174.pc'),
        '59d5ba5852b56398e5616c8cf0e95d4da8d3dd4a58a6e6ee56d8780a77c9d55f',8)
PROFILES={64:FOOTER,63:FRESH,62:RETIRED,60:CONTROLS,52:(STATUS,STATUS_PIN,7),51:(SAMPLE,SAMPLE_PIN,7),
          50:(PLAYER,PLAYER_PIN,6),49:(AUDIO,AUDIO_PIN,5),
          46:(CANDIDATE,EXPECTED,1),47:(SIBLING,OFFSET,1),48:(SESSION,LAUNCH,3)}


def profile_id(tag):
    if tag.startswith(('mtls89renderTouchAudio','mtls89renderTouchFM')):return 49
    if tag.startswith(('mtls89renderTouchSession','mtls89renderKeysSession')):return 48
    if tag.startswith(('mtls89renderTouchOffset','mtls89renderKeysOffset')):return 47
    return 46


def build(trial=46):
    if trial not in PROFILES:raise ValueError('PC Home candidates only')
    if trial in (60,62,63,64):
        from check111_build import prepare
        return prepare(trial)
    target,wanted,extra=PROFILES[trial]
    if not __debug__ or FOLDER.resolve()!=FOLDER or target.exists():
        raise ValueError('new local PC build required')
    source=ROOT/'build/native-faces-lcd/app/GD13MY'
    pair=tuple((source/n).read_bytes() for n in ARCHIVE_NAMES)
    assert tuple(sha256(x).hexdigest() for x in pair)==HOME_SOURCE_SHA
    original=dict(app_files(*pair))[NAVI_EXE]
    assert NAVI_EXE.casefold()==NAV
    cc=Path(os.environ['GD13MY_HOME_CC'])
    exp=rom_exports(Path(os.environ['GD13MY_HOME_EXPORTS']))
    for variant in ((44,50,52) if trial==52 else (44,trial)):
        raw=center_map_clock(patch_navigation(original,cc,exp,native_clock=True,
            home54=True,home55=True,native55=True,home56=True,home58=True,
            home59=True,home60=True,home61=True,home62=True,home63=True,
            map64=True,map65=variant))
        if variant==57:
            from check103_panel import paired
            raw=paired(raw)
        digest=sha256(raw).hexdigest()
        print(variant,len(raw),digest,flush=True)
        if variant==44:
            assert digest==PIN
        elif variant==50 and trial==52:
            assert digest==PLAYER_PIN and len(raw)==6205440+512*6
        else:
            assert digest!=PIN and digest==wanted
            assert len(raw)==6205440+512*extra
            with target.open('xb') as f:f.write(raw)


def install(image,parts,sectors,app,*,profile=True):
    from check89_layout import describe
    if not __debug__ or not isinstance(image,v.AppPartitionOverlay) or type(sectors) is not dict:
        raise ValueError('private COW only')
    if profile is True:profile=46
    if profile not in PROFILES:raise ValueError('unknown Home candidate')
    path_pc,wanted,extra=PROFILES[profile]
    assert 1<=extra<=8
    assert app[NAV].hex()==PIN and path_pc.resolve()==path_pc
    raw=path_pc.read_bytes()
    assert sha256(raw).hexdigest()==wanted and len(raw)==6205440+512*extra
    with mount(image,parts,sectors,0) as fs:
        assert read_files(fs)==app
        path,=[name for name in fs.walk.files() if name.casefold()==NAV]
        assert len(fs.readbytes(path))==len(raw)-512*extra
        resource=describe(fs)[0]
        def clusters(volume):
            entry=volume._get_dir_entry(path)
            return list(volume.fs.get_cluster_chain(entry.get_cluster()))
        chain=clusters(fs)
    edited=sectors.copy()
    with mount(image,parts,edited,0,True) as fs:
        with fs.openbin(path,'r+') as stream:
            assert stream.write(raw)==len(raw)
    with mount(image,parts,edited,0) as fs:
        assert read_files(fs)==app|{NAV:bytes.fromhex(wanted)}
        grown=clusters(fs)
        assert grown[:-extra]==chain and len(set(grown))==len(grown)==len(raw)//512
        assert describe(fs)[0]==resource
    sectors.update(edited)
    return dict(physical=False,source=PIN,trial=wanted,extra_sectors=extra)


class Home46(Observed):
    def route_begin(self):
        # PC44 addresses do not apply here. Use the unmodified external
        # input gates, complete screen oracle, and a failure-only deadline.
        Navi.route_begin(self)
        self.baseline88=self.full
        self.full=unconnected()
        self.first_park=self.stop_reason=None
        self.retain_bad89=self.retain_first89=True
        self.first_frame89=None
        self.bad_frame89=None

    def route_end(self):
        result=Navi.route_end(self)
        if self.first_frame89:
            with (self.output.parent/'first-marker.png').open('xb') as f:
                screen(self.first_frame89).save(f,format='PNG')
        if self.bad_frame89:
            n,frame=self.bad_frame89
            picture=screen(frame)
            if picture:
                with (self.output.parent/f'bad-marker{n}.png').open('xb') as f:
                    picture.save(f,format='PNG')
        return result


RETURN_BUTTON='dae84157efe3f986d49527302ac183c94c2e775ff8979690a7ea0f65096ee855'


def home_target(pic,home):
    # Pin the exact AA return label and icon from the visually checked frame.
    if pic is None:return False
    regions=((0,0,280,60),(0,397,400,480),(544,8,553,52),(776,8,784,52))
    if not all(pic.crop(box)==home.crop(box) for box in regions):return False
    if pic.crop(BUTTON)==home.crop(BUTTON):return False
    if sha256(pic.crop(BUTTON).tobytes()).hexdigest()!=RETURN_BUTTON:return False
    return sum(1 for r,g,b in pic.crop((554,12,755,48)).getdata() if min(r,g,b)>209)>70


class Touch46(Home46):
    previous_button=None

    def ready_button(self,pic,now):
        return True

    def request_return(self):
        self.report_key('map-home')
        self.phase='waiting-home'
        self.contact_tick=self.clock_ticks()
        self.tap(142,34)

    def inspect_projection(self):
        super().inspect_projection()
        if self.phase!='waiting-home':return
        now=self.clock_ticks()
        if now-self.contact_tick>=8*v.GUEST_TICKS_PER_SECOND:
            self.stop_reason='no-parked-home'
            self.closing.set()
            return
        u=self.uart.output
        p=self.phone_port
        if (u.count(b'I30_HOME enter')!=2 or u.count(b'I30_HOME leave')!=1
                or u.count(PARK)!=1 or u.count(RESUME) or p.focus!=2
                or p.sent!=30 or p.acks!=30 or p.in_flight or p.tls is not self.owner89):
            self.previous_button=None
            return
        pic=screen(self.last_frame)
        if not home_target(pic,self.home):
            self.previous_button=None
            return
        state=pic.crop(BUTTON).tobytes()
        if self.previous_button!=state:
            self.previous_button=state
            self.button_tick=now
            return
        if (now-self.button_tick)*1000<350*v.GUEST_TICKS_PER_SECOND:return
        if not self.ready_button(pic,now):return
        self.report_key('home-aa')
        self.phase='return'
        self.tap(664,30)


def run(tag,mode):
    from check89_guest import main
    if not __debug__ or not tag.startswith('mtls89render') or not tag.isalnum():
        raise ValueError('fresh local renderer observation required')
    guest=Touch46 if tag.startswith('mtls89renderTouch') else Home46
    profile=profile_id(tag)
    main(tag,'retire',mode,guest=guest,home=True,renderer=profile)


if __name__=='__main__':
    if sys.argv[1:]==['build']:build()
    elif sys.argv[1:]==['sibling']:build(47)
    elif sys.argv[1:]==['session']:build(48)
    elif sys.argv[1:]==['audio']:build(49)
    elif sys.argv[1:]==['player']:build(50)
    elif sys.argv[1:]==['sample']:build(51)
    elif sys.argv[1:]==['status']:build(52)
    else:run(*sys.argv[1:])
