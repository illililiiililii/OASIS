/* PC Home, read-only BT / USB title card. Keep the open icon clear.
 * The caller owns a bounded, terminated copy, never the shared title. */
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_FOLDER88)
#error PC-only playback card requires the bounded path parser
#endif
static void paint_player89(CE_HANDLE dc,unsigned controls,CE_WCHAR *title,const CE_WCHAR *status)
{
    const int bt=(controls & HOME_AV_SOURCE_MASK)==HOME_AV_BT;
    const CE_WCHAR *name=bt ? L"Bluetooth" : L"USB";
    const unsigned literal=TEXT_END_ELLIPSIS | 0x800U; /* DT_NOPREFIX */
    CE_WCHAR *detail=0;
    const CE_WCHAR *main=title;
    const unsigned unavailable=controls & (HOME_AV_MEDIA_EMPTY | HOME_AV_MEDIA_ERROR |
                                          HOME_AV_MEDIA_WAITING | HOME_AV_MEDIA_LOADING);
    if(unavailable) {
        /* Never label an old song as the current item on a device change. */
        main=controls & HOME_AV_MEDIA_ERROR ? L"장치를 읽을 수 없음" :
             controls & HOME_AV_MEDIA_EMPTY ? L"재생 가능한 파일 없음" :
             controls & HOME_AV_MEDIA_LOADING ? L"읽는 중" : L"연결 대기";
        status=0;
    } else {
        if(bt) {
            for(unsigned i=0;title[i];++i) {
                if(title[i]==31 && !detail) {
                    title[i]=0;
                    detail=title+i+1;
                } else if(title[i]<32)title[i]=L' ';
            }
        } else main=usb_caption88(title,&detail);
        if(!*main)main=L"곡 정보 없음";
    }
    i30_ui_text(dc,home_state.body,name,(CeRect){436,102,594,144},I30_UI_MUTED,0);
    if(status)
        i30_ui_text(dc,home_state.body,status,(CeRect){595,102,727,144},
                    controls & HOME_AV_PLAYING ? I30_UI_TEXT : I30_UI_MUTED,2);
    i30_ui_text(dc,home_state.heading,main,(CeRect){436,147,764,214},
                controls & HOME_AV_MEDIA_ERROR ? I30_UI_WARNING : I30_UI_TEXT,literal);
    if(detail && *detail)
        i30_ui_text(dc,home_state.body,detail,(CeRect){436,225,764,267},I30_UI_MUTED,literal);
}
