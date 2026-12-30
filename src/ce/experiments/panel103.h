/* One full Home repaint on the CE UI thread. No retained bitmap or DC.
 * The destination is BeginPaint's clipped DC, excluding the live map. */
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_SETTINGS63)
#error Isolated enhanced Home composition trial only
#endif
CE_HANDLE CreateCompatibleDC(CE_HANDLE);
CE_HANDLE CreateCompatibleBitmap(CE_HANDLE,int,int);
int DeleteDC(CE_HANDLE);
int BitBlt(CE_HANDLE,int,int,int,int,CE_HANDLE,int,int,uint32_t);

static int owns_panel103(CE_HANDLE window, CE_HANDLE map)
{
    return map && home_state.active && home_state.panel==window && home_state.map==map &&
           !stock_camera_active() && display_allowed(map) && home_state.active &&
           home_state.panel==window && home_state.map==map;
}

static void paint(CE_HANDLE window)
{
    HomePaint ps;
    CE_HANDLE target=BeginPaint(window,&ps);
    if (!target) return;
    const CeRect full={0,0,SCREEN_WIDTH,HOME_HEIGHT};
    CE_HANDLE map=home_state.map;
    if (home_state.settings_open || !encloses(ps.dirty,full)) {
        paint_contents103(target,ps.dirty);
    } else if (owns_panel103(window,map)) {
        CE_HANDLE mem=CreateCompatibleDC(target);
        CE_HANDLE bmp=mem ? CreateCompatibleBitmap(target,SCREEN_WIDTH,HOME_HEIGHT) : 0;
        CE_HANDLE old=bmp ? SelectObject(mem,bmp) : 0;
        int direct=1;
        if (old) {
            paint_contents103(mem,full);
#ifdef OASIS_FOOTER174
            /* Only the footer, media column and header belong to Home.
             * Publish the AA action last. A clipped full blit can expose
             * the action while stock map controls still cover the footer. */
            const CeRect pieces[]={{0,PREVIEW_BOTTOM,MAP_WIDTH,HOME_HEIGHT},
                                  {MAP_WIDTH,PREVIEW_TOP,SCREEN_WIDTH,HOME_HEIGHT},
                                  {0,0,SCREEN_WIDTH,PREVIEW_TOP}};
            direct=0;
            for (unsigned i=0;i<3;i++) {
                const CeRect r=pieces[i];
                if (!owns_panel103(window,map)) break;
                if (!BitBlt(target,r.left,r.top,r.right-r.left,r.bottom-r.top,
                            mem,r.left,r.top,0x00cc0020U)) {
                    direct=1;
                    break;
                }
            }
#else
            direct=owns_panel103(window,map) &&
                !BitBlt(target,0,0,SCREEN_WIDTH,HOME_HEIGHT,mem,0,0,0x00cc0020U);
#endif
            SelectObject(mem,old);
        }
        if (mem) DeleteDC(mem);
        if (bmp) DeleteObject(bmp);
        if (direct && owns_panel103(window,map)) paint_contents103(target,full);
    }
    EndPaint(window,&ps);
}
