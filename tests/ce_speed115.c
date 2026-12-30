#include "../src/ce/experiments/speed115.h"
int exercise(void)
{
    Speed115 s={3,100,GNSS115,1,1,36};
    if(speed115(s,3,109,10,36)!=36)return 1;
    if(speed115(s,3,110,10,36) || speed115(s,3,99,10,36) ||
       speed115(s,3,100,0,36) || speed115(s,3,100,UINT32_MAX,36) ||
       speed115(s,4,100,10,36) || speed115(s,3,100,10,35))return 2;
    s.observed_ms=UINT32_MAX-3;
    if(speed115(s,3,5,10,36)!=36 || speed115(s,3,6,10,36))return 3;
    for(int i=-1;i<=5;i++){
        s.source=i;
        if(i!=GNSS115 && speed115(s,3,5,10,36))return 4;
    }
    s.source=GNSS115;
    s.fix_valid=0;
    if(speed115(s,3,5,10,36))return 5;
    s.fix_valid=1;
    s.speed_valid=-1;
    if(speed115(s,3,5,10,36))return 6;
    s.speed_valid=1;
    s.kmh=-1;
    if(speed115(s,3,5,10,36))return 7;
    return 0;
}
