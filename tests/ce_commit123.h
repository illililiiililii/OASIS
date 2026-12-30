/* Stop on the final credit, exactly as the synthetic CE peer does. */
static unsigned sends123;
static int send123(void *ctx,unsigned ch,unsigned flags,const uint8_t *b,unsigned n)
{
    if (ch==6) {
        ++sends123;
#ifdef OASIS_COMMIT123
        if (sends123!=writes) return 0;
#endif
#ifdef FAIL123
        if (sends123==12U) return 0;
#endif
    }
    return credit92(ctx,ch,flags,b,n);
}

int exercise(void)
{
    const I30SecureChannel wire={.send=send123,.audio_slots=slots};
    Projection v={.wire=&wire,.window=(CE_HANDLE)1,.audio_output=&device,.usb_audio=1,
                  .external91=1,.audio_focused=1,.guidance_state=CONFIGURED};
    static const uint8_t start[]={0x80,1,8,37,16,0},stop[]={0x80,2};
    if (!guidance_message(&v,0,START,start,sizeof(start))) return 1;
    I30TrialChannels *c=v.shared_audio;
    for (unsigned i=0;i<12U;++i) {
        if (credits!=i || c->pending[1]) return 2;
        for (unsigned j=0;j<320U;++j) {
            unsigned x=i*320U+j;
            message[10+2*j]=(uint8_t)x;
            message[11+2*j]=(uint8_t)(x>>8);
        }
        if (!guidance_message(&v,0,DATA,message,650)) return 3;
        ++submitted;
#ifdef REFUSE123
        if (i==11) busy_writes=1;
#endif
        for (unsigned k=0;k<30 && credits==i;++k) {
            if (!pump_shared_audio(&v)) {
#ifdef FAIL123
                if (i==11 && sends123==12 && credits==11 && writes==12 && c->ack_failed &&
                    c->audio.output_blocked && !bad_pcm && !pump_shared_audio(&v) &&
                    sends123==12 && writes==12) return 0;
#endif
                return 4;
            }
            if (bad_pcm || credits>submitted || c->pending[1]!=submitted-credits) return 5;
#ifdef REFUSE123
            if (i==11 && v.busy_deadline) {
                if (writes!=11 || credits!=11 || sends123!=11 ||
                    c->audio.queue.used[1]!=I30_MIX_BLOCK_BYTES) return 6;
                ++peak;
#if defined(REVOKE123)
                v.window=(CE_HANDLE)2;
                if (!pump_shared_audio(&v) || v.audio_output || v.audio_focused || loss92!=1) return 7;
#elif defined(CANCEL123)
                if (!guidance_message(&v,0,STOP,stop,sizeof(stop))) return 8;
#endif
#if defined(REVOKE123) || defined(CANCEL123)
                now+=200;
                if (!pump_shared_audio(&v) || c->pending[1] || c->guide_bytes ||
                    writes!=11 || sends123!=11 || credits!=11 || bad_pcm) return 9;
                result92(&v);
                return 0;
#endif
            }
#endif
            if (credits==i) now+=4;
        }
        if (credits!=submitted) return 10;
        if (i!=11) now+=20;
    }
    if (!guidance_message(&v,0,STOP,stop,sizeof(stop))) return 11;
    now+=240;
    if (!pump_shared_audio(&v) || credits!=12 || sends123!=12 ||
        c->pending[1] || c->guide_bytes || c->audio.queue.used[1] || bad_pcm) return 12;
    result92(&v);
    return 0;
}
