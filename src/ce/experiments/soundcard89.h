/* Enhanced PC Home. A saved preference and an observed wave lease
 * answer different questions. Neither proves an audible BT or call route. */
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_MEDIA77) || !defined(OASIS_SNAPSHOT80) || !defined(OASIS_REFRESH80)
#error Requires the PC device monitor with checked snapshots
#endif
static const W *snapshot77(int state);
static int refresh_sound89(U mode)
{
    if(home_state.settings_open)return 0;
    const W *value=mode ? snapshot77(mode) : 0;
    if(value==settings55.lease77)return 0;
    settings55.lease77=value;
    /* An active stock source takes precedence. No AV or transport action. */
    return !((home_state.radio>>16)&255U) && !(home_state.radio_controls&HOME_AV_SOURCE_MASK);
}

static int paint_sound89(H dc)
{
    Settings55 *s=&settings55;
    if(!s->status61)return 0;
    const int option=home_state.options[2];
    const W *pref=option==0 ? L"Bluetooth" : option==1 ? L"USB" : L"확인 필요";
    const W *device=s->status61==4 || !s->lease77 ? L"미확인" : s->lease77;
    H body=home_state.body;
    i30_ui_text(dc,home_state.heading,L"Android Auto",(CeRect){440,105,760,165},I30_UI_TEXT,0);
    i30_ui_text(dc,body,L"음악 출력 설정",(CeRect){440,224,609,282},I30_UI_MUTED,0);
    i30_ui_text(dc,body,pref,(CeRect){614,224,760,282},I30_UI_TEXT,2);
    i30_ui_fill(dc,(CeRect){440,282,760,283},I30_UI_RULE);
    i30_ui_text(dc,body,L"오디오 장치",(CeRect){440,284,609,344},I30_UI_MUTED,0);
    i30_ui_text(dc,body,device,(CeRect){614,284,760,344},I30_UI_TEXT,2);
    return 1;
}
