/* A one-credit peer may send STOP immediately on receiving credit 5.
 * 5 * 1024 mono samples ends on the sixteenth mixer block. */
static unsigned attempts151,at_credit151;
static int credit151(void *ctx,unsigned channel,unsigned flags,const uint8_t *p,unsigned n)
{
    if (channel==6 && ++attempts151==5) {
        at_credit151=writes;
#ifdef FAIL151
        return 0;
#endif
    }
    return credit92(ctx,channel,flags,p,n);
}

int exercise(void)
{
    const I30SecureChannel wire={.send=credit151,.audio_slots=slots};
    Projection v={.wire=&wire,.window=(CE_HANDLE)1,.audio_output=&device,.usb_audio=1,
                  .external91=1,.audio_focused=1,.guidance_state=CONFIGURED};
    static const uint8_t start[]={0x80,1,8,37,16,0},stop[]={0x80,2};
    if (!guidance_message(&v,0,START,start,sizeof(start))) return 1;
    I30TrialChannels *c=v.shared_audio;
    unsigned injected=0;
    for (unsigned i=0;i<5;++i) {
        if (credits!=i || c->pending[1] || !packet92(&v)) return 2;
        for (unsigned j=0;j<48 && credits==i;++j) {
#ifdef REJECT151
            if (writes==15 && !injected) busy_writes=injected=1;
#endif
            if (!pump_shared_audio(&v)) {
#ifdef FAIL151
                if (writes==16 && credits==4 && attempts151==5 && c->ack_failed &&
                    c->audio.output_blocked && !bad_pcm && !pump_shared_audio(&v) &&
                    attempts151==5 && writes==16) return 0;
#endif
                return 3;
            }
#ifdef CANCEL151
            if (injected && !busy_writes) {
                if (writes!=15 || attempts151!=4 || credits!=4 || !c->pending[1]) return 4;
                if (!guidance_message(&v,0,STOP,stop,sizeof(stop))) return 5;
                now+=240;
                if (!pump_shared_audio(&v) || writes!=15 || credits!=4 ||
                    c->guide_bytes || c->pending[1] || bad_pcm) return 6;
                return 0;
            }
#endif
            if (credits==i) now+=4;
        }
        if (credits!=submitted || bad_pcm) return 7;
    }
    if (attempts151!=5 || !guidance_message(&v,0,STOP,stop,sizeof(stop))) return 8;
    now+=240;
    if (!pump_shared_audio(&v) || bad_pcm || credits!=5 || c->guide_bytes || c->pending[1]) return 9;
    peak=at_credit151;
    peak_writes=injected+2U*busy_writes;
    result92(&v);
    return 0;
}
