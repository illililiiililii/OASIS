/* Same receiver, bounded refusal count. No fault reset, no assumed recovery. */
    unsigned began164=now, blocked164=0;
    for (unsigned i=0;i<32 && v.audio_focused && writes==17;++i) {
        now+=16;
        unsigned prior=busy_writes;
        if (!pump_shared_audio(&v) || prior-busy_writes>1 || bad_pcm || busy93 ||
            credits!=5 || credits100!=writes-17 || v.shared_audio->ack_failed || v.goodbye_sent)
            return 170;
        if (prior!=busy_writes && !blocked164) blocked164=now;
        if (blocked164 && writes==17 && v.audio_focused &&
            v.busy_deadline!=v.shared_audio_time+250U-(now-blocked164)) return 171;
        if (i==8 && (!v.audio_focused || !blocked164 || !video101(&v,4))) return 172;
    }
    unsigned age164=now-began164, wait164=now-blocked164, second164=credits100;
    if (!blocked164 || busy_writes || v.busy_deadline || v.shared_audio->pending[1] ||
        v.shared_audio->guide_bytes || v.shared_audio->audio.queue.used[1]) return 173;
#if REJECT94==22
    /* All 17 retries on session 38 failed. Peer explicitly requests 39. */
    if (writes!=17 || credits100 || v.audio_output || v.audio_focused || releases!=2 ||
        loss92!=2 || v.guidance_state!=CONFIGURED || !guidance_message(&v,0,STOP,stop,2)) return 174;
    static const uint8_t third[]={0x80,1,8,39,16,0};
    requested100=2;
    if (!audio_focus(&v,request,sizeof(request)) || !v.audio_focused || answers100!=2 ||
        acquires!=2 || v.audio_output!=&device || !guidance_message(&v,0,START,third,sizeof(third)) ||
        v.guidance_session!=39 || v.shared_audio->guide_bytes) return 175;
    fresh_ramp100=2;
    for (unsigned i=0;i<320;++i) {
        unsigned x=14000U+i;
        message[10+2*i]=(uint8_t)x;
        message[11+2*i]=(uint8_t)(x>>8);
    }
    if (!guidance_message(&v,0,DATA,message,650) || credits100 || writes!=17) return 176;
    for (unsigned i=0;i<4 && writes==17;++i) {
        now+=16;
        if (!pump_shared_audio(&v)) return 177;
    }
#else
    if (v.guidance_session!=38 || loss92!=1 || releases!=1 || answers100!=1) return 178;
#endif
    if (!v.audio_focused || writes!=18 || credits100!=1 || credits!=5 || bad_pcm || busy93 ||
        v.shared_audio->ack_failed || v.shared_audio->pending[1] || v.shared_audio->guide_bytes ||
        !guidance_message(&v,0,STOP,stop,2) || !video101(&v,5)) return 179;
    volatile uint32_t *trace164=(volatile uint32_t *)0x10a300;
    trace164[0]=age164; trace164[1]=wait164; trace164[2]=busy_writes;
    trace164[3]=loss92; trace164[4]=releases; trace164[5]=video_acks101;
    trace164[6]=second164; trace164[7]=v.guidance_session;
