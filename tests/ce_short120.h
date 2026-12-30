/* Isolated ARM receiver. Twelve successive 20ms mono messages, session 37. */
int exercise(void)
{
    const I30SecureChannel wire={.send=credit92,.audio_slots=slots};
    Projection v={.wire=&wire,.window=(CE_HANDLE)1,.audio_output=&device,.usb_audio=1,
                  .external91=1,.audio_focused=1,.guidance_state=CONFIGURED};
    static const uint8_t start[]={0x80,1,8,37,16,0},stop[]={0x80,2};
    if (!guidance_message(&v,0,START,start,sizeof(start))) return 1;
    for (unsigned i=0;i<12U;++i) {
        for (unsigned j=0;j<320U;++j) {
            unsigned x=i*320U+j;
            message[10+j*2]=(uint8_t)x;
            message[11+j*2]=(uint8_t)(x>>8);
        }
        if (!guidance_message(&v,0,DATA,message,650)) return 2;
        ++submitted;
        if (i==1) {
#ifdef BUSY120
            busy_writes=1;
            if (!pump_shared_audio(&v) || !v.busy_deadline || writes || credits!=1 ||
                v.shared_audio->pending[1]!=1 || bad_pcm) return 3;
            now+=4;
#elif defined(LOSS120)
            v.window=(CE_HANDLE)2;
            if (!pump_shared_audio(&v) || v.audio_focused || v.audio_output || writes ||
                v.shared_audio->pending[1] || loss92!=1 || credits!=1) return 4;
            return 0;
#endif
        }
        if (!pump_shared_audio(&v) || bad_pcm || writes!=i || v.busy_deadline ||
            !v.audio_focused || !v.audio_output || v.shared_audio->ack_failed ||
            v.shared_audio->pending[1]!=submitted-credits || credits>writes+1) return 5;
        if (credits<submitted) ++peak;
        if (submitted-credits>peak_writes) peak_writes=submitted-credits;
        now+=20;
    }
    if (!pump_shared_audio(&v) || writes!=12 || credits!=12 || bad_pcm ||
        v.shared_audio->pending[1] || v.shared_audio->guide_bytes) return 6;
    result92(&v);
    return guidance_message(&v,0,STOP,stop,sizeof(stop)) ? 0 : 7;
}
