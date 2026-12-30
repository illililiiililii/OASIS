/* ARM GDI ownership and bounds on every control, including failed allocation. */
#define OASIS_HOME54
#define OASIS_HOME55
#define OASIS_HOME56
#define OASIS_HOME58
#define OASIS_HOME59
#define OASIS_HOME60
#define OASIS_HOME61
#define OASIS_HOME62
#define OASIS_NATIVE55
#define OASIS_SETTINGS63
#define OASIS_FRESH113
#define OASIS_CONTROLS111
#define I30_NATIVE_CLOCK
#include "../src/ce/gd13my_home.c"

HomeState home_state;
Settings55 settings55;
static unsigned live,peak,attempt,fail,errors,labels;
static CeRect bounds;
static H dc113=(H)32;

static void check113(H dc,const CeRect *r)
{
    if(dc!=dc113 || r->top<bounds.top || r->left<bounds.left ||
       r->right>bounds.right || r->bottom>bounds.bottom ||
       r->right<=r->left || r->bottom<=r->top)++errors;
}

H CreateSolidBrush(uint32_t rgb)
{
    if(++attempt==fail)return 0;
    for(unsigned h=1;h<=8;h<<=1)if(!(live&h)){
        live|=h;
        if(live>peak)peak=live;
        return (H)h;
    }
    ++errors;
    return 0;
}

int DeleteObject(H h)
{
    if(!h || !(live&(unsigned)h))++errors;
    live&=~(unsigned)h;
    return 1;
}

int FillRect(H dc,const CeRect *r,H h)
{
    check113(dc,r);
    if(!h || !(live&(unsigned)h))++errors;
    return 1;
}

int StretchDIBits(H dc,int x,int y,int w,int h,int a,int b,int c,int d,
                  const void *src,const void *desc,unsigned mode,uint32_t rop)
{
    check113(dc,&(CeRect){x,y,x+w,y+h});
    return fail?0:h;
}

int DrawTextW(H dc,const W *text,int length,CeRect *r,uint32_t flags)
{
    check113(dc,r);
    if(!text || !*text || length!=-1 || flags!=(I30_UI_CENTER|I30_UI_SINGLE_LINE))++errors;
    ++labels;
    return 20;
}

H SelectObject(H dc,H obj){return 0;}
int SetBkMode(H dc,int mode){return 1;}
uint32_t SetTextColor(H dc,uint32_t color){return 0;}

int exercise(void)
{
    const CeRect boxes[]={{530,153,764,203},{400,145,590,191},{677,409,764,459}};
    for(unsigned b=0;b<3;++b)for(int kind=0;kind<5;++kind)
        for(int down=0;down<2;++down)for(fail=0;fail<=6;++fail){
            bounds=boxes[b];
            attempt=labels=0;
            control111(dc113,bounds,L"확인",kind,down);
            if(errors || live || labels!=1 || !attempt)return 1+kind;
        }
    if(peak!=7)return 6; /* handles 1|2|4 */
    for(int v=-1;v<=1;v++){
        home_state.options[0]=v;
        if(kind111(START63,1)!=(v<0?BUTTON111:v?ON111:OFF111))return 7;
    }
    if(kind111(START63,4)!=NEXT111 || kind111(HOME63,0)!=CYCLE111)return 8;
    settings55.routing61=16;
    settings55.sleep_preview=0;
    if(kind111(PANEL61_AUDIO,2)!=ON111 || kind111(PANEL61_AUDIO,3)!=OFF111)return 9;
    return 0;
}
