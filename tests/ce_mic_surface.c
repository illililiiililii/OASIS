/* Real projection visibility rules, with a simulated map and a render-pending event. */
#define I30_CE_WAVE_NATIVE 1
#define I30_CE_WAVE_CAPTURE 1
#include "../src/ce/ce_aa_projection.c"

static int hidden, camera, revoke_on_sample, display_revoked;
#ifdef CAMERA_HANDOFF161
static unsigned revoke_at, checks;
#endif
#define PROJECTION ((CE_HANDLE)1)
#define MAP ((CE_HANDLE)2)
#define CAMERA ((CE_HANDLE)3)
#define SIGNALED ((CE_HANDLE)4)

CE_HANDLE CreateEventW(void *security, int manual, int initial, const CE_WCHAR *name)
{
    (void)security; (void)manual; (void)initial;
    const CE_WCHAR *expected = I30_STOCK_CAMERA_ACTIVE;
    while (*expected && *name == *expected) {
        ++name;
        ++expected;
    }
    return *name == *expected ? CAMERA : SIGNALED;
}
int CloseHandle(CE_HANDLE handle) { (void)handle; return 1; }
uint32_t GetLastError(void) { return CE_ERROR_ALREADY_EXISTS; }
uint32_t WaitForSingleObject(CE_HANDLE handle, uint32_t ms)
{
    (void)ms;
    /* LibSystem can revoke permission before the camera latch is set. */
    if (handle == CAMERA && revoke_on_sample)
        display_revoked = 1;
    if (handle == SIGNALED && display_revoked)
        return 258U;
    return handle == CAMERA && !camera ? 258U : 0U;
}
int IsWindowVisible(CE_HANDLE w) { return w == MAP || (w == PROJECTION && !hidden); }
CE_HANDLE FindWindowW(const CE_WCHAR *c, const CE_WCHAR *t)
{
    (void)c; (void)t;
#ifdef CAMERA_HANDOFF161
    if (++checks == revoke_at) camera = 1;
#endif
    return PROJECTION;
}
CE_HANDLE GetWindow(CE_HANDLE w, unsigned r)
{
    return w == PROJECTION && (r == CE_GW_NEXT || r == CE_GW_OWNER) ? MAP : 0;
}
int32_t GetWindowLongW(CE_HANDLE w, int r) { (void)w; (void)r; return 0; }
int GetClientRect(CE_HANDLE w, CeRect *rect)
{
    *rect = (CeRect){0, 0, I30_VIDEO_WIDTH, I30_VIDEO_HEIGHT};
    return w == PROJECTION;
}
int exercise(void)
{
    static Projection video = {.window = PROJECTION, .usb_audio = 1, .microphone = 1, .mic_frame_ready = 1,
                               .state = STREAMING, .granted_focus = PROJECTED};
    if (!capture_allowed(&video))
        return 1;
    camera = 1;
    if (capture_allowed(&video))
        return 2;
    camera = 0;
    hidden = 1;
    if (i30_projection_surface() != PROJECTION)
        return 3;
    if (capture_allowed(&video))
        return 4;
    hidden = 0;
    revoke_on_sample = 1;
    if (i30_stock_display_safe())
        return 5;
    revoke_on_sample = display_revoked = 0;
    if (!i30_stock_display_safe())
        return 6;
    return 0;
}
