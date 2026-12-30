/* Enhanced PC Home. A saved preference and an observed wave lease
 * answer different questions. Neither proves an audible BT or call route. */
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_MEDIA77) || !defined(OASIS_SNAPSHOT80) || !defined(OASIS_REFRESH80)
#error Requires the PC device monitor with checked snapshots
#endif
static const W *snapshot77(int state);
#ifdef OASIS_CARD96
#ifndef OASIS_ROUTE96_VIEW
#error The Home route requires the same checked snapshot as Media
#endif
static const W *music_label96(unsigned path);
#ifdef OASIS_NEXT99
static int pending99(unsigned path,int option);
#endif
#endif
static int refresh_sound89(U mode)
{
    if(home_state.settings_open)return 0;
#ifdef OASIS_CARD96
    const unsigned previous=settings55.path96;
    if(!mode)settings55.path96=0;
#endif
    const W *value=mode ? snapshot77(mode) : 0;
    if(value==settings55.lease77
#ifdef OASIS_CARD96
       && previous==settings55.path96
#endif
    )return 0;
    settings55.lease77=value;
    /* An active stock source takes precedence. No AV or transport action. */
    return !((home_state.radio>>16)&255U) && !(home_state.radio_controls&HOME_AV_SOURCE_MASK);
}

#ifdef OASIS_CARD96
static void sound_row96(H dc,int top,int bottom,const W *label,const W *value)
{
    H body=home_state.body;
    i30_ui_text(dc,body,label,(CeRect){440,top,609,bottom},I30_UI_MUTED,0);
    i30_ui_text(dc,body,value,(CeRect){614,top,760,bottom},I30_UI_TEXT,2);
}
#endif

static int paint_sound89(H dc)
{
    Settings55 *s=&settings55;
    if(!s->status61)return 0;
    const int option=home_state.options[2];
    const W *pref=option==0 ? L"Bluetooth" : option==1 ? L"USB" : L"확인 필요";
    const W *device=s->status61==4 || !s->lease77 ? L"미확인" : s->lease77;
    H body=home_state.body;
    i30_ui_text(dc,home_state.heading,L"Android Auto",(CeRect){440,105,760,165},I30_UI_TEXT,0);
#ifdef OASIS_CARD96
    /* Same snapshot as Media, independent of the saved preference below. */
    i30_ui_text(dc,body,music_label96(s->status61==4 || !s->lease77 ? 0 : s->path96),
                (CeRect){440,165,760,224},I30_UI_TEXT,0);
#ifdef OASIS_NEXT99
    int pending=s->status61!=4 && s->lease77 && pending99(s->path96,option);
    sound_row96(dc,224,282,pending ? L"다음 연결 설정" : L"음악 출력 설정",pref);
#else
    sound_row96(dc,224,282,L"음악 출력 설정",pref);
#endif
    i30_ui_fill(dc,(CeRect){440,282,760,283},I30_UI_RULE);
    sound_row96(dc,284,344,L"오디오 장치",device);
#else
    i30_ui_text(dc,body,L"음악 출력 설정",(CeRect){440,224,609,282},I30_UI_MUTED,0);
    i30_ui_text(dc,body,pref,(CeRect){614,224,760,282},I30_UI_TEXT,2);
    i30_ui_fill(dc,(CeRect){440,282,760,283},I30_UI_RULE);
    i30_ui_text(dc,body,L"오디오 장치",(CeRect){440,284,609,344},I30_UI_MUTED,0);
    i30_ui_text(dc,body,device,(CeRect){614,284,760,344},I30_UI_TEXT,2);
#endif
    return 1;
}
