#define OASIS_HOME58
#define OASIS_HOME61
#define exercise previous
#include "ce_settings55.c"
#undef exercise
int exercise(void){
    int result=previous();
    if(result)return result;
    Settings55 s={0};
    if(unpack61(&s.data)!=-1)return 10;
    for(U v=0;v<32;v++){
        if((v&3)==3)continue;
        s.reading=len=0;
        pack61(&s.data,v);
        if(worker55(&s)!=USB55_SAVED)return 11;
        s.reading=1;
        s.data.attenuation=0;
        if(worker55(&s)!=USB55_PREVIEW || unpack61(&s.data)!=(int)v)return 12;
    }
    for(U n=0;n<=100;n++) {
        if(n && n<=80 && n%20==0)continue;
        s.data.attenuation=n;
        if(!export54(&s.data,disk,24)||worker55(&s)!=USB55_READ)return 13;
    }
    return opened!=closed || store_opens!=store_closes || writes!=28 ? 14:0;
}
