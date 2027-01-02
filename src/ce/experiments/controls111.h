/* Enhanced CE settings. The entire OEM row remains the touch target.
 * Values come from the existing settings snapshot, never the last tap. */
enum { BUTTON111, NEXT111, CYCLE111, OFF111, ON111 };
enum { ACCENT111=0xffd582, TRACK111=0x79563d, ON_TRACK111=0xd17e24 };

static void capsule111(H dc,int left,int y,int width,int knob,U color)
{
    /* Filled horizontal chords, mirrored about y. The brush is local to this paint. */
    static const uint8_t track[]={12,9,7,6,5,4,3,3,2,2,1,1,1,0,0,0,0};
    static const uint8_t thumb[]={9,7,5,4,3,2,2,1,1,0,0,0,0};
    int radius=knob?13:17;
    const uint8_t *edge=knob?thumb:track;
    H brush=CreateSolidBrush(color);
    if(!brush)return;
    for(int i=0,j;i<radius;i=j){
        j=i+1;
        while(j<radius && edge[i]==edge[j])++j;
        int inset=edge[i];
        CeRect band={left+inset,y-radius+i,left+width-inset,y-radius+j};
        if(j==radius)band.bottom=y+radius-i;
        FillRect(dc,&band,brush);
        if(j<radius){
            band.top=y+radius-j;
            band.bottom=y+radius-i;
            FillRect(dc,&band,brush);
        }
    }
    DeleteObject(brush);
}

static void control111(H dc,CeRect box,const W *text,int kind,int down)
{
    int mid=(box.top+box.bottom)/2;
#ifdef OASIS_FRESH113
    /* Short action slots must never move a switch or caption outside the cell. */
    if((kind==ON111 || kind==OFF111) && box.right-box.left<160)kind=BUTTON111;
#endif
    if(kind==ON111 || kind==OFF111){
        int on=kind==ON111;
        int left=box.right-88;
        capsule111(dc,left,mid,76,0,down?I30_UI_FOCUS:on?ON_TRACK111:TRACK111);
        capsule111(dc,left+(on?46:4),mid,26,1,down?I30_UI_ACTIVE_LOW:I30_UI_TEXT);
        box.right=left;
        i30_ui_text(dc,home_state.clock_body,text,box,on?ACCENT111:I30_UI_TEXT,I30_UI_CENTER);
        return;
    }
    paint_action_surface(dc,box,down,0);
    if(kind==NEXT111 || kind==CYCLE111){
        int x=box.right-26;
        H ink=CreateSolidBrush(ACCENT111);
        if(ink && kind==NEXT111){
            for(int i=0;i<7;++i){
                FillRect(dc,&(CeRect){x+i,mid-8+i,x+i+3,mid-5+i},ink);
                FillRect(dc,&(CeRect){x+i,mid+5-i,x+i+3,mid+8-i},ink);
            }
        }else if(ink){
            for(int i=0;i<5;++i){
                FillRect(dc,&(CeRect){x-i,mid-8+i,x+i+2,mid-7+i},ink);
                FillRect(dc,&(CeRect){x-i,mid+7-i,x+i+2,mid+8-i},ink);
            }
        }
        if(ink)DeleteObject(ink);
        box.right-=28;
    }
    i30_ui_text(dc,home_state.clock_body,text,box,I30_UI_TEXT,I30_UI_CENTER);
}

static int kind111(int page,int i)
{
#ifdef OASIS_LAB94
    if(page==LAB94)return i==0 ? CYCLE111 : i!=2 ? NEXT111 :
        settings55.lab94&FAST94 ? ON111 : OFF111;
#endif
    if(page==START63){
        if(i==4)return NEXT111;
        if(i==1 || i==2){
            int v=home_state.options[i-1];
            return v<0?BUTTON111:v?ON111:OFF111;
        }
        return CYCLE111;
    }
    if(page==PANEL61_AUDIO){
        if(i==2)return settings55.routing61&16?ON111:OFF111;
        if(i==3)return settings55.sleep_preview?ON111:OFF111;
        return CYCLE111;
    }
    if(page==HOME63)return CYCLE111;
    if(page==LINK63 && i!=3)return NEXT111;
    if(page==RESET63 || (page==USB63 && i!=0) || (page==REVIEW63 && i==4) ||
       page==MEDIA63 || page==INFO63)return NEXT111;
    return BUTTON111;
}
