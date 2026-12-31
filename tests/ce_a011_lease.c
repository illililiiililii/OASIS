/* Replay ARM receiver observations through the real route and lease readers.
 * Each row is a snapshot, not a synthetic UI refresh interval. */
#define OASIS_MEDIA77
#define OASIS_ROUTE78
#define OASIS_SNAPSHOT80
#define OASIS_BOUND79
#define OASIS_TOUCH78
#define OASIS_REFRESH80
#define OASIS_STATUS92
#define OASIS_CHIME66
#define OASIS_ROUTE96_VIEW
#define OASIS_NEXT99
#define exercise legacy_exercise
#include "ce_settings63.c"
#undef exercise

static int same_text(const W *actual,const W *expected){
    while(*actual && *actual==*expected){actual++;expected++;}
    return *actual==*expected;
}

int exercise(void){
    static const U samples[]={A011_SAMPLES};
    for(U i=0;i<sizeof(samples)/sizeof(*samples);i++){
        events=samples[i];
        U status=observe61();
        const W *lease=snapshot77(status);
        U route=settings55.path96;
        if(opens!=closes)return 1;
        if(!events){
            if(status || route || !same_text(lease,L"AA 대기"))return 2;
            continue;
        }
#ifdef A011_OPENING
        if(!(events&8)){
            if((events&~2U)!=129U || status!=((events&2)?2:1) || route ||
               !same_text(lease,L"미확인"))return 8;
            continue;
        }
#endif
        if(status!=((events&2)?2:1) || route!=ROUTE96_SPLIT)return 3;
        if(!same_text(music_label96(route),L"이번 연결   BT 음악 / USB 안내"))return 4;
        if(!same_text(lease,events&16?L"AA 점유 중":L"AA 미점유"))return 5;
        if(pending99(route,0) || !pending99(route,1))return 6;
        if(!same_text(preference99(route,0),L"Bluetooth") ||
           !same_text(preference99(route,1),L"다음 연결  USB"))return 7;
    }
    return 0;
}
