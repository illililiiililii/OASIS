/* Continue persistent163 from the exact second loss. Only the peer may
 * request a new focus. Never erase the outstanding WaveOut fault budget. */
    if (trace163[0]!=272 || trace163[1]!=256 || busy_writes!=77 ||
        video_acks101!=5 || writes!=17 || answers100!=1 || credits100) return 180;
    unsigned next_video=6;
    for (unsigned epoch=2;epoch<=6;epoch++) {
        uint8_t open[]={0x80,1,8,(uint8_t)(37+epoch),16,0};
        requested100=epoch;
        if (v.audio_output || v.audio_focused || !audio_focus(&v,request,sizeof(request)) ||
            !v.audio_focused || answers100!=epoch || acquires!=epoch || v.audio_output!=&device ||
            !guidance_message(&v,0,START,open,sizeof(open)) || v.guidance_session!=37+epoch ||
            v.shared_audio->guide_bytes || credits100 || v.busy_deadline) return 181;
        fresh_ramp100=epoch;
        for (unsigned i=0;i<320;i++) {
            unsigned x=10000U+2000U*epoch+i;
            message[10+2*i]=(uint8_t)x;
            message[11+2*i]=(uint8_t)(x>>8);
        }
        unsigned left=busy_writes;
        if (!guidance_message(&v,0,DATA,message,650) || credits!=5 || writes!=17 ||
            credits100 || busy_writes!=left) return 182;
        unsigned begin=now,first=0;
        for (unsigned poll=0;poll<32 && v.audio_focused && writes==17;poll++) {
            now+=16;
            unsigned before=busy_writes;
            if (!pump_shared_audio(&v) || before-busy_writes>1 || busy93 ||
                bad_pcm || credits!=5 || credits100!=writes-17 || v.goodbye_sent ||
                v.shared_audio->ack_failed || (writes>17 && before)) return 183;
            if (!first && before!=busy_writes) first=now;
            if (first && writes==17 && v.audio_focused &&
                v.busy_deadline!=v.shared_audio_time+250U-(now-first)) return 184;
            if (poll==8 && (!v.audio_focused || !first || !video101(&v,next_video++))) return 185;
        }
        if (first!=begin+16 || v.busy_deadline || v.shared_audio->pending[1] ||
            v.shared_audio->guide_bytes || v.shared_audio->audio.queue.used[1]) return 186;
        if (epoch<6) {
            if (v.audio_focused || v.audio_output || v.guidance_state!=CONFIGURED ||
                loss92!=epoch+1 || releases!=loss92 || now-first!=256 ||
                left-busy_writes!=17 || credits100 || writes!=17) return 187;
        } else if (busy_writes || !v.audio_focused || left!=9 || now-first!=144 ||
                   v.audio_output!=&device || writes!=18 || credits100!=1 ||
                   releases!=6 || loss92!=6 || bad_pcm) return 188;
        if (!guidance_message(&v,0,STOP,stop,sizeof(stop)) ||
            !video101(&v,next_video++)) return 189;
    }
    trace163[0]=REJECT94-busy_writes; trace163[1]=v.guidance_session;
    trace163[2]=answers100; trace163[3]=loss92; trace163[4]=releases;
    trace163[5]=video_acks101; trace163[6]=credits100; trace163[7]=writes;
