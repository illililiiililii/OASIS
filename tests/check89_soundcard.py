"""Observe PC49 with a real AA playback lease and after the final STOP."""
from hashlib import sha256
import json,sys
from check89_renderer import Touch46,v,profile_id
from check89_guest import Pilot,main
from check89_navikey import marker,NAVIGATION_MENU_PACKET


class Playback(Pilot):
    # All normal media credits and pacing apply. The test user ends the second
    # playback session from Home, after the last AU is acknowledged.
    release_stop=False

    def final_credit(self):
        return (self.sent_au==66 and self.pcm_session==37 and self.pcm_remaining==0 and
                self.pcm_due is not None and not self.pcm_stopped)

    def pump_playback(self):
        if not self.release_stop and self.final_credit():return
        super().pump_playback()


class Live(Touch46):
    hold_at=None
    stop_at=None

    def inspect_projection(self):
        super().inspect_projection()
        p=self.phone_port
        if (self.phase=='projected' and p.acks==30 and p.final_credit() and p.guide_acks==12
                and p.focus==1 and marker(self.last_frame,29*11)['ok']):
            assert not p.in_flight and p.sent==30 and not p.release_stop
            self.report_key('before')
            self.phase='park'
            self.submit_input(NAVIGATION_MENU_PACKET,self.clock_ticks())

    def ready_button(self,pic,now):
        p=self.phone_port
        if not p.release_stop:
            assert p.final_credit() and p.pcm_last_ack_tick<=now
            self.hold_at=now
            with (self.output.parent/'active-audio.png').open('xb') as f:
                pic.save(f,format='PNG')
            self.active_hash=sha256(pic.tobytes()).hexdigest()
            self.last_ack=p.pcm_last_ack_tick
            p.release_stop=True
            return False
        if not p.pcm_stopped:return False
        if self.stop_at is None:self.stop_at=now
        return now-self.stop_at>=2*v.GUEST_TICKS_PER_SECOND

    def route_end(self):
        r=super().route_end()
        if self.hold_at is not None:
            obs=dict(physical=False,active_frame=self.active_hash,ack=self.last_ack,
                     contact_ready=self.hold_at,stop_sent=self.stop_at,au=66)
            with (self.output.parent/'audio-home.json').open('x') as f:json.dump(obs,f)
        return r


if __name__=='__main__':
    tag,=sys.argv[1:]
    if (not __debug__ or not tag.isalnum() or not tag.startswith('mtls89renderTouchAudioLive')
            or profile_id(tag)!=49):
        raise ValueError('separate PC49 test only')
    # Use the same import identity as the isolated peer guard under -m.
    from check89_soundcard import Live as CanonicalLive
    main(tag,'retire','stages',guest=CanonicalLive,home=True,renderer=49)
