/* Only in the isolated no-phone preview. Real manual events, simulated producer.
 * Own four handles in the test image, never reset or set anybody else's event. */
extern H fixture78[4];
extern unsigned phase78;
static void step78(void){
    static const W *const names[]={L"OASIS.61.Service",L"OASIS.61.DSP",
                                  L"OASIS.77.Monitor",L"OASIS.77.Wave"};
    /* 0 -> service only -> monitor -> active -> released -> disconnected */
#ifdef OASIS_MEDIA81
    static const unsigned masks[]={1,7,15,7,0};
#else
    static const unsigned masks[]={3,7,15,7,0};
#endif
#ifdef OASIS_SWITCH82
    /* Drop every fixture handle before changing the publisher. */
    unsigned software=phase78>=5;
    unsigned mask=masks[phase78%5];
    phase78=phase78==9 ? 0 : phase78+1;
#else
    unsigned mask=masks[phase78];
    phase78=phase78==4 ? 0 : phase78+1;
#endif
    for(unsigned i=0;i<4;i++){
        if(!(mask&(1u<<i))){
            if(fixture78[i])CloseHandle(fixture78[i]);
            fixture78[i]=0;
        }else if(!fixture78[i]){
            const W *name=names[i];
#ifdef OASIS_SWITCH82
            if(software && i==1)name=L"OASIS.61.SW";
#endif
            H h=CreateEventW(0,1,1,name);
            if(h && GetLastError()==CE_ERROR_ALREADY_EXISTS){CloseHandle(h);return;}
            fixture78[i]=h;
        }
    }
}
