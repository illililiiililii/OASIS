/* Rendering fixture for the no-phone PC51 trial only.
 * No radio mapping, capabilities, media controls or real player input. */
#if !defined(OASIS_PLAYER89) || defined(I30_DEVICE_BUILD)
#error not a product build
#endif
static void paint_sample89(CE_HANDLE dc)
{
    const unsigned page=(settings55.update61>>11)&3;
    static const CE_WCHAR *const captions[]={
        L"물빛 & 바람\037오후의 해안선",
        L"\\USB\\겨울 산책\\눈 내린 골목.mp3",
        L"저녁 노을이 내려앉은 조용한 바닷길\037남쪽 바다 & 푸른 산",
        L"\\USB\\겨울 산책\\지난 곡.mp3"};
    CE_WCHAR local[HOME_AV_TITLE_CAPACITY];
    unsigned i=0;
    while(i<HOME_AV_TITLE_CAPACITY-1 && captions[page][i]) {
        local[i]=captions[page][i];
        ++i;
    }
    local[i]=0;
    const unsigned controls=page==3 ? HOME_AV_USB|HOME_AV_MEDIA_ERROR :
                    page==1 ? HOME_AV_USB|HOME_AV_PAUSED : HOME_AV_BT|HOME_AV_PLAYING;
    paint_player89(dc,controls,local,page==1 ? L"일시 정지":L"재생 중");
    i30_ui_text(dc,home_state.body,L"표시 예시",(CeRect){436,286,764,342},I30_UI_MUTED,I30_UI_CENTER);
    OutputDebugStringW(page==0 ? L"O89 card0\r\n" : page==1 ? L"O89 card1\r\n" :
                       page==2 ? L"O89 card2\r\n" : L"O89 card3\r\n");
}
