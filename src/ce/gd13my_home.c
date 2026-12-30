/* Desktop diagnostic home in the .061 navigation process. Called on its UI thread. */
#include "ce_aa_ui.h"
#include "gd13my_home_clock.h"
#include "gd13my_home_radio.h"
#ifdef OASIS_HOME54
#include "ce_startup_pref.h"
#define W54_(s) L##s
#define W54(s) W54_(s)
enum { AA_ACTION = 16, LINK58 = AA_ACTION+5 };
CE_HANDLE LoadLibraryW(const CE_WCHAR *);
void (*GetProcAddressW(CE_HANDLE,const CE_WCHAR *))(void);
uint32_t GetFileAttributesW(const CE_WCHAR *);
void *LocalAlloc(uint32_t,uint32_t);
void *LocalFree(void *);
extern const uint16_t coast54[];
#include "experiments/home54_options.h"
#ifdef OASIS_HOME55
#include "experiments/settings55.h"
#endif
#endif

CE_HANDLE GetModuleHandleW(const CE_WCHAR *);
CE_HANDLE GetForegroundWindow(void);
int DestroyWindow(CE_HANDLE);
int InvalidateRect(CE_HANDLE, const CeRect *, int);
typedef struct {
    CE_HANDLE dc;
    int erase;
    CeRect dirty;
    int restore, incremental;
    uint8_t reserved[32];
} HomePaint;
CE_HANDLE BeginPaint(CE_HANDLE, HomePaint *);
int EndPaint(CE_HANDLE, const HomePaint *);
int32_t DispatchMessageW(void *);
CE_HANDLE GetParent(CE_HANDLE);
CE_HANDLE CreateRectRgn(int,int,int,int);
int CombineRgn(CE_HANDLE,CE_HANDLE,CE_HANDLE,int);
int SetWindowRgn(CE_HANDLE,CE_HANDLE,int);
int GetTextExtentExPointW(CE_HANDLE, const CE_WCHAR *, int, int, int *, int *, CePoint *);
int StretchDIBits(CE_HANDLE,int,int,int,int,int,int,int,int,const void *,const void *,unsigned,uint32_t);
void OutputDebugStringW(const CE_WCHAR *);
int32_t RegOpenKeyExW(CE_HANDLE, const CE_WCHAR *, uint32_t, uint32_t, CE_HANDLE *);
int32_t RegCreateKeyExW(CE_HANDLE, const CE_WCHAR *, uint32_t, CE_WCHAR *, uint32_t,
                       uint32_t, void *, CE_HANDLE *, uint32_t *);
int32_t RegQueryValueExW(CE_HANDLE, const CE_WCHAR *, uint32_t *, uint32_t *, void *, uint32_t *);
int32_t RegSetValueExW(CE_HANDLE, const CE_WCHAR *, uint32_t, uint32_t, const void *, uint32_t);
int32_t RegCloseKey(CE_HANDLE);

enum {
    WM_DESTROY = 2, WM_PAINT = 15, WM_CANCELMODE = 31, WM_MOUSEACTIVATE = 33,
    WM_MOUSEMOVE = 0x200, WM_DOWN = 0x201, WM_UP = 0x202, WM_CAPTURECHANGED = 0x215,
    MAP_WIDTH = 400, HOME_HEIGHT = 480, SCREEN_WIDTH = 800, MAP_TAP_SLOP = 20,
    PREVIEW_TOP = 60, PREVIEW_BOTTOM = 394,
    OWNER_NONE = 0, OWNER_PANEL, OWNER_ENTRY, OWNER_BLOCK,
    ENTRY_X = 104, ENTRY_Y = 7, ENTRY_WIDTH = 76, ENTRY_HEIGHT = 54,
    QUICK_ACTION = 7, STARTUP_ACTION = 8, PLAY_ACTION = 9, FIRST_PRESET_ACTION = 10,
    QUICK_POINT = (32 << 16) | 53,
    REG_DWORD = 4, TEXT_END_ELLIPSIS = 0x8000
};
#define HOME_QUICK_TOUCH 0x80000000U
#define HOME_USER_REGISTRY ((CE_HANDLE)0x80000001U)

typedef struct {
    uint32_t active; /* Also read by the viewport trampoline. */
    CE_HANDLE map, panel, body, heading;
    unsigned gesture, radio;
    int pressed;
    CE_HANDLE map_input;
    uint32_t check_tick;
    CE_HANDLE frequency_font, radio_mapping;
    volatile HomeRadioState *radio_state;
    unsigned radio_controls;
    int down_x, down_y;
    CE_HANDLE restore_map;
    CE_HANDLE restore_input, entry, entry_owner, quick_input;
    uint32_t entry_tick, quick_tick;
    int entry_pressed, reopen_home;
    int32_t title_version;
    unsigned startup_checked, prefer_home;
    CE_HANDLE clock_listener, clock_settings, clock_owner, clock_body;
    uint32_t clock_update_tick, clock_request_tick;
#ifdef OASIS_SETTINGS63
    uint8_t clock_checked, clock_home, clock_requested, clock_map_requested, clock_page_open;
#else
    unsigned clock_checked, clock_home, clock_requested, clock_map_requested, clock_page_open;
#endif
    int clock_pressed, clock_save_failed;
    uint32_t av_connect_tick;
#ifdef OASIS_HOME54
    uint16_t *backdrop;
    int aa_error;
    uint32_t clear_since, retry_tick;
    int8_t options[3];
    uint8_t settings_open, setting_error, art_timed, restoring;
#ifdef OASIS_SETTINGS63
    uint32_t last_media63;
    uint8_t entry_refresh63, entry_reason63;
#ifdef OASIS_MAP64
    uint8_t child63;
#ifdef OASIS_MAP65
    uint8_t routed65;
#ifdef OASIS_QUICK68
    uint8_t quick_down68;
#endif
#endif
#endif
#endif
#endif
} HomeState;
_Static_assert(sizeof(HomeState) <= 192, "Home state exceeds the PE reservation");
extern HomeState home_state;

static const CE_WCHAR home_class[] = I30_HOME_PANEL_CLASS;
static const CE_WCHAR entry_class[] = L"I30.GD13MY.Home.Entry.1";
static const CE_WCHAR startup_key[] = L"Software\\I30\\GD13MY\\Home";
static const CE_WCHAR startup_value[] = L"StartOnHome";
static const CE_WCHAR projection_class[] = I30_HOME_PROJECTION_CLASS;
void stock_home_navigation(unsigned action);
CE_HANDLE stock_home_map_window(void);
CE_HANDLE stock_home_current_window(void);
int stock_home_tpeg_visible(void);
void stock_home_refresh_map(void);
unsigned stock_home_active_shot(void);
static const CeRect shortcuts[] = {
    {0, PREVIEW_TOP, MAP_WIDTH, HOME_HEIGHT},
    {424, 374, 536, 456},
    {544, 374, 656, 456},
    {424, 285, 540, 348},
    {660, 285, 776, 348},
    {414, 78, 788, 280},
    {664, 374, 776, 456},
    {601, 8, 776, 52},
    {540, 285, 660, 348},
    {432, 234, 482, 278}, {489, 234, 539, 278}, {546, 234, 596, 278},
    {603, 234, 653, 278}, {660, 234, 710, 278}, {717, 234, 767, 278},
#ifdef OASIS_HOME54
#ifdef OASIS_SETTINGS63
    {536,0,792,59},
#else
    {348,0,596,59},
#endif
    {416,80,784,148}, {416,148,784,216}, {416,216,784,284}, {416,284,784,352},
#ifdef OASIS_HOME58
#ifdef OASIS_SETTINGS63
    {0,0,0,0},
#else
    {148,0,345,59},
#endif
#endif
#endif
};
static const CeRect transport = {424,285,776,348};
static const CeRect radio_info = {414, 78, 788, 231};
static const CeRect av_status = {428, 98, 778, 269};
static const CeRect tuner_status = {428, 98, 778, 231};
static const CE_WCHAR *const shortcut_labels[] = {
    L"전체 메뉴", L"목적지",
};
static const uint16_t icons[][12] = {
    {0x000,0x777,0x777,0x777,0x000,0x777,0x777,0x777,0x000,0x777,0x777,0x777}, /* Menu */
    {0x3e0,0x630,0xc18,0x808,0x808,0x808,0xc18,0x630,0x3f8,0x01c,0x00e,0x003}, /* Search */
    {0x000,0x080,0x300,0x600,0xc00,0xff0,0xff0,0xc00,0x600,0x300,0x080,0x000}, /* Previous */
    {0x000,0x010,0x00c,0x006,0x003,0x0ff,0x0ff,0x003,0x006,0x00c,0x010,0x000}, /* Next */
    {0x000,0x03e,0x00e,0x01a,0x732,0x460,0x4c0,0x402,0x402,0x402,0x7fe,0x000}, /* Open */
    {0x000,0x080,0x0c0,0x060,0x030,0x018,0x018,0x030,0x060,0x0c0,0x080,0x000}, /* Expand */
    {0x000,0x3fc,0x204,0x204,0x204,0x204,0x204,0x264,0x2f4,0x39c,0x30c,0x000}, /* Favourites */
    {0x000,0x060,0x0f0,0x198,0x30c,0x606,0xe07,0x25c,0x254,0x254,0x3fc,0x000}, /* Home */
    {0x000,0x300,0x380,0x3e0,0x3f8,0x3fe,0x3fe,0x3f8,0x3e0,0x380,0x300,0x000}, /* Play */
    {0x000,0x000,0x30c,0x30c,0x30c,0x30c,0x30c,0x30c,0x30c,0x30c,0x000,0x000}, /* Pause */
};
static const CeRect header = {0, 0, SCREEN_WIDTH, PREVIEW_TOP};
static const CeRect radio_rect = {414, 78, 788, 361};
static const CeRect map_footer = {0, PREVIEW_BOTTOM, MAP_WIDTH, HOME_HEIGHT};

static int selected_startup(void)
{
    CE_HANDLE key;
#ifdef OASIS_HOME54
    int32_t opened = RegOpenKeyExW(HOME_USER_REGISTRY, startup_key, 0, 0, &key);
    if (opened == 2) return 1; /* No preference. Keep errors on the OEM map. */
    if (opened)
#else
    if (RegOpenKeyExW(HOME_USER_REGISTRY, startup_key, 0, 0, &key))
#endif
        return 0;
    uint32_t value = 0, type = 0, size = sizeof(value);
    int32_t query = RegQueryValueExW(key,startup_value,0,&type,&value,&size);
#ifdef OASIS_HOME54
    if (query == 2) { RegCloseKey(key); return 1; }
#endif
    const int ok = !query &&
                   type == REG_DWORD && size == sizeof(value);
    RegCloseKey(key);
    return ok && value == 1;
}

#ifdef OASIS_HOME62
#include "experiments/startup62.h"
#else
static void toggle_startup(void)
{
#ifdef OASIS_HOME54
    home_state.setting_error=1;
#endif
    CE_HANDLE key;
    uint32_t disposition;
    if (RegCreateKeyExW(HOME_USER_REGISTRY,startup_key,0,0,0,0,0,&key,&disposition))
        return;
    const uint32_t next = !home_state.prefer_home;
    if (!RegSetValueExW(key,startup_value,0,REG_DWORD,&next,sizeof(next))) {
#ifdef OASIS_HOME54
        uint32_t actual=2, type=0, size=sizeof(actual);
        if (RegQueryValueExW(key,startup_value,0,&type,&actual,&size) ||
            type!=REG_DWORD || size!=sizeof(actual) || actual!=next) {
            RegCloseKey(key);
            return;
        }
        home_state.setting_error=0;
#endif
        home_state.prefer_home = next;
#ifdef OASIS_NATIVE55
        if (home_state.panel)
#endif
        InvalidateRect(home_state.panel,&shortcuts[STARTUP_ACTION-1],0);
    }
    RegCloseKey(key);
}

#endif
static int radio_active(void)
{
    return (home_state.radio & 0x00ff0000U) != 0;
}

static const CeRect *button_bounds(unsigned button)
{
    if (button == 5 && radio_active())
        return &radio_info;
    return &shortcuts[button];
}

static const CeRect *button_paint_bounds(unsigned button)
{
    return button == 0 ? &map_footer : button_bounds(button);
}

static int broadcast(void)
{
    return radio_active() || (home_state.radio_controls & HOME_AV_SOURCE_MASK) == HOME_AV_DMB;
}

static int enabled(unsigned button)
{
#ifdef OASIS_HOME54
#ifdef OASIS_HOME56
#ifdef OASIS_HOME58
#ifdef OASIS_HOME61
#ifdef OASIS_HOME62
#ifdef OASIS_SETTINGS63
    if(button==STARTUP_ACTION-1)return 0; /* retired Home settings slot */
    if(button==LINK58-1)return 0; /* Connection management lives in Other. */
    if(home_state.settings_open==5 && (button==AA_ACTION || button==AA_ACTION+1))return 0;
#else
    if(button==LINK58-1 && home_state.settings_open==4)return !home_state.setting_error;
#endif
    if(button>=AA_ACTION && home_state.settings_open>=11)
        return button==AA_ACTION+3 || button==AA_ACTION+2;
#endif
    if(button==LINK58-1) return !home_state.settings_open || home_state.settings_open==5;
    if(button>=AA_ACTION && home_state.settings_open==9)
        return button==AA_ACTION+3 && settings55.status==USB55_PREVIEW && settings55.routing61>=0;
    if(button>=AA_ACTION && home_state.settings_open==8)
        return settings55.routing61>=0 && (button!=AA_ACTION+1 || (settings55.routing61&3)==1);
#else
    if(button==LINK58-1) return !home_state.settings_open;
#endif
    if(button==AA_ACTION+2 && home_state.settings_open==5)
        return home_state.radio_state && home_state.radio_state->listener &&
               (home_state.radio_controls & HOME_AV_CAN_OPEN);
#endif
#ifdef OASIS_HOME60
    if (button>=AA_ACTION && home_state.settings_open==7)
        return button==AA_ACTION+3;
    if (button==AA_ACTION && home_state.settings_open==4) return 1;
#endif
    if (button>=AA_ACTION && home_state.settings_open==4)
        return button==AA_ACTION+3;
#endif
    if (button >= AA_ACTION) return home_state.settings_open;
    if (button == AA_ACTION-1) return 1;
    if (home_state.settings_open && button>=3 && button!=6 && button!=7) return 0;
#endif
    if (button >= FIRST_PRESET_ACTION-1)
        return radio_active() &&
               (home_state.radio_controls & (1U << (HOME_AV_PRESET_SHIFT + button - FIRST_PRESET_ACTION + 1)));
    if (button < 3 || button == QUICK_ACTION - 1 || button == STARTUP_ACTION - 1)
        return 1;
    if (button == PLAY_ACTION - 1)
        return !!(home_state.radio_controls & (broadcast() ? HOME_AV_CAN_MUTE : HOME_AV_CAN_PLAY_PAUSE));
    if (button < 5)
        return !!(home_state.radio_controls & HOME_AV_CAN_SEEK);
    return !!(home_state.radio_controls & HOME_AV_CAN_OPEN);
}

static int inside(CeRect box, int x, int y)
{
    return x >= box.left && x < box.right && y >= box.top && y < box.bottom;
}

static int overlaps(CeRect a, CeRect b)
{
    return a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
}

static int encloses(CeRect a, CeRect b)
{
    return b.left >= a.left && b.top >= a.top && b.right <= a.right && b.bottom <= a.bottom;
}

#include "experiments/tuner87.h"

static void paint_icon(CE_HANDLE dc, unsigned kind, int x, int y, uint32_t color)
{
    CE_HANDLE brush = CreateSolidBrush(color);
    if (!brush)
        return;
    for (int row = 0; row < 12; ++row) {
        unsigned bits = icons[kind][row];
        int right = x;
        while (bits) {
            if ((bits & 1U) == 0) {
                bits >>= 1;
                right -= 2;
                continue;
            }
            int left = right;
            do {
                left -= 2;
                bits >>= 1;
            } while (bits & 1U);
            const CeRect span = {left,y+row*2,right,y+row*2+2};
            FillRect(dc,&span,brush);
            right = left;
        }
    }
    DeleteObject(brush);
}

#ifdef OASIS_FOLDER88
#include "experiments/folder88.h"
#endif

static void read_media_title(CE_WCHAR *title)
{
    const volatile HomeRadioState *shared = home_state.radio_state;
    title[0] = 0;
    if (!shared || shared->controls != home_state.radio_controls)
        return;
    const uint32_t version = (uint32_t)shared->title_version;
    if (version & 1U)
        return;
    unsigned i = 0;
    for (; i < HOME_AV_TITLE_CAPACITY-1; ++i)
        if (!(title[i] = shared->title[i]))
            break;
    title[i] = 0;
    if ((uint32_t)shared->title_version != version || shared->controls != home_state.radio_controls)
        title[0] = 0;
}

#ifdef OASIS_HOME54
#ifdef OASIS_PANEL103
#include "experiments/coast103.h"
#endif
static void paint_coast(CE_HANDLE dc)
{
    enum { COUNT = 352*128 };
    const uint32_t begin=GetTickCount();
    CE_HANDLE panel=home_state.panel;
    uint16_t *pixels=home_state.backdrop;
    home_state.backdrop=0; /* Never free a borrowed DIB inside a nested close. */
    const int cold=!pixels;
    if (cold) pixels=LocalAlloc(0,COUNT*2);
    if (!pixels) return;
#ifdef OASIS_PANEL103
    unsigned used=cold ? expand_coast103(pixels,coast54) : COUNT;
    if (used!=COUNT) { LocalFree(pixels); return; }
#else
    unsigned used=cold ? 0 : COUNT;
    for (const uint16_t *p=coast54; cold && p[0] && p[0]<=COUNT-used; p+=2)
        for (unsigned i=0; i<p[0]; ++i) pixels[used++]=p[1];
#endif
    static const uint32_t dib[]={40,352,128,0x00100001,3,COUNT*2,0,0,0,0,0xf800,0x07e0,0x001f};
    const uint32_t loaded=GetTickCount();
    if (used==COUNT)
        StretchDIBits(dc,424,96,352,128,0,0,352,128,pixels,dib,0,0x00cc0020U);
    if (used==COUNT && home_state.active && home_state.panel==panel && !home_state.backdrop)
        home_state.backdrop=pixels;
    else
        LocalFree(pixels);
    if (!home_state.active || home_state.panel!=panel) return;
    /* PC timings for the initial draw and first reuse per home entry. */
    if (!home_state.art_timed || (!cold && home_state.art_timed==1)) {
        home_state.art_timed=cold ? 1 : 2;
        unsigned a=loaded-begin,b=GetTickCount()-loaded;
        CE_WCHAR text[18];
        const CE_WCHAR *format=L"O54 D0000 B0000\r\n";
        for (unsigned i=0;i<18;i++) text[i]=format[i];
        for(unsigned i=0; i<4; i++) {
            text[8-i]+=a%10; text[14-i]+=b%10;
            a/=10; b/=10;
        }
        OutputDebugStringW(text);
    }
}
#endif

#ifdef OASIS_SOUNDCARD89
#include "experiments/soundcard89.h"
#endif
#ifdef OASIS_PLAYER89
#include "experiments/player89.h"
#endif
#ifdef OASIS_SAMPLE89
#include "experiments/sample89.h"
#endif

static void paint_av(CE_HANDLE dc)
{
    const unsigned band = (home_state.radio >> 16) & 255U;
    const unsigned frequency = home_state.radio & 0xffff;
#ifdef OASIS_HOME54
    if (home_state.pressed!=6) paint_coast(dc);
    if (!band && !(home_state.radio_controls & HOME_AV_SOURCE_MASK)) {
#ifdef OASIS_SOUNDCARD89
        if (paint_sound89(dc))return;
#ifdef OASIS_SAMPLE89
        paint_sample89(dc);
        return;
#endif
#endif
        i30_ui_text(dc,home_state.heading,L"미디어",(CeRect){440,109,747,167},I30_UI_TEXT,0);
        i30_ui_text(dc,home_state.body,L"라디오 또는 미디어를 선택하세요",
                    (CeRect){432,228,772,282},I30_UI_MUTED,I30_UI_CENTER);
        return;
    }
#endif
    if (!band) {
        static const CE_WCHAR *const source_names[] = {0,L"DMB",L"USB",L"iPod",L"AUX",L"Bluetooth",L"CD"};
        unsigned source = (home_state.radio_controls & HOME_AV_SOURCE_MASK) >> 8;
        if (source && source < sizeof(source_names)/sizeof(*source_names)) {
            const unsigned controls = home_state.radio_controls;
            const int dmb = (controls & HOME_AV_SOURCE_MASK) == HOME_AV_DMB;
            CE_WCHAR title[HOME_AV_TITLE_CAPACITY];
            read_media_title(title);
            const CE_WCHAR *status = controls & HOME_AV_PLAYING ? L"재생 중" :
                                     controls & HOME_AV_PAUSED ? L"일시 정지" :
                                     controls & HOME_AV_STOPPED ? L"정지" :
                                     controls & HOME_AV_MEDIA_LOADING ? L"읽는 중" :
                                     controls & HOME_AV_MEDIA_EMPTY ? L"재생 가능한 파일 없음" :
                                     controls & HOME_AV_MEDIA_ERROR ? L"장치를 읽을 수 없음" :
#ifdef OASIS_HOME62
                                     controls & HOME_AV_MEDIA_READY ? (dmb ? L"DMB 화면 열기" : L"연결됨") :
#else
                                     controls & HOME_AV_MEDIA_READY ? (dmb ? L"수신 신호 있음" : L"연결됨") :
#endif
                                     controls & HOME_AV_MEDIA_WAITING ? (dmb ? L"수신 대기" : L"연결 대기") : 0;
            CE_WCHAR *artist = 0;
#ifdef OASIS_PLAYER89
            if ((controls & HOME_AV_SOURCE_MASK)==HOME_AV_BT ||
                (controls & HOME_AV_SOURCE_MASK)==HOME_AV_USB) {
                paint_player89(dc,controls,title,status);
                return;
            }
#else
            if ((controls & HOME_AV_SOURCE_MASK) == HOME_AV_BT)
                for (unsigned i = 0; title[i]; ++i)
                    if (title[i] == 31) {
                        title[i] = 0;
                        artist = &title[i+1];
                        break;
                    }
#endif
            CE_WCHAR *primary=title;
#if defined(OASIS_FOLDER88) && !defined(OASIS_PLAYER89)
            if ((controls & HOME_AV_SOURCE_MASK) == HOME_AV_USB)
                primary=usb_caption88(title,&artist);
#endif
            if (primary[0] || status) {
                i30_ui_text(dc,home_state.body,source_names[source],(CeRect){432,105,758,146},I30_UI_MUTED,0);
                i30_ui_text(dc,home_state.heading,primary[0] ? primary : status,
                            (CeRect){432,151,770,221},I30_UI_TEXT,TEXT_END_ELLIPSIS);
                if (artist && *artist) {
                    i30_ui_text(dc,home_state.body,artist,(CeRect){432,231,760,266},I30_UI_MUTED,TEXT_END_ELLIPSIS);
                    if (status)
                        i30_ui_text(dc,home_state.body,status,(CeRect){623,105,770,146},I30_UI_MUTED,0);
                } else if (title[0] && status)
                    i30_ui_text(dc,home_state.body,status,(CeRect){432,231,758,266},I30_UI_MUTED,0);
            } else {
                i30_ui_text(dc,home_state.heading,source_names[source],
                            (CeRect){432,149,770,220},I30_UI_TEXT,TEXT_END_ELLIPSIS);
            }
        } /* No selected source is a normal empty state. */
        return;
    }
    const CE_WCHAR *name = band == 0x71 ? L"AM" : band == 0x81 ? L"FM 1" : L"FM 2";
    CE_WCHAR text[8];
    unsigned len = 0;
    if (band == 0x71) {
        if (frequency >= 1000)
            text[len++] = L'0' + frequency / 1000;
        text[len++] = L'0' + (frequency / 100) % 10;
        text[len++] = L'0' + (frequency / 10) % 10;
        text[len++] = L'0' + frequency % 10;
    } else {
        if (frequency >= 10000)
            text[len++] = L'1';
        text[len++] = L'0' + (frequency / 1000) % 10;
        text[len++] = L'0' + (frequency / 100) % 10;
        text[len++] = L'.';
        text[len++] = L'0' + (frequency / 10) % 10;
        if (frequency % 10)
            text[len++] = L'0' + frequency % 10;
    }
    text[len] = 0;
    i30_ui_text(dc, home_state.body, name, (CeRect){432, 105, 776, 148}, I30_UI_MUTED, 0);
    i30_ui_text(dc, home_state.frequency_font, text, (CeRect){432, 148, 672, 231}, I30_UI_TEXT, 0);
    CePoint extent = {176,0};
    if (home_state.frequency_font) {
        CE_HANDLE previous = SelectObject(dc,home_state.frequency_font);
        GetTextExtentExPointW(dc,text,(int)len,800,0,0,&extent);
        if (previous)
            SelectObject(dc,previous);
    }
    i30_ui_text(dc, home_state.body, band == 0x71 ? L"kHz" : L"MHz",
                (CeRect){444+extent.x, 178, 776, 228}, I30_UI_MUTED, 0);
}

#ifdef OASIS_SETTINGS63
#include "experiments/home_clock63.h"
#endif

static void paint_header(CE_HANDLE dc)
{
    i30_ui_fill(dc, header, I30_UI_HEADER);
    i30_ui_fill(dc, (CeRect){0, PREVIEW_TOP - 1, SCREEN_WIDTH, PREVIEW_TOP}, I30_UI_RULE);
#if defined(OASIS_HOME54) && !defined(OASIS_SETTINGS63)
    i30_ui_text(dc, home_state.heading, L"OASIS", (CeRect){24,0,220,PREVIEW_TOP},I30_UI_TEXT,0);
#else
    i30_ui_text(dc, home_state.heading, L"홈", (CeRect){24, 0, 200, PREVIEW_TOP}, I30_UI_TEXT, 0);
#endif
}

enum { GRADIENT_ROWS = 32 };

/* Pre-rendered bottom-up RGB565 ramp in DWORD-aligned one-pixel rows. */
static const uint32_t action_ramps[][GRADIENT_ROWS] = {
    {
        0x1107, 0x1107, 0x1127, 0x1127, 0x1127, 0x1127, 0x1148, 0x1148,
        0x1148, 0x1148, 0x1168, 0x1169, 0x1969, 0x1969, 0x1989, 0x1989,
        0x198a, 0x198a, 0x198a, 0x19aa, 0x19aa, 0x19aa, 0x19ab, 0x19cb,
        0x19cb, 0x19cb, 0x19cb, 0x19ec, 0x19ec, 0x21ec, 0x21ec, 0x220c,
    },
    {
        0x118a, 0x11ab, 0x19ab, 0x19ab, 0x19ab, 0x19cc, 0x19cc, 0x19cc,
        0x19ec, 0x19ed, 0x19ed, 0x1a0d, 0x1a0d, 0x220e, 0x220e, 0x222e,
        0x222e, 0x222e, 0x224f, 0x224f, 0x224f, 0x226f, 0x2270, 0x2270,
        0x2a70, 0x2a90, 0x2a91, 0x2a91, 0x2ab1, 0x2ab1, 0x2ab2, 0x2ad2,
    },
    {
        0x1947, 0x1947, 0x1947, 0x1947, 0x1947, 0x1947, 0x1968, 0x1968,
        0x1968, 0x1968, 0x1968, 0x1968, 0x1989, 0x1989, 0x1989, 0x1989,
        0x1989, 0x198a, 0x19aa, 0x21aa, 0x21aa, 0x21aa, 0x21aa, 0x21ab,
        0x21cb, 0x21cb, 0x21cb, 0x21cb, 0x21cc, 0x21cc, 0x21ec, 0x21ec,
    },
};

static void paint_action_cap(CE_HANDLE dc, CeRect rect, CE_HANDLE brush, int bottom)
{
    static const int bounds[] = {0,1,3,5};
    static const int insets[] = {8,4,1};
    for (unsigned i = 0; i < sizeof(insets)/sizeof(*insets); ++i) {
        const CeRect band = {rect.left+insets[i],bottom ? rect.bottom-bounds[i+1] : rect.top+bounds[i],
                             rect.right-insets[i],bottom ? rect.bottom-bounds[i] : rect.top+bounds[i+1]};
        FillRect(dc,&band,brush);
    }
}

static void paint_action_surface(CE_HANDLE dc, CeRect rect, int pressed, int primary)
{
    enum { FACE_PRESSED_TOP = 0x674021, FACE_PRESSED_BOTTOM = 0x382313,
           FACE_PRIMARY_TOP = 0x93582d, FACE_PRIMARY_BOTTOM = 0x573317, FACE_PRIMARY_EDGE = 0xcd8d52,
           FACE_SECONDARY_TOP = 0x653d25, FACE_SECONDARY_BOTTOM = 0x382819 };
    const uint32_t top = pressed ? FACE_PRESSED_TOP : primary ? FACE_PRIMARY_TOP : FACE_SECONDARY_TOP;
    const uint32_t bottom = pressed ? FACE_PRESSED_BOTTOM :
                            primary ? FACE_PRIMARY_BOTTOM : FACE_SECONDARY_BOTTOM;
    const CeRect face = {rect.left+1,rect.top+1,rect.right-1,rect.bottom-1};
    const uint32_t rim_color = pressed ? I30_UI_FOCUS : primary ? FACE_PRIMARY_EDGE : I30_UI_RULE;
    CE_HANDLE rim = CreateSolidBrush(rim_color);
    CE_HANDLE upper = CreateSolidBrush(top);
    CE_HANDLE lower = CreateSolidBrush(bottom);
    if (rim && upper && lower) {
        const CeRect left = {rect.left,rect.top+5,face.left,rect.bottom-5};
        const CeRect right = {face.right,rect.top+5,rect.right,rect.bottom-5};
        FillRect(dc,&left,rim);
        FillRect(dc,&right,rim);
        paint_action_cap(dc,rect,rim,0);
        paint_action_cap(dc,rect,rim,1);
        paint_action_cap(dc,face,upper,0);
        paint_action_cap(dc,face,lower,1);
    } else {
        i30_ui_rounded(dc,rect,rim_color);
        i30_ui_rounded(dc,face,top);
    }
    if (rim)
        DeleteObject(rim);
    if (upper)
        DeleteObject(upper);
    if (lower)
        DeleteObject(lower);
    static const uint32_t dib[] = {40,1,GRADIENT_ROWS,0x00100001,3,4*GRADIENT_ROWS,0,0,0,0,
                                   0xf800,0x07e0,0x001f};
    const uint32_t *pixels = action_ramps[pressed ? 0 : primary ? 1 : 2];
    const int rows = face.bottom - face.top - 10;
    if (StretchDIBits(dc,face.left,face.top+5,face.right-face.left,rows,0,0,1,GRADIENT_ROWS,
                      pixels,dib,0,0x00cc0020U) <= 0)
        i30_ui_fill(dc,(CeRect){face.left,face.top+5,face.right,face.bottom-5},top);
}

extern const uint16_t home_raster_directory[10];
extern const uint8_t home_raster_spans[];

static void paint_raster_icon(CE_HANDLE dc, unsigned symbol, int x, int y, int active)
{
    static const unsigned indexes[] = {0,1,2,3,0,0,4,5,6,7,8,9};
    static const uint32_t colors[] = {0xb48b5b,0xe2c7a5,I30_UI_TEXT};
    const uint8_t *spans = home_raster_spans + home_raster_directory[indexes[symbol]];
    for (unsigned tone = 0; tone < sizeof(colors)/sizeof(*colors); ++tone) {
        const unsigned count = *spans++;
        if (!count)
            continue;
        CE_HANDLE brush = CreateSolidBrush(active ? colors[tone] : 0x765c44);
        if (!brush) {
            if (symbol < 10 && active)
                paint_icon(dc,symbol,x+12,y-12,I30_UI_TEXT);
            return;
        }
        for (unsigned i = 0; i < count; ++i, spans += 4) {
            const int left = x-14+spans[0], top = y-14+spans[1];
            const CeRect rect = {left,top,left+spans[2],top+spans[3]};
            FillRect(dc,&rect,brush);
        }
        DeleteObject(brush);
    }
}

static void paint_shortcut(CE_HANDLE dc, unsigned button, unsigned symbol, const CE_WCHAR *label)
{
    const CeRect rect = *button_bounds(button);
    const int pressed = home_state.pressed == (int)button + 1;
    paint_action_surface(dc,rect,pressed,label != 0);
    paint_raster_icon(dc,symbol,(rect.left+rect.right)/2,
                      label ? rect.top+26 : (rect.top+rect.bottom)/2,1);
    if (label) {
        const CeRect box = {rect.left,rect.top+43,rect.right,rect.bottom-6};
        i30_ui_text(dc,home_state.body,label,box,I30_UI_TEXT,I30_UI_CENTER);
    }
}

static void paint_presets(CE_HANDLE dc, CeRect dirty)
{
    if (!radio_active())
        return;
    for (unsigned i = 0; i < HOME_AV_PRESET_COUNT; ++i) {
        const unsigned button = FIRST_PRESET_ACTION-1+i;
        const CeRect rect = shortcuts[button];
        if (!overlaps(rect,dirty))
            continue;
        const int active = !!(home_state.radio & (1U << (24+i)));
        const int pressed = home_state.pressed == (int)(button+1);
        const int available = enabled(button);
        CE_WCHAR number[] = {(CE_WCHAR)(L'1'+i),0};
        if (available) {
            paint_action_surface(dc,rect,pressed,active);
            if (active)
                i30_ui_fill(dc,(CeRect){rect.left+15,rect.bottom-5,rect.right-15,rect.bottom-3},I30_UI_FOCUS);
        } else {
            i30_ui_rounded(dc,rect,I30_UI_RULE);
            i30_ui_rounded(dc,(CeRect){rect.left+1,rect.top+1,rect.right-1,rect.bottom-1},I30_UI_BACKGROUND);
        }
        i30_ui_text(dc,home_state.body,number,rect,available ? I30_UI_TEXT : I30_UI_MUTED,I30_UI_CENTER);
    }
}

#ifdef OASIS_HOME54
static void options54(void)
{
    for (unsigned i=0; i<3; ++i)
        home_state.options[i]=(int8_t)read_option54(i);
}

#ifdef OASIS_HOME55
#ifdef OASIS_HOME62
#include "experiments/route62.h"
static int link62(CE_HANDLE map,unsigned op);
#endif
#include "experiments/home55_panel.h"
#endif
static void paint_options54(CE_HANDLE dc)
{
#ifdef OASIS_HOME55
    if(paint55(dc))return;
#endif
    static const CE_WCHAR *const labels[]={L"시작 화면", L"USB 연결 시 AA", L"시동 시 AA", L"AA 소리 출력"};
    for (unsigned i=0;i<4;i++) {
#ifndef OASIS_HOME55
        CeRect r=shortcuts[AA_ACTION+i];
#endif
        int value=i ? home_state.options[i-1] : (int)home_state.prefer_home;
#ifdef OASIS_HOME55
        int review=home_state.settings_open==3;
        int same=review && value==value55(i);
        if(review)value=value55(i);
#endif
        const CE_WCHAR *text=value<0 ? L"확인 필요" : !i ? (value ? L"홈" : L"지도") :
            i==3 ? (value ? L"USB" : L"Bluetooth") : (value ? L"자동" : L"수동");
#ifdef OASIS_HOME55
        if(same)text=L"동일";
        line55(dc,i,labels[i],text,same || value<0);
#else
        i30_ui_fill(dc,r,home_state.pressed==(int)(AA_ACTION+i+1) ? 0x704326 : 0x311e10);
        i30_ui_text(dc,home_state.body,labels[i],(CeRect){432,r.top,628,r.bottom},I30_UI_TEXT,0);
        i30_ui_text(dc,home_state.body,text,(CeRect){625,r.top,784,r.bottom},value<0 ? I30_UI_MUTED : 0xffd582,I30_UI_CENTER);
        if(i<3) i30_ui_fill(dc,(CeRect){432,r.bottom-1,768,r.bottom},I30_UI_RULE);
#endif
    }
}
#endif

#ifdef OASIS_PANEL103
static int display_allowed(CE_HANDLE map);
static int stock_camera_active(void);
static void paint_contents103(CE_HANDLE dc,CeRect invalid)
{
    const CeRect full={0,0,SCREEN_WIDTH,HOME_HEIGHT};
    const CeRect dirty=invalid.right>invalid.left && invalid.bottom>invalid.top ? invalid : full;
#else
static void paint(CE_HANDLE window)
{
    HomePaint ps;
    CE_HANDLE dc = BeginPaint(window, &ps);
    if (!dc)
        return;

    const CeRect full = {0,0,SCREEN_WIDTH,HOME_HEIGHT};
    const CeRect dirty = ps.dirty.right > ps.dirty.left && ps.dirty.bottom > ps.dirty.top ? ps.dirty : full;
#endif
    const CeRect divider = {MAP_WIDTH,PREVIEW_TOP,MAP_WIDTH+1,HOME_HEIGHT};
    const CeRect media_fill = {425,90,778,344};
    const int tuner = radio_active();
    const int media_only = home_state.pressed != 6 && encloses(media_fill,dirty);
    i30_ui_fill(dc,dirty,media_only ? 0x311e10 : I30_UI_BACKGROUND);
    if (overlaps(divider,dirty))
        i30_ui_fill(dc,divider,I30_UI_RULE);
    if (overlaps(header,dirty)) {
        paint_header(dc);
#ifdef OASIS_HOME58
#ifdef OASIS_SETTINGS63
        if(overlaps(clock_rect63,dirty))paint_clock63(dc);
#else
        if(!home_state.settings_open){
            const CeRect link={160,8,342,52};
            paint_action_surface(dc,link,home_state.pressed==LINK58,0);
            i30_ui_text(dc,home_state.body,shortcut58(settings55.shortcut),link,I30_UI_TEXT,I30_UI_CENTER);
#ifdef OASIS_HOME61
#ifdef OASIS_HOME62
        } else if(home_state.settings_open==4 && !home_state.setting_error) {
            const CeRect link={160,8,342,52};
            paint_action_surface(dc,link,home_state.pressed==LINK58,0);
            i30_ui_text(dc,home_state.body,L"선택 초기화",link,I30_UI_TEXT,I30_UI_CENTER);
#endif
        } else if(home_state.settings_open==5 && !home_state.setting_error) {
            const CeRect link={160,8,342,52};
            paint_action_surface(dc,link,home_state.pressed==LINK58,0);
            i30_ui_text(dc,home_state.body,settings55.manager_origin ? L"설정으로" : L"홈으로",link,I30_UI_TEXT,I30_UI_CENTER);
        } else if((home_state.settings_open==PANEL61_AUDIO || home_state.settings_open==PANEL61_IMPORT) && !home_state.setting_error) {
            i30_ui_text(dc,home_state.body,L"출력 미적용",(CeRect){154,0,344,60},I30_UI_MUTED,I30_UI_CENTER);
#endif
        } else if(!home_state.setting_error && home_state.settings_open==6) {
            i30_ui_text(dc,home_state.body,L"홈 바로가기",(CeRect){161,0,340,60},I30_UI_MUTED,0);
        }
#endif /* settings layout */
#endif /* HOME58 */
#ifdef OASIS_HOME54
#ifdef OASIS_SETTINGS63
        const CeRect aa={544,8,784,52};
#else
        const CeRect aa={356,8,588,52};
#endif
        paint_action_surface(dc,aa,home_state.pressed==AA_ACTION,1);
#if defined(OASIS_HOME55) && !defined(OASIS_SETTINGS63)
        if(home_state.settings_open){
            if(!home_state.setting_error && home_state.settings_open==3)
                i30_ui_text(dc,home_state.body,L"눌러서 적용",(CeRect){161,0,340,60},I30_UI_TEXT,0);
            i30_ui_text(dc,home_state.body,
#ifdef OASIS_HOME61
                         home_state.settings_open==3 && unpack61(&settings55.data)>=0 ? L"소리 설정 보기" :
#ifdef OASIS_HOME62
                         home_state.settings_open>=10 ? L"시스템 정보" :
#endif
                         home_state.settings_open==4 ? L"소리 미리보기" :
                         home_state.settings_open==PANEL61_AUDIO || home_state.settings_open==7 ? L"시스템 정보" :
#endif
                         home_state.settings_open==1 ? L"설정 관리" :
                         home_state.settings_open==2 ? L"빠른 설정" : L"설정 관리",
                         (CeRect){360,8,561,52},I30_UI_TEXT,I30_UI_CENTER);
        } else
#endif
        i30_ui_text(dc,home_state.body,
#ifdef OASIS_HOME56
                    action56(),
#else
                    home_state.aa_error ? L"연결 다시 시도" : L"Android Auto",
#endif
#ifdef OASIS_SETTINGS63
                    (CeRect){aa.left+4,8,aa.right-27,52},I30_UI_TEXT,I30_UI_CENTER);
#else
                    (CeRect){360,8,561,52},I30_UI_TEXT,I30_UI_CENTER);
#endif
#ifdef OASIS_HOME62
        if(!home_state.settings_open && !home_state.aa_error && settings55.status61>=1 && settings55.status61<=3)
#ifdef OASIS_SETTINGS63
            paint_icon(dc,settings55.status61==1 ? 3 : 4,aa.right-16,19,0xffd582);
#else
            paint_icon(dc,settings55.status61==1 ? 3 : 4,572,19,0xffd582);
#endif
        else
#endif
#ifdef OASIS_SETTINGS63
        paint_icon(dc,5,aa.right-16,19,I30_UI_TEXT);
#else
        paint_icon(dc,5,572,19,I30_UI_TEXT);
#endif
#endif
#ifndef OASIS_SETTINGS63
        const CeRect startup = shortcuts[STARTUP_ACTION-1];
        if (overlaps(startup,dirty)) {
            paint_action_surface(dc,startup,home_state.pressed == STARTUP_ACTION,0);
#ifdef OASIS_HOME54
            i30_ui_text(dc,home_state.body,home_state.settings_open ? L"닫기" : L"빠른 설정",
#else
            i30_ui_text(dc,home_state.body,home_state.prefer_home ? L"시작 화면  홈" : L"시작 화면  지도",
#endif
                        startup,I30_UI_TEXT,I30_UI_CENTER);
        }
#endif
    }
    if (overlaps(map_footer,dirty)) {
        i30_ui_fill(dc, (CeRect){0, PREVIEW_BOTTOM, MAP_WIDTH, PREVIEW_BOTTOM+1}, I30_UI_RULE);
        if (home_state.pressed == 1)
            i30_ui_fill(dc, map_footer, I30_UI_PANEL);
        i30_ui_text(dc, home_state.body, L"전체 지도", (CeRect){24, PREVIEW_BOTTOM, MAP_WIDTH-20, HOME_HEIGHT},
                    I30_UI_TEXT, 0);
        paint_icon(dc,5,373,(PREVIEW_BOTTOM+HOME_HEIGHT)/2-12,I30_UI_MUTED);
    }
#ifdef OASIS_HOME54
    if (home_state.settings_open) {
        if (overlaps(radio_rect,dirty)) paint_options54(dc);
        if (home_state.setting_error && overlaps(header,dirty))
            i30_ui_text(dc,home_state.body,L"저장 확인 필요",(CeRect){165,0,342,60},I30_UI_TEXT,0);
    } else
#endif
    if (overlaps(radio_rect,dirty)) {
        if (!media_only) {
            i30_ui_rounded(dc,(CeRect){416,78,784,356},I30_UI_RULE);
            i30_ui_rounded(dc,(CeRect){417,79,783,355},0x311e10);
            if (home_state.pressed == 6)
                i30_ui_rounded(dc,(CeRect){419,81,781,tuner ? 231 : 280},I30_UI_PANEL);
        }
        if (overlaps(tuner ? tuner_status : av_status,dirty)) {
            paint_av(dc);
            if (enabled(5))
                paint_icon(dc,4,764,100,I30_UI_MUTED);
        }
        paint_presets(dc,dirty);
    }
    const CeRect media_divider = {424,360,776,361};
    if (overlaps(media_divider,dirty))
        i30_ui_fill(dc,media_divider,I30_UI_RULE);
    for (unsigned i = 1; i <= 2; ++i)
        if (overlaps(shortcuts[i],dirty))
            paint_shortcut(dc,i,i-1,shortcut_labels[i-1]);
    if (overlaps(shortcuts[QUICK_ACTION-1],dirty))
#ifdef OASIS_SETTINGS63
        paint_shortcut(dc,QUICK_ACTION-1,settings55.shortcut==1 ? 11 : 6,shortcut58(settings55.shortcut));
#else
        paint_shortcut(dc,QUICK_ACTION-1,6,L"마이 메뉴");
#endif
    if (overlaps(transport,dirty)
#ifdef OASIS_HOME54
        && !home_state.settings_open && (tuner || (home_state.radio_controls & HOME_AV_SOURCE_MASK))
#endif
       ) {
        /* One continuous control strip, with stable, non-overlapping hit targets. */
        const unsigned controls = home_state.radio_controls;
        const unsigned center = broadcast() ? (controls & HOME_AV_MUTED ? 11 : 10) :
                                (controls & HOME_AV_PLAYING ? 9 : 8);
        const unsigned buttons[] = {3,PLAY_ACTION-1,4};
        const unsigned symbols[] = {2,center,3};
        i30_ui_fill(dc,transport,0x422914);
        i30_ui_fill(dc,(CeRect){424,285,776,286},I30_UI_RULE);
        for (unsigned i = 0; i < 3; ++i) {
            unsigned action = buttons[i];
            CeRect rect = *button_bounds(action);
            if (home_state.pressed == (int)action+1 && enabled(action))
                i30_ui_fill(dc,rect,0x804620);
            if (i)
                i30_ui_fill(dc,(CeRect){rect.left,297,rect.left+1,336},I30_UI_RULE);
            paint_raster_icon(dc,symbols[i],(rect.left+rect.right)/2,316,enabled(action));
        }
    }
#ifdef OASIS_PANEL103
}
#include "experiments/panel103.h"
#else
    EndPaint(window, &ps);
}
#endif

static void refresh_map_view(void)
{
    CE_HANDLE render = stock_home_map_window();
    if (render)
        InvalidateRect(render, 0, 0);
    if (home_state.map_input && render != home_state.map_input)
        InvalidateRect(home_state.map_input, 0, 0);
    if (i30_stock_display_safe())
        stock_home_refresh_map();
}
static void close_home(int refresh_map)
{
    HomeState *state = &home_state;
    int released = 1;
    state->active = 0;
#ifdef OASIS_HOME54
    if (state->backdrop) {
        released &= LocalFree(state->backdrop)==0;
        state->backdrop=0;
    }
#ifdef OASIS_HOME55
    detach55();
#endif
    state->settings_open=state->setting_error=state->art_timed=state->restoring=0;
    state->clear_since=0;
#endif
    state->radio = 0;
    state->radio_controls = 0;
    state->title_version = 0;
    if (state->radio_state) {
        InterlockedExchange(&state->radio_state->command,0);
        state->radio_state->window = 0;
        released &= !!UnmapViewOfFile((const void *)state->radio_state);
        state->radio_state = 0;
    }
    if (state->radio_mapping) {
        released &= !!CloseHandle(state->radio_mapping);
        state->radio_mapping = 0;
    }
    state->gesture = OWNER_NONE;
    state->pressed = 0;
    CE_HANDLE window = state->panel;
    state->panel = 0;
    if (window)
        released &= !!DestroyWindow(window);
    if (state->body)
        released &= !!DeleteObject(state->body);
    if (state->heading)
        released &= !!DeleteObject(state->heading);
    if (state->frequency_font)
        released &= !!DeleteObject(state->frequency_font);
    state->body = state->heading = state->frequency_font = 0;
    if (refresh_map && state->map)
        refresh_map_view();
#ifdef OASIS_NATIVE55
    else if (state->map && stock_home_active_shot()==12) {
        /* Mark the split viewport dirty even when an OEM popup currently
         * owns the display. Never force a paint or change z-order here. */
        CE_HANDLE render=stock_home_map_window();
        if(render) InvalidateRect(render,0,0);
    }
#endif
    state->map = 0;
    state->map_input = 0;
    OutputDebugStringW(released ? L"I30_HOME leave\r\n" : L"I30_HOME release failed\r\n");
}

static int32_t panel_proc(CE_HANDLE window, uint32_t msg, uint32_t wparam, int32_t lparam)
{
    if (msg == I30_HOME_RADIO_CHANGED && home_state.panel == window) {
        const unsigned sample = valid_radio(wparam);
        const unsigned controls = (unsigned)lparam & (HOME_AV_CAN_SEEK | HOME_AV_CAN_OPEN |
                                  HOME_AV_CAN_PLAY_PAUSE | HOME_AV_CAN_MUTE | HOME_AV_MUTED | HOME_AV_STATUS_MASK |
                                  HOME_AV_SOURCE_MASK | HOME_AV_PRESET_MASK | 0xffc00000U);
#ifdef OASIS_SETTINGS63
        if (home_state.radio_state && home_state.radio_state->listener &&
            home_state.radio_state->window == (uint32_t)(uintptr_t)window)
            home_state.last_media63=media_snapshot63(sample,controls);
#endif
        const int32_t version = home_state.radio_state ? home_state.radio_state->title_version : 0;
        if (home_state.radio != sample || home_state.radio_controls != controls ||
            home_state.title_version != version) {
            const unsigned difference = sample ^ home_state.radio;
            const unsigned changes = controls ^ home_state.radio_controls;
            const int layout_changed = home_source_context(home_state.radio, home_state.radio_controls) !=
                                       home_source_context(sample, controls) ||
                                       (changes & (HOME_AV_CAN_SEEK | HOME_AV_CAN_OPEN | HOME_AV_CAN_PLAY_PAUSE | HOME_AV_CAN_MUTE | HOME_AV_MUTED));
            const unsigned changed_presets = (difference >> 24) |
                                             ((changes & HOME_AV_PRESET_MASK) >> HOME_AV_PRESET_SHIFT);
            const unsigned status_changes = changes & HOME_AV_STATUS_MASK;
#ifdef OASIS_HOME59
            /* The connection manager reuses a settings row as an AV action.
             * A pending UP must not retarget another AV owner. */
            if (home_state.settings_open==5 && home_state.pressed==AA_ACTION+3 && layout_changed) {
                home_state.pressed=0;
                home_state.gesture=OWNER_NONE;
            }
            if (home_state.settings_open==5 && status_changes)
                InvalidateRect(window,&radio_rect,0);
#endif
            if (home_state.pressed >= 4 &&
#ifdef OASIS_HOME54
                home_state.pressed < AA_ACTION &&
#endif
                home_state.pressed != QUICK_ACTION &&
                home_state.pressed != STARTUP_ACTION && layout_changed) {
                home_state.pressed = 0;
                home_state.gesture = OWNER_NONE;
            } else if (home_state.pressed >= FIRST_PRESET_ACTION &&
                       home_state.pressed < FIRST_PRESET_ACTION + HOME_AV_PRESET_COUNT &&
                       !(controls & (1U << (HOME_AV_PRESET_SHIFT +
                                            (unsigned)home_state.pressed - FIRST_PRESET_ACTION)))) {
                home_state.pressed = 0;
                home_state.gesture = OWNER_NONE;
            }
            const int title_changed = home_state.title_version != version;
            home_state.radio_controls = controls;
            home_state.radio = sample;
            home_state.title_version = version;
            if (sample)
                OutputDebugStringW(L"I30_HOME radio snapshot received\r\n");
            if (layout_changed) {
                InvalidateRect(window,&radio_rect,0);
            } else {
                const int tuner = radio_active();
                if ((difference & 0xffffU) || (!tuner && (status_changes || title_changed)))
                    InvalidateRect(window,tuner ? &tuner_status : &av_status,0);
                if ((controls & HOME_AV_CAN_PLAY_PAUSE) && (changes & HOME_AV_PLAYING))
                    InvalidateRect(window,&shortcuts[PLAY_ACTION-1],0);
                if (tuner)
                    for (unsigned i = 0; i < HOME_AV_PRESET_COUNT; ++i)
                        if (changed_presets & (1U << i))
                            InvalidateRect(window,&shortcuts[FIRST_PRESET_ACTION-1+i],0);
            }
        }
        return 0;
    }
    if (msg == WM_PAINT) {
        paint(window);
        return 0;
    }
    if (msg == WM_MOUSEACTIVATE)
        return 3; /* MA_NOACTIVATE */
    if (msg == WM_DESTROY && home_state.panel == window) {
#ifdef OASIS_HOME58
        /* An external destroy can bypass the preemption poll. Queue only a
         * map invalidation; do not replay Home, inputs or a previous owner. */
        if(home_state.active && home_state.map) {
            home_state.restore_map=home_state.map;
            home_state.restore_input=0;
            home_state.reopen_home=-1;
        }
#endif
        home_state.panel = 0;
        close_home(0);
        return 0;
    }
    return DefWindowProcW(window, msg, wparam, lparam);
}

#ifdef OASIS_HOME62
#include "experiments/route62.h"
extern int32_t SendMessageW(CE_HANDLE,unsigned,unsigned,int32_t);
extern CE_HANDLE GetWindow(CE_HANDLE,unsigned);
extern int IsWindowVisible(CE_HANDLE);
extern CE_HANDLE WindowFromPoint(CePoint);

#ifdef OASIS_SNAPSHOT80
static int event61(const CE_WCHAR *name);
#endif
#ifdef OASIS_RENDER89
#if defined(I30_DEVICE_BUILD) || !defined(OASIS_BOUND79) || !defined(OASIS_LAST85)
#error Split map owner trial requires the guarded PC Home build
#endif
static int full_map_client(CeRect bounds);

#ifdef OASIS_SESSION89
#include "experiments/session89.h"
#else
/* .061 can use a zero-size active shot and a separate LCD renderer. The
 * projection belongs to the renderer. Only that exact pair can represent
 * the map. Never substitute another full-size window from the process. */
static int split_owner89(CE_HANDLE map, CE_HANDLE owner, CE_HANDLE projection,
                         unsigned gui, uint32_t pid)
{
    CeRect bounds;
    CePoint origin={0,0}, render={0,0};
    uint32_t process=0;
    CE_HANDLE front=GetForegroundWindow();
    if (!map || !owner || map==owner || owner==projection ||
        (front!=map && !(home_state.active && home_state.map==map &&
                         home_state.panel && front==home_state.panel)) ||
        stock_home_current_window()!=map || stock_home_map_window()!=owner ||
        GetWindowThreadProcessId(owner,&process)!=gui || process!=pid ||
        !IsWindowVisible(owner) || IsWindowVisible(projection)) return 0;
    if (!GetClientRect(map,&bounds) || bounds.left || bounds.top ||
        bounds.right || bounds.bottom || !ClientToScreen(map,&origin) ||
        origin.x || origin.y || !GetClientRect(owner,&bounds) ||
        !full_map_client(bounds) || !ClientToScreen(owner,&render) ||
#ifdef OASIS_SIBLING89
        /* Same two renderer origins as the stock-map child button. No
         * translation of touches and no arbitrary off-screen owners. */
        (render.x && render.x!=SCREEN_WIDTH) || render.y) return 0;
#else
        render.x || render.y) return 0;
#endif
    return stock_home_active_shot()==12 && !stock_home_tpeg_visible() &&
           GetForegroundWindow()==front && stock_home_current_window()==map &&
           stock_home_map_window()==owner && FindWindowW(projection_class,0)==projection &&
           GetWindow(projection,4)==owner && i30_stock_display_safe();
}
#endif
#endif
#ifdef OASIS_BOUND79
static int for_target79(CE_HANDLE map,unsigned op,CE_HANDLE expected)
#else
static int link62(CE_HANDLE map,unsigned op)
#endif
{
    CE_HANDLE w=FindWindowW(projection_class,0);
#ifdef OASIS_BOUND79
    /* Bind both the parked query and resume to the DOWN target. Re-resolving
       by class alone could deliver the old tap to a replacement projection. */
    if(expected && expected!=w)return 0;
#endif
    if(!w){ if(op==O62_KEY)OutputDebugStringW(L"O62 absent\r\n"); return 0; }
    uint32_t pid=0,mpid=0;
    CE_HANDLE current=stock_home_current_window();
    unsigned gui=current ? GetWindowThreadProcessId(current,&mpid) : 0;
    if(!gui || GetWindowThreadProcessId(w,&pid)!=gui || !pid || pid!=mpid){
        if(op==O62_KEY)OutputDebugStringW(L"O62 thread\r\n");
        return 0;
    }
    CE_HANDLE owner=GetWindow(w,4 /* GW_OWNER */);
    /* .061 can launch AA over its menu (CreateShot 24). Only the
       foreground projection may leave that menu for the OEM map. */
    unsigned shot=stock_home_active_shot();
    int from_menu=op==O62_KEY && shot==24 && IsWindowVisible(w) &&
        WindowFromPoint((CePoint){400,240})==w;
#ifdef OASIS_RENDER89
    const int split=owner && map && owner!=map;
    if(split && ((op!=O62_QUERY && op!=O62_RESUME) || shot!=12 || current!=map ||
                 (op==O62_RESUME && !expected)))return 0;
    const CE_WCHAR *blocked=!owner ? L"O62 owner\r\n" :
#else
    const CE_WCHAR *blocked=!owner || (map && map!=owner) ? L"O62 owner\r\n" :
#endif
        !i30_stock_display_safe() ? L"O62 stock\r\n" :
        stock_home_tpeg_visible() ? L"O62 tpeg\r\n" :
        shot!=12 && !from_menu ? L"O62 shot\r\n" : 0;
    if(blocked){ if(op==O62_KEY)OutputDebugStringW(blocked); return 0; }
#ifdef OASIS_SNAPSHOT80
    if(expected && (event61(L"OASIS.61.Service")!=1 ||
                    FindWindowW(projection_class,0)!=w || GetWindow(w,4)!=owner))
        return 0;
#endif
#ifdef OASIS_LAST85
    /* Camera.Active may change while the final service/HWND lookups run.
       Reject a stale Home handoff here; receiver-side checks still apply. */
    if(expected && op==O62_RESUME && !i30_stock_display_safe())return 0;
#endif
#ifdef OASIS_RENDER89
    if(split && !split_owner89(map,owner,w,gui,pid))return 0;
#endif
    int result=SendMessageW(w,O62_MESSAGE,op,(int32_t)owner);
    if(from_menu && result==O62_HANDLED && !IsWindowVisible(w) &&
#ifdef OASIS_POST86
       /* A synchronous hide can re-enter the OEM message loop. Only the
          projection that handled this key can dismiss its old menu. */
       stock_home_active_shot()==24 && !stock_home_tpeg_visible() &&
       FindWindowW(projection_class,0)==w && GetWindow(w,4)==owner &&
       i30_stock_display_safe())
#else
       stock_home_active_shot()==24 && i30_stock_display_safe() && !stock_home_tpeg_visible())
#endif
        stock_home_navigation(4);
    if(!result && op==O62_KEY)OutputDebugStringW(L"O62 declined\r\n");
    return result;
}

#ifdef OASIS_BOUND79
static int link62(CE_HANDLE map,unsigned op)
{
    return for_target79(map,op,0);
}
#endif

int home_key62(void)
{
    if(home_state.active || home_state.clock_settings || !allowed55()){
        OutputDebugStringW(L"O62 busy\r\n");
        return 0;
    }
    return link62(0,O62_KEY)==O62_HANDLED;
}
#endif

#ifdef OASIS_SETTINGS63
/* Boot auto may leave an invisible listener alive after a preference edit.
 * A visible surface, another owner or an ambiguous identity still preempts. */
static int hidden_or_absent63(CE_HANDLE owner)
{
    CE_HANDLE w=FindWindowW(projection_class,0);
    if(!w)return 1;
    uint32_t pid=0,other=0;
    unsigned gui=GetWindowThreadProcessId(owner,&pid);
    return gui && pid && GetWindowThreadProcessId(w,&other)==gui && pid==other &&
           GetWindow(w,4)==owner && !IsWindowVisible(w);
}
#endif

static int display_allowed(CE_HANDLE map)
{
    CE_HANDLE foreground = GetForegroundWindow();
    return map && (foreground == map || (home_state.panel && foreground == home_state.panel)) &&
           !stock_home_tpeg_visible() &&
           i30_stock_display_safe() &&
#ifdef OASIS_SETTINGS63
           (!FindWindowW(projection_class,0) || link62(map,O62_QUERY)==O62_PARKED ||
            (stock_home_active_shot()==12 && hidden_or_absent63(map) && observe61()==0));
#elif defined(OASIS_HOME62)
           (!FindWindowW(projection_class,0) || link62(map,O62_QUERY)==O62_PARKED);
#else
           !FindWindowW(projection_class, 0);
#endif
}

static int stock_camera_active(void)
{
    CE_HANDLE event = CreateEventW(0, 1, 0, I30_STOCK_CAMERA_ACTIVE);
    if (!event)
        return 0;
    const int active = GetLastError() == CE_ERROR_ALREADY_EXISTS &&
                       WaitForSingleObject(event, 0) == CE_WAIT_OBJECT_0;
    CloseHandle(event);
    return active;
}

static CE_HANDLE map_owner(CE_HANDLE input)
{
    CE_HANDLE foreground = GetForegroundWindow();
    if (!input || !foreground)
        return 0;
    CE_HANDLE window = input;
    for (unsigned depth = 0; window && depth < 6; ++depth) {
        if (window == foreground)
            return window;
        window = GetParent(window);
    }
    uint32_t input_process, front_process;
    if (GetWindowThreadProcessId(input, &input_process) &&
        GetWindowThreadProcessId(foreground, &front_process) &&
        input_process && input_process == front_process)
        return foreground;
    return 0;
}

static void connect_radio(HomeState *state)
{
    state->av_connect_tick = GetTickCount();
    CE_HANDLE mapping = CreateFileMappingW((CE_HANDLE)-1, 0, 4, 0, sizeof(HomeRadioState),
                                           I30_HOME_RADIO_MAPPING);
    if (!mapping)
        return;
    if (GetLastError() != CE_ERROR_ALREADY_EXISTS) {
        CloseHandle(mapping);
        return;
    }
    volatile HomeRadioState *shared = MapViewOfFile(mapping, 2, 0, 0, sizeof(HomeRadioState));
    if (!shared) {
        CloseHandle(mapping);
        return;
    }
    state->radio_mapping = mapping;
    state->radio_state = shared;
    shared->window = (uint32_t)(uintptr_t)state->panel;
    if (shared->listener)
        PostMessageW((CE_HANDLE)(uintptr_t)shared->listener, I30_HOME_RADIO_REQUEST, shared->window, 0);
}

static void radio_command(unsigned button)
{
    volatile HomeRadioState *shared = home_state.radio_state;
    if (!shared || !shared->listener || shared->window != (uint32_t)(uintptr_t)home_state.panel ||
        !enabled(button) || shared->command)
        return;
    if ((home_state.radio_controls & HOME_AV_SOURCE_MASK) == HOME_AV_BT) {
        CE_HANDLE front = GetForegroundWindow();
        if (!front || (front != home_state.panel && front != home_state.map)) return;
        shared->bt_front = (uint32_t)(uintptr_t)front;
    }
    shared->request_tick = GetTickCount();
    shared->request_context = home_source_context(home_state.radio, home_state.radio_controls);
    int32_t command = (int32_t)button - 2;
    if (button >= FIRST_PRESET_ACTION-1)
        command = HOME_AV_PRESET_FIRST + (int32_t)button - FIRST_PRESET_ACTION + 1;
    else if (button == PLAY_ACTION-1)
        command = broadcast() ? HOME_AV_MUTE : HOME_AV_PLAY_PAUSE;
    if (command == HOME_AV_MUTE)
        shared->request_context |= home_state.radio_controls & HOME_AV_MUTED;
    if (!InterlockedCompareExchange(&shared->command, command, 0) &&
        !PostMessageW((CE_HANDLE)(uintptr_t)shared->listener, I30_HOME_RADIO_REQUEST, shared->window, 0))
        InterlockedExchange(&shared->command, 0);
}

/* One window covers the AV column and both bars. The map remains on its own surface. */
static int clip_home(CE_HANDLE window)
{
    CE_HANDLE region = CreateRectRgn(MAP_WIDTH, 0, SCREEN_WIDTH, HOME_HEIGHT);
    CE_HANDLE top = CreateRectRgn(0, 0, MAP_WIDTH, PREVIEW_TOP);
    CE_HANDLE bottom = CreateRectRgn(0, PREVIEW_BOTTOM, MAP_WIDTH, HOME_HEIGHT);
    const int ok = region && top && bottom && CombineRgn(region,region,top,2) &&
                   CombineRgn(region,region,bottom,2) && SetWindowRgn(window,region,0);
    if (top)
        DeleteObject(top);
    if (bottom)
        DeleteObject(bottom);
    // WinCE takes ownership of the region when applying it to a window succeeds.
    if (region && !ok)
        DeleteObject(region);
    return ok;
}
static void close_entry(void)
{
    CE_HANDLE entry = home_state.entry;
    home_state.entry = 0;
    home_state.entry_pressed = 0;
#ifdef OASIS_MAP65
    home_state.routed65 = 0;
#endif
    if (entry)
        DestroyWindow(entry);
}

static int full_map_client(CeRect bounds)
{
    return bounds.left == 0 && bounds.top == 0 && bounds.right == SCREEN_WIDTH &&
           bounds.bottom == HOME_HEIGHT;
}

static int home_origin(CE_HANDLE map, CePoint *origin, CE_HANDLE *input)
{
    CeRect bounds;
    *origin = (CePoint){0,0};
    if (!GetClientRect(map,&bounds))
        return 0;
    if (full_map_client(bounds))
        return ClientToScreen(map,origin);
    if (bounds.left || bounds.top || bounds.right || bounds.bottom || stock_home_active_shot() != 12 ||
        stock_home_current_window() != map)
        return 0;
    /* The active shot anchors the LCD. Its separate stock renderer supplies the viewport size. */
    CE_HANDLE render = stock_home_map_window();
    if (!render || render == map || map_owner(render) != map ||
        !GetClientRect(render,&bounds) || !full_map_client(bounds) ||
        !ClientToScreen(map,origin) || origin->x || origin->y)
        return 0;
    *input = render;
    return 1;
}

static void create_home(CE_HANDLE input, CE_HANDLE map, CePoint origin)
{
    CE_HANDLE module = GetModuleHandleW(0);
    HomeWindowClass cls = {0, panel_proc, 0, 0, module, 0, 0, 0, 0, home_class};
    if (!RegisterClassW(&cls) && GetLastError() != 1410U) {
        OutputDebugStringW(L"I30_HOME register failed\r\n");
        return;
    }

    HomeState *state = &home_state;
    close_entry();
    state->map = map;
    state->map_input = input;
    state->restore_map = 0;
#ifdef OASIS_FRESH113
    /* Creating a new Home consumes the entire old return request. Clearing
       only its map leaves a spurious launch/camera retry after Settings. */
    state->restore_input = 0;
    state->reopen_home = 0;
    state->clear_since = 0;
    state->retry_tick = 0;
#endif
#ifdef OASIS_HOME56
    options54();
    check56();
#ifdef OASIS_HOME58
    settings55.shortcut=read58();
#ifdef OASIS_SETTINGS63
    settings55.minute63=minute63();
#endif
#ifdef OASIS_HOME61
    settings55.status61=observe61();
#ifdef OASIS_SOUNDCARD89
    settings55.lease77=settings55.status61 ? snapshot77(settings55.status61) : 0;
#endif
    settings55.manager_origin=settings55.system_origin=0;
#endif
#endif
#endif
    state->body = i30_ui_font(0);
    state->heading = i30_ui_font(1);
    static const struct {
        int32_t height, width, escapement, orientation, weight;
        uint8_t charset_flags[8];
        CE_WCHAR face[32];
    } font = {-58, 0, 0, 0, 700, {0, 0, 0, 129}, {0}};
    state->frequency_font = CreateFontIndirectW(&font);
    state->panel = CreateWindowExW(0x08000000U, home_class, L"", 0x84000000U,
                                   origin.x, origin.y, SCREEN_WIDTH,
                                   HOME_HEIGHT, map, 0, module, 0);
    if (!state->panel || !clip_home(state->panel) ||
        !SetWindowPos(state->panel, 0, origin.x, origin.y, SCREEN_WIDTH, HOME_HEIGHT, 0x250U)) {
        OutputDebugStringW(L"I30_HOME create failed\r\n");
        close_home(0);
        return;
    }
    connect_radio(state);
    state->active = 1;
    refresh_map_view();
    InvalidateRect(state->panel, 0, 0);
    OutputDebugStringW(L"I30_HOME enter\r\n");
}

static void open_home(CE_HANDLE input)
{
    CE_HANDLE map = map_owner(input);
    CePoint origin;
    if (!display_allowed(map)) {
        OutputDebugStringW(L"I30_HOME display unavailable\r\n");
        return;
    }
    if (!home_origin(map,&origin,&input)) {
        OutputDebugStringW(L"I30_HOME map bounds unavailable\r\n");
        return;
    }
    create_home(input,map,origin);
}

#ifdef OASIS_RETURN65
/* A prior foreground grant belongs to exactly one map window. Same process
 * alone does not authorize restoring a panel over another stock dialog. */
static int prior_map65(CE_HANDLE saved, CE_HANDLE map, CE_HANDLE input)
{
    CePoint origin;
    return saved && map==saved && map_owner(input)==map && display_allowed(map) &&
           stock_home_active_shot()==12 && !stock_camera_active() &&
           home_origin(map,&origin,&input) && !origin.x && !origin.y;
}
#endif

static int32_t entry_proc(CE_HANDLE window, uint32_t msg, uint32_t wparam, int32_t lparam)
{
    HomeState *state = &home_state;
    const CeRect local = {0, 0, ENTRY_WIDTH, ENTRY_HEIGHT};
    switch (msg) {
    case WM_PAINT: {
        HomePaint ps;
        CE_HANDLE dc = BeginPaint(window, &ps);
        if (dc) {
            i30_ui_fill(dc, local, I30_UI_BACKGROUND);
            paint_action_surface(dc,local,state->entry_pressed,1);
            paint_raster_icon(dc,7,ENTRY_WIDTH/2,ENTRY_HEIGHT/2,1);
            EndPaint(window, &ps);
        }
        return 0;
    }
    case WM_MOUSEACTIVATE:
#ifdef OASIS_MAP64
        if (state->child63)break; /* native map activation on real touch */
#endif
        return 3;
    case WM_DOWN:
        state->entry_pressed = display_allowed(state->entry_owner);
        InvalidateRect(window, 0, 0);
        return 0;
    case WM_UP: {
        const int pressed = state->entry_pressed;
        state->entry_pressed = 0;
        InvalidateRect(window, 0, 0);
#ifdef OASIS_MAP65
        if (window != state->entry || !IsWindowVisible(window) ||
            !display_allowed(state->entry_owner) ||
            (state->child63 && GetParent(window) != stock_home_map_window())) return 0;
#endif
        if (pressed && inside(local,(int16_t)lparam,(int16_t)((uint32_t)lparam >> 16)) &&
            stock_home_active_shot() == 12)
            open_home(state->entry_owner);
        return 0;
    }
    case WM_DESTROY:
        if (state->entry == window)
            state->entry = 0;
        /* fall through */
    case WM_CANCELMODE:
    case WM_CAPTURECHANGED:
        state->entry_pressed = 0;
        break;
    }
    return DefWindowProcW(window, msg, wparam, lparam);
}

#ifdef OASIS_SETTINGS63
static void entry_reason63(unsigned reason){
    static const W *const msg[]={L"O63 shot\r\n",L"O63 owner\r\n",L"O63 display\r\n",
        L"O63 geometry\r\n",L"O63 created\r\n",L"O63 refused\r\n",L"O63 exposed\r\n",
        L"O63 occluded\r\n",L"O63 hidden\r\n",L"O63 revoked\r\n",L"O63 vacant\r\n",
        L"O63 foreign\r\n",L"O63 render\r\n"
#ifdef OASIS_MAP64
        ,L"O63 child\r\n"
#endif
    };
    if (home_state.entry_reason63!=reason+1){
        home_state.entry_reason63=reason+1;
        OutputDebugStringW(msg[reason]);
    }
}
#else
#define entry_reason63(x) ((void)0)
#endif
static void update_entry(CE_HANDLE message_window)
{
    HomeState *state = &home_state;
    const int selected = stock_home_active_shot() == 12;
    if (state->entry) {
#ifdef OASIS_MAP64
        /* A real child is clipped to the map. A popup may own foreground
         * without invalidating the underlying map. Never grant input or
         * open Home from this test: entry_proc rechecks the foreground. */
        CE_HANDLE parent=GetParent(state->entry);
        const int clipped=state->child63 && selected && parent && parent==stock_home_map_window() &&
            IsWindowVisible(parent) && !FindWindowW(projection_class,0) &&
            !stock_home_tpeg_visible() && i30_stock_display_safe();
        if (!selected || (!clipped && !display_allowed(state->entry_owner))) {
#else
        if (!selected || !display_allowed(state->entry_owner)) {
#endif
            entry_reason63(9);
            close_entry();
        }
#ifdef OASIS_SETTINGS63
        else if (state->entry_refresh63 && !state->entry_pressed && IsWindowVisible(state->entry)) {
            /* The map can blit over the first paint as a native popup leaves.
             * Only refresh our own exposed client, never change window order. */
            CePoint p={ENTRY_WIDTH/2,ENTRY_HEIGHT/2};
            if (ClientToScreen(state->entry,&p) && WindowFromPoint(p)==state->entry) {
                entry_reason63(6);
                --state->entry_refresh63;
                InvalidateRect(state->entry,0,0);
            } else entry_reason63(7);
        } else if (!IsWindowVisible(state->entry)) entry_reason63(8);
#endif
        return;
    }
    CE_HANDLE owner = selected ? map_owner(message_window) : 0;
    if (selected && !owner)
        owner = map_owner(stock_home_map_window());
    if (!display_allowed(owner)) {
#ifdef OASIS_SETTINGS63
        entry_reason63(!selected?0:owner?2:!GetForegroundWindow()?10:
                       !stock_home_map_window()?12:11);
#endif
#ifdef OASIS_HOME54
        if (!state->startup_checked) state->entry_owner=0;
#endif
        return;
    }
    CePoint origin;
    CE_HANDLE input = owner;
    if (!home_origin(owner,&origin,&input)) {
        entry_reason63(3);
        return;
    }
    if (!state->startup_checked) {
#ifdef OASIS_HOME54
        /* The initial map can transfer foreground during its first paint.
         * Never create the panel on the first observation of that owner. */
        if (state->entry_owner!=owner) {
            state->entry_owner=owner;
            return;
        }
        state->entry_owner=0;
#endif
        state->startup_checked = 1;
        state->prefer_home = selected_startup();
        if (state->prefer_home) {
            create_home(input,owner,origin);
            if (state->active)
                return;
        }
    }
    CE_HANDLE module = GetModuleHandleW(0);
    HomeWindowClass cls = {0, entry_proc, 0, 0, module, 0, 0, 0, 0, entry_class};
    if (!RegisterClassW(&cls) && GetLastError() != 1410U)
        return;
    state->entry_owner = owner;
#ifdef OASIS_SETTINGS63
    state->entry_refresh63=2;
#ifdef OASIS_MAP64
    state->child63=0;
    CE_HANDLE render=stock_home_map_window();
    CeRect bounds;
    CePoint base={0,0};
    if (render && map_owner(render)==owner && IsWindowVisible(render) && !origin.x && !origin.y &&
        GetClientRect(render,&bounds) && full_map_client(bounds) &&
        ClientToScreen(render,&base) && !base.y && (base.x==0 || base.x==SCREEN_WIDTH)) {
        /* WS_CHILD | WS_VISIBLE | WS_CLIPSIBLINGS. No topmost flag,
         * no activation request, no popup cleanup belonging to another UI. */
        state->entry=CreateWindowExW(0,entry_class,L"홈",0x54000000U,ENTRY_X,ENTRY_Y,
                                     ENTRY_WIDTH,ENTRY_HEIGHT,render,0,module,0);
        if(state->entry){state->child63=1;entry_reason63(13);return;}
    }
#endif
#endif
    state->entry = CreateWindowExW(0x08000000U, entry_class, L"홈", 0x84000000U,
        origin.x + ENTRY_X, origin.y + ENTRY_Y, ENTRY_WIDTH, ENTRY_HEIGHT, owner, 0, module, 0);
    if (state->entry && !SetWindowPos(state->entry, 0, origin.x+ENTRY_X, origin.y+ENTRY_Y,
                                    ENTRY_WIDTH, ENTRY_HEIGHT, 0x250U))
        close_entry();
    entry_reason63(state->entry?4:5);
}

static uint32_t stock_shortcut_point(void)
{
#ifdef OASIS_SETTINGS63
    /* .061 full map, not the split preview. Opens the OEM control only. */
    if (settings55.shortcut==1) return (438U << 16) | 238U;
#endif
    return QUICK_POINT;
}

static void open_stock_shortcut(CE_HANDLE input)
{
    const uint32_t point = stock_shortcut_point();
    HomeState *state = &home_state;
#ifdef OASIS_QUICK68
    state->quick_down68 = 0;
#endif
#ifdef OASIS_ROUTE70
    OutputDebugStringW(point == QUICK_POINT ? L"O70 star\r\n" : L"O70 volume\r\n");
#endif
    state->quick_input = input;
    state->quick_tick = GetTickCount();
    if (!PostMessageW(input, WM_DOWN, HOME_QUICK_TOUCH | 1, point) ||
        !PostMessageW(input, WM_UP, HOME_QUICK_TOUCH, point))
        state->quick_input = 0;
}

enum {
    CLOCK_SETTINGS_SHOT = 101 /* SHOT_NMN09 */
};
#ifndef I30_NATIVE_CLOCK
enum {
    CLOCK_SETTINGS_X = 657, CLOCK_SETTINGS_Y = 324,
    CLOCK_SETTINGS_WIDTH = 132, CLOCK_SETTINGS_HEIGHT = 82
};
static const CE_WCHAR clock_settings_class[] = L"I30.GD13MY.Home.ClockSettings.1";
static const CeRect clock_choices[] = {{2,34,64,78},{68,34,130,78}};
#endif

static int32_t clock_listener_proc(CE_HANDLE window, uint32_t msg, uint32_t wparam, int32_t lparam)
{
    HomeState *state = &home_state;
    if (msg == I30_HOME_CLOCK_REQUEST && state->clock_listener == window) {
        if (state->clock_home && !state->clock_requested &&
            (!state->active || !display_allowed(state->map)) &&
            GetTickCount() - wparam <= I30_HOME_CLOCK_REQUEST_MS && i30_stock_display_safe() &&
            !FindWindowW(projection_class,0)) {
            state->clock_requested = 1;
            state->clock_map_requested = 0;
            state->clock_request_tick = wparam;
            OutputDebugStringW(L"I30_HOME CLOCK request accepted\r\n");
        }
        return 0;
    }
    return DefWindowProcW(window,msg,wparam,lparam);
}

static void update_clock_listener(void)
{
    HomeState *state = &home_state;
    if (!state->clock_home) {
        state->clock_requested = 0;
        if (state->clock_listener) {
            CE_HANDLE listener = state->clock_listener;
            state->clock_listener = 0;
            DestroyWindow(listener);
        }
    } else if (!state->clock_listener) {
        CE_HANDLE module = GetModuleHandleW(0);
        HomeWindowClass cls = {0,clock_listener_proc,0,0,module,0,0,0,0,I30_HOME_CLOCK_CLASS};
        if (RegisterClassW(&cls) || GetLastError() == 1410U)
            state->clock_listener = CreateWindowExW(0,I30_HOME_CLOCK_CLASS,L"",0x80000000U,
                                                   0,0,0,0,0,0,module,0);
    }
}

static void clock_change(unsigned use_home)
{
    HomeState *state = &home_state;
    state->clock_save_failed = !i30_home_save_clock_preference(use_home);
    if (!state->clock_save_failed) {
        state->clock_home = use_home;
        update_clock_listener();
        OutputDebugStringW(use_home ? L"I30_HOME CLOCK mode home\r\n" :
                                     L"I30_HOME CLOCK mode stock\r\n");
    }
}

#ifdef I30_NATIVE_CLOCK
enum {
    OTHER_PAGE_TYPE = 3,
    ROW_CAPTION = 32, ROW_VALUE = 33,
    STOCK_PAGE_TYPE = 0x40/4, STOCK_SCENE = 0x10/4, STOCK_CONTROLLER = 4/4,
    STOCK_ROW_POOL = 0xd28/4, STOCK_ROW_COUNT = 0xeb8/4, STOCK_ROW_LIMIT = 100,
    STOCK_ROW_ITEMS = 18, CLOCK_ROW_OFFSET = 0x2e80/4,
    STOCK_COMMAND_END = 0x320/4, STOCK_COMMAND_WORDS = 8,
    STOCK_ITEM_SELECTED = 0x20, STOCK_ITEM_ENABLED = 2
};

#ifdef OASIS_SETTINGS63
/* .061 0x3af24 -> 0x1d9e4 takes a fixed record, not a string pointer.
 * The stock copy reads the UTF-16 unit count at +0x800 (0x1da40). */
typedef struct { CE_WCHAR text[1024]; uint32_t units; } Caption63;
_Static_assert(offsetof(Caption63,units)==0x800, "stock caption ABI");
#define CAPTION63(text) {text, sizeof(text)/sizeof(CE_WCHAR)-1}
static const Caption63 convenience63=CAPTION63(L"편의 기능");
static const Caption63 open63=CAPTION63(L"열기");
void stock_clock_set_caption(uint32_t *config, unsigned item, unsigned mode, const Caption63 *text);
#else
void stock_clock_set_caption(uint32_t *config, unsigned item, unsigned mode, const CE_WCHAR *text);
#endif
void stock_clock_set_state(uint32_t controller, unsigned item, unsigned state, unsigned scene);

void i30_home_append_clock_row(uint32_t *config)
{
    const uint32_t count = config[STOCK_ROW_COUNT];
    if (config[STOCK_PAGE_TYPE] != OTHER_PAGE_TYPE ||
        stock_home_active_shot() != CLOCK_SETTINGS_SHOT || !count || count >= STOCK_ROW_LIMIT)
        return;
    uint32_t *const row = config + CLOCK_ROW_OFFSET;
    const uint32_t pointer = (uint32_t)(uintptr_t)row;
    if (config[STOCK_ROW_POOL+count-1] == pointer)
        return;
    const uint32_t *previous = (const uint32_t *)(uintptr_t)config[STOCK_ROW_POOL+count-1];
    if (previous < config || previous > config+STOCK_ROW_POOL-STOCK_ROW_ITEMS)
        return;
    unsigned hits = 0;
    for (unsigned i = 0; i < STOCK_ROW_ITEMS; ++i) {
        const uint32_t item = previous[i];
        row[i] = item == 30 ? ROW_CAPTION : item == 29 ? ROW_VALUE : UINT32_MAX;
        hits += item == 29 || item == 30;
    }
    if (hits != 2)
        return;
    config[STOCK_ROW_POOL+count] = pointer;
    config[STOCK_ROW_COUNT] = count+1;
    OutputDebugStringW(L"I30_HOME CLOCK native row registered\r\n");
}

static int has_clock_row(const uint32_t *config)
{
    const uint32_t count = config[STOCK_ROW_COUNT];
    return config[STOCK_PAGE_TYPE] == OTHER_PAGE_TYPE && count && count <= STOCK_ROW_LIMIT &&
           config[STOCK_ROW_POOL+count-1] == (uint32_t)(uintptr_t)(config+CLOCK_ROW_OFFSET);
}

void i30_home_paint_clock_row(uint32_t *config)
{
    HomeState *state = &home_state;
    if (!has_clock_row(config))
        return;
    if (!state->clock_checked) {
        state->clock_checked = 1;
        state->clock_home = i30_home_clock_preference();
    }
#ifdef OASIS_NATIVE55
#ifdef OASIS_SETTINGS63
    stock_clock_set_caption(config,ROW_CAPTION,1,&convenience63);
    stock_clock_set_caption(config,ROW_VALUE,1,&open63);
#else
    stock_clock_set_caption(config,ROW_CAPTION,1,L"OASIS 설정");
    stock_clock_set_caption(config,ROW_VALUE,1,L"열기");
#endif
    stock_clock_set_state(config[STOCK_CONTROLLER],ROW_VALUE,STOCK_ITEM_ENABLED,config[STOCK_SCENE]);
#else
    stock_clock_set_caption(config,ROW_CAPTION,1,
                            state->clock_save_failed ? L"시계 버튼 기능  저장 실패" : L"시계 버튼 기능");
    stock_clock_set_caption(config,ROW_VALUE,1,state->clock_home ? L"홈 화면" : L"시계");
    stock_clock_set_state(config[STOCK_CONTROLLER],ROW_VALUE,
                          state->clock_home ? STOCK_ITEM_SELECTED : STOCK_ITEM_ENABLED,config[STOCK_SCENE]);
#endif
}

#ifdef OASIS_SETTINGS63
/* Boot auto can own a hidden listener on shot 101. It is not a parked map
 * (O62_QUERY requires shot 12). Permit only this stock settings owner,
 * never a visible projection or a cross-process window. */
static int settings_owner63(CE_HANDLE owner)
{
    if(!owner || stock_home_active_shot()!=CLOCK_SETTINGS_SHOT ||
       GetForegroundWindow()!=owner || stock_home_tpeg_visible() || !i30_stock_display_safe())return 0;
    return hidden_or_absent63(owner);
}
#else
#define settings_owner63 display_allowed
#endif

#ifdef OASIS_NATIVE55
#include "experiments/native55.h"
#endif
static int clock_command(const uint32_t *window)
{
    uint32_t *const config = (uint32_t *)(uintptr_t)window[0x2c/4];
    if (!config || config[STOCK_SCENE] != CLOCK_SETTINGS_SHOT ||
        stock_home_active_shot() != CLOCK_SETTINGS_SHOT || !has_clock_row(config))
        return 0;
    CE_HANDLE owner = map_owner(stock_home_current_window());
    if (!owner)
        owner = map_owner(stock_home_map_window());
#ifdef OASIS_NATIVE55
    if(!settings_owner63(owner)){
        OutputDebugStringW(i30_stock_display_safe()?L"O55 no owner\r\n":L"O55 priority\r\n");
        return 0;
    }
#endif
    if (settings_owner63(owner)) {
#ifdef OASIS_NATIVE55
        /* The native checkbox can issue its command on DOWN. Leave the
         * rest of that interaction to the stock page, including capture. */
        home_state.clock_owner=owner;
        if (!home_state.clock_settings) {
            home_state.clock_pressed=-1;
            settings55.tick=GetTickCount();
            PostMessageW(owner,0,0,0);
            OutputDebugStringW(L"O55 request\r\n");
        }
#else
        clock_change(!home_state.clock_home);
        i30_home_paint_clock_row(config);
#endif
    }
    return 0;
}

extern const uint32_t stock_clock_other_map[2], stock_clock_other_commands[];
extern uint32_t clock_command_map[2], clock_command_entries[];

const uint32_t *i30_home_clock_message_map(void)
{
    if (clock_command_map[1])
        return clock_command_map;
    // The OEM fills the member function pointers in this table at process startup.
    const uint32_t *const stock_checkbox = stock_clock_other_commands+0x220/4;
    if (stock_checkbox[0] != 0x111 || stock_checkbox[1] != 0x41f ||
        stock_checkbox[2] != 29 || stock_checkbox[3] != 7 || stock_checkbox[4] != 0xf6a4c ||
        stock_clock_other_commands[STOCK_COMMAND_END] != 0)
        return stock_clock_other_map;
    for (unsigned i = 0; i < STOCK_COMMAND_END; ++i)
        clock_command_entries[i] = stock_clock_other_commands[i];
    uint32_t *const command = clock_command_entries+STOCK_COMMAND_END;
    for (unsigned i = 0; i < STOCK_COMMAND_WORDS; ++i) {
        command[i] = stock_checkbox[i];
        command[i+STOCK_COMMAND_WORDS] = stock_clock_other_commands[STOCK_COMMAND_END+i];
    }
    command[2] = ROW_VALUE;
    command[4] = (uint32_t)(uintptr_t)clock_command;
    clock_command_map[0] = stock_clock_other_map[0];
    clock_command_map[1] = (uint32_t)(uintptr_t)clock_command_entries;
    return clock_command_map;
}
#else
static int clock_choice(int32_t position)
{
    const int x = (int16_t)position, y = (int16_t)((uint32_t)position >> 16);
    if (inside(clock_choices[0],x,y))
        return 1;
    return inside(clock_choices[1],x,y) ? 2 : 0;
}

static int32_t clock_settings_proc(CE_HANDLE window, uint32_t msg, uint32_t wparam, int32_t lparam)
{
    HomeState *state = &home_state;
    switch (msg) {
    case WM_PAINT: {
        HomePaint ps;
        CE_HANDLE dc = BeginPaint(window,&ps);
        if (dc) {
            const CeRect area = {0,0,CLOCK_SETTINGS_WIDTH,CLOCK_SETTINGS_HEIGHT};
            i30_ui_fill(dc,area,I30_UI_BACKGROUND);
            i30_ui_panel(dc,area);
            i30_ui_text(dc,state->clock_body,state->clock_save_failed ? L"저장 실패" : L"시계 버튼 기능",
                        (CeRect){3,2,CLOCK_SETTINGS_WIDTH-3,34},
                        state->clock_save_failed ? I30_UI_WARNING : I30_UI_TEXT,I30_UI_CENTER);
            i30_ui_control(dc,state->clock_body,L"시계",clock_choices[0],I30_UI_PANEL,
                           !state->clock_home,state->clock_pressed == 1,0);
            i30_ui_control(dc,state->clock_body,L"홈 화면",clock_choices[1],I30_UI_PANEL,
                           state->clock_home,state->clock_pressed == 2,0);
            EndPaint(window,&ps);
        }
        return 0;
    }
    case WM_MOUSEACTIVATE:
        return 3;
    case WM_DOWN:
        state->clock_pressed = display_allowed(state->clock_owner) ? clock_choice(lparam) : 0;
        InvalidateRect(window,0,0);
        return 0;
    case WM_UP: {
        const int choice = clock_choice(lparam);
        if (choice && choice == state->clock_pressed && display_allowed(state->clock_owner) &&
            stock_home_active_shot() == CLOCK_SETTINGS_SHOT) {
            const unsigned use_home = choice == 2;
            if (use_home != state->clock_home)
                clock_change(use_home);
        }
        state->clock_pressed = 0;
        InvalidateRect(window,0,0);
        return 0;
    }
    case WM_CANCELMODE:
    case WM_CAPTURECHANGED:
        state->clock_pressed = 0;
        InvalidateRect(window,0,0);
        break;
    case WM_DESTROY:
        if (state->clock_settings == window) {
            state->clock_settings = 0;
            if (state->clock_body)
                DeleteObject(state->clock_body);
            state->clock_body = 0;
        }
        break;
    }
    return DefWindowProcW(window,msg,wparam,lparam);
}

static void update_clock_settings(CE_HANDLE owner)
{
    HomeState *state = &home_state;
    if (owner && !display_allowed(owner))
        owner = 0;
    if (state->clock_settings && state->clock_owner != owner) {
        CE_HANDLE settings = state->clock_settings;
        state->clock_pressed = 0;
        DestroyWindow(settings);
    }
    if (!owner || state->clock_settings)
        return;
    static const struct {
        int32_t height,width,escapement,orientation,weight;
        uint8_t charset_flags[8];
        CE_WCHAR face[32];
    } font = {-17,0,0,0,400,{0,0,0,129},{0}};
    CE_HANDLE module = GetModuleHandleW(0);
    HomeWindowClass cls = {0,clock_settings_proc,0,0,module,0,0,0,0,clock_settings_class};
    if (!RegisterClassW(&cls) && GetLastError() != 1410U)
        return;
    if (!state->clock_body)
        state->clock_body = CreateFontIndirectW(&font);
    if (!state->clock_body)
        return;
    state->clock_owner = owner;
    state->clock_settings = CreateWindowExW(0x08000000U,clock_settings_class,L"",0x84000000U,
        CLOCK_SETTINGS_X,CLOCK_SETTINGS_Y,CLOCK_SETTINGS_WIDTH,CLOCK_SETTINGS_HEIGHT,owner,0,module,0);
    if (state->clock_settings) {
        if (SetWindowPos(state->clock_settings,0,CLOCK_SETTINGS_X,CLOCK_SETTINGS_Y,
                         CLOCK_SETTINGS_WIDTH,CLOCK_SETTINGS_HEIGHT,0x250U))
            return;
        DestroyWindow(state->clock_settings);
    }
    if (state->clock_body)
        DeleteObject(state->clock_body);
    state->clock_body = 0;
}
#endif

#ifdef OASIS_REENTRY110
static void other110(void);
#endif
static void poll_clock(CE_HANDLE input, uint32_t tick)
{
    HomeState *state = &home_state;
    const unsigned shot = stock_home_active_shot();
    if (shot == CLOCK_SETTINGS_SHOT && !state->clock_page_open) {
        state->clock_page_open = 1;
#ifdef OASIS_REENTRY110
        other110();
#endif
        OutputDebugStringW(L"I30_HOME CLOCK Other shot active\r\n");
    } else if (shot != CLOCK_SETTINGS_SHOT) {
        state->clock_page_open = 0;
    }
    if (state->clock_checked && shot != CLOCK_SETTINGS_SHOT && !state->clock_settings &&
        !state->clock_requested && (!state->clock_home || state->clock_listener))
        return;
    CE_HANDLE owner = map_owner(input);
    if (!owner)
        owner = map_owner(stock_home_map_window());
    const int owns_display = display_allowed(owner);
#ifndef I30_NATIVE_CLOCK
    CE_HANDLE settings_owner = shot == CLOCK_SETTINGS_SHOT ? map_owner(stock_home_current_window()) : 0;
    update_clock_settings(shot == CLOCK_SETTINGS_SHOT && !settings_owner ? owner : settings_owner);
#endif
    if (!state->clock_checked && owns_display && (shot == 12 || shot == CLOCK_SETTINGS_SHOT)) {
        state->clock_checked = 1;
        state->clock_home = i30_home_clock_preference();
    }
    if (state->clock_home && !state->clock_listener)
        update_clock_listener();
    if (!state->clock_requested)
        return;
    if (tick - state->clock_request_tick > I30_HOME_CLOCK_REQUEST_MS || stock_camera_active() ||
        FindWindowW(projection_class,0)) {
        state->clock_requested = 0;
        return;
    }
    if (!owns_display)
        return;
    if (shot == 12) {
        CePoint origin;
        CE_HANDLE home_input = map_owner(input) == owner ? input : owner;
        /* The first stock map can paint before its WinCE client is ready. */
        if (!state->active && !home_origin(owner,&origin,&home_input))
            return;
        state->clock_requested = 0;
        if (!state->active)
            create_home(home_input,owner,origin);
    } else if (!state->clock_map_requested) {
        state->clock_map_requested = 1;
        stock_home_navigation(4);
    }
}

#ifdef OASIS_HOME54
/* Navigation UI thread only. Keep the module resident like the .061 menu.
 * Never toggle an already open projection or dispatch through the camera. */
#ifdef OASIS_TOUCH78
/* A Home tap on a parked session must not become a fresh toggle when
 * the link vanishes between DOWN, UP and dismissal of the Home window. */
typedef struct {CE_HANDLE window; int service;} HomeTarget78;
extern HomeTarget78 touch78;
#ifdef OASIS_REENTRY110
#include "experiments/reentry110.h"
#endif
static void press78(void)
{
    touch78.window=FindWindowW(projection_class,0);
    touch78.service=event61(L"OASIS.61.Service");
}
static int same78(HomeTarget78 target)
{
    return target.service>=0 && FindWindowW(projection_class,0)==target.window &&
           event61(L"OASIS.61.Service")==target.service;
}
#ifdef OASIS_LAUNCH81
/* A window can outlive the service event during attach and teardown.
 * Toggle on an existing manual projection can request user_exit. Never
 * route an ambiguous Home press through that entry point. */
static int start81(HomeTarget78 target)
{
    return !target.window && target.service==0 && same78(target) &&
           !FindWindowW(projection_class,0);
}
#endif
static int resume78(HomeTarget78 target, CE_HANDLE map)
{
    return target.window && target.service==1 && same78(target) &&
#ifdef OASIS_BOUND79
           for_target79(map,O62_RESUME,target.window)==O62_HANDLED;
#else
           link62(map,O62_RESUME)==O62_HANDLED;
#endif
}
#endif

static void launch_projection54(void)
{
    HomeState *s=&home_state;
    CE_HANDLE map=s->map;
    if (!display_allowed(map) || stock_home_active_shot()!=12) return;
#ifdef OASIS_HOME56
    check56();
#ifdef OASIS_HOME61
    settings55.status61=observe61();
#ifdef OASIS_HOME62
#ifdef OASIS_TOUCH78
    HomeTarget78 target=touch78;
    if(!same78(target)){
        InvalidateRect(s->panel,&header,0);
        return;
    }
#endif
#ifdef OASIS_BOUND79
    if(s->aa_error<2 && target.window &&
       for_target79(map,O62_QUERY,target.window)==O62_PARKED) {
        if(!target.service)return;
#else
    if(s->aa_error<2 && link62(map,O62_QUERY)==O62_PARKED) {
#ifdef OASIS_TOUCH78
        if(!target.service)return;
#endif
#endif
        close_home(1);
#ifdef OASIS_TOUCH78
        if(!resume78(target,map))
#else
        if(link62(map,O62_RESUME)!=O62_HANDLED)
#endif
            OutputDebugStringW(L"O62 resume cancelled\r\n");
        return;
    }
#endif
#ifdef OASIS_LAUNCH81
    if(target.window && !target.service){
        InvalidateRect(s->panel,&header,0);
        return;
    }
#endif
    if(settings55.status61 && s->aa_error<2) {
        settings55.system_origin=s->settings_open==5 ? 5 : 0;
        s->settings_open=4;
        redraw55();
        return;
    }
#endif
    if (s->aa_error>1) {
        s->settings_open=5;
        redraw55();
        return;
    }
#endif
    s->aa_error=1;
    if (GetFileAttributesW(W54(I30_SAFE_MODE_PREF))==UINT32_MAX && GetLastError()==2 &&
        GetFileAttributesW(L"\\DiskA\\install.a")==UINT32_MAX && GetLastError()==2) {
        CE_HANDLE dll=GetModuleHandleW(L"i30nav.dll");
        if (!dll) dll=LoadLibraryW(L"\\DiskA\\Application\\NAVI\\i30nav.dll");
        typedef int (*Launch)(CE_HANDLE);
        Launch launch=dll ? (Launch)GetProcAddressW(dll,L"I30ToggleProjection") : 0;
        if (launch && display_allowed(map) && stock_home_active_shot()==12) {
            close_home(1);
            if (display_allowed(map) && stock_home_active_shot()==12 &&
#ifdef OASIS_LAUNCH81
                start81(target) &&
#elif defined(OASIS_TOUCH78)
                !target.service && same78(target) &&
#endif
                launch(map)) {
#ifdef OASIS_SESSION89
                remember89(map);
#endif
                s->aa_error=0;
                /* Only a launch from this card gets a return to Home. No
                 * foreground change until the projection window is gone. */
                s->restore_map=map;
                s->restore_input=map;
                s->reopen_home=3;
                return;
            }
            if (display_allowed(map) && stock_home_active_shot()==12) open_home(map);
        }
    }
    if (s->panel) InvalidateRect(s->panel,&header,0);
}
#endif

static int hit_shortcut(int x, int y)
{
    for (unsigned i = 0; i < sizeof(shortcuts) / sizeof(*shortcuts); ++i)
#ifdef OASIS_CHIME66
        /* Keep the three lower controls disjoint. Expand into the empty
         * bottom margin only. The map, media and modal bounds never grow. */
        if (enabled(i) && (inside(*button_bounds(i), x, y) ||
            (!home_state.settings_open && (i==1 || i==2 || i==QUICK_ACTION-1) &&
             y>=366 && y<468 && x>=shortcuts[i].left-4 && x<shortcuts[i].right+4)))
#else
        if (enabled(i) && inside(*button_bounds(i), x, y))
#endif
            return (int)i + 1;
    return 0;
}

int i30_home_message(CE_HANDLE window, uint32_t msg, uint32_t position, uint32_t shot)
{
    HomeState *state = &home_state;
    if (msg == WM_CANCELMODE || msg == WM_CAPTURECHANGED) {
        if (state->pressed)
            InvalidateRect(state->panel, button_paint_bounds((unsigned)state->pressed - 1), 0);
        state->gesture = OWNER_NONE;
        state->pressed = 0;
        return 0;
    }
    if (msg < WM_MOUSEMOVE || msg > WM_UP)
        return 0;
    const int x = (int16_t)position, y = (int16_t)(position >> 16);

    if (!state->active) {
        const int inside_clock = shot == 12 && !state->entry &&
                                 inside((CeRect){8,64,94,108},x,y);
        if (msg == WM_DOWN && inside_clock && display_allowed(map_owner(window)))
            state->gesture = OWNER_ENTRY;
        const int consume = state->gesture == OWNER_ENTRY || state->gesture == OWNER_BLOCK;
        if (msg == WM_MOUSEMOVE && consume && !inside_clock)
            state->gesture = OWNER_BLOCK;
        if (msg == WM_UP && consume) {
            const int enter = inside_clock && state->gesture == OWNER_ENTRY;
            state->gesture = OWNER_NONE;
            if (enter)
                open_home(window);
        }
        return consume;
    }

    if (window != state->map_input && window != state->map && window != state->panel)
        return 0;
    if (msg == WM_DOWN) {
        state->gesture = OWNER_PANEL;
        state->pressed = hit_shortcut(x,y);
#ifdef OASIS_TOUCH78
        if(state->pressed==AA_ACTION)press78();
#endif
        state->down_x = x;
        state->down_y = y;
        if (state->pressed)
            InvalidateRect(state->panel, button_paint_bounds((unsigned)state->pressed - 1), 0);
    } else if (state->gesture == OWNER_PANEL) {
        const int action = state->pressed;
        const int dx = x - state->down_x, dy = y - state->down_y;
        const int tap = dx >= -MAP_TAP_SLOP && dx <= MAP_TAP_SLOP &&
                        dy >= -MAP_TAP_SLOP && dy <= MAP_TAP_SLOP;
        const int within = action && (action != 1 || tap) && hit_shortcut(x,y) == action;
        const int closes_panel = msg == WM_UP && within && (action <= 3 || action == QUICK_ACTION);
        if (msg == WM_UP || !within) {
            state->pressed = 0;
            if (action && !closes_panel)
                InvalidateRect(state->panel, button_paint_bounds((unsigned)action - 1), 0);
        }
        if (msg == WM_UP) {
            state->gesture = OWNER_NONE;
#ifdef OASIS_HOME54
#ifdef OASIS_HOME58
#ifdef OASIS_SETTINGS63
#else
            if (within && action==LINK58) {
                detach55();
                state->setting_error=0;
                options54();
                check56();
#ifdef OASIS_HOME61
#ifdef OASIS_HOME62
                if(state->settings_open==4){
                    settings55.routing61=read_route61();
                    state->settings_open=10;
                    redraw55();
                    return 1;
                }
#endif
                if(state->settings_open==5){
                    state->settings_open=settings55.manager_origin;
                    redraw55();
                    return 1;
                }
                settings55.manager_origin=settings55.system_origin=0;
#endif
                state->settings_open=settings55.shortcut==1 ? 4 : settings55.shortcut==2 ? 2 : 5;
                redraw55();
                return 1;
            }
#endif
#endif
            if (within && action==AA_ACTION) {
#if defined(OASIS_HOME55) && !defined(OASIS_SETTINGS63)
                if(state->settings_open){
#ifdef OASIS_HOME61
                    if(state->settings_open==3 && settings55.status==USB55_PREVIEW &&
                       !settings55.thread && unpack61(&settings55.data)>=0){
                        settings55.routing61=read_route61();
                        state->setting_error=settings55.routing61<0;
                        state->settings_open=PANEL61_IMPORT;
                        redraw55();
                        return 1;
                    }
#endif
                    detach55();
#ifdef OASIS_HOME61
#ifdef OASIS_HOME62
                    if(state->settings_open>=10)state->settings_open=4;
                    else
#endif
                    if(state->settings_open==4){
                        settings55.routing61=read_route61();
                        state->settings_open=PANEL61_AUDIO;
                    } else if(state->settings_open==PANEL61_AUDIO || state->settings_open==7)
                        state->settings_open=4;
                    else
#endif
                    state->settings_open=state->settings_open==2 ? 1 : 2;
                    state->setting_error=0;
                    options54();
                    redraw55();
                    return 1;
                }
#endif
                launch_projection54();
                return 1;
            }
#endif
#ifdef OASIS_SETTINGS63
            if(within && action>AA_ACTION && state->settings_open){
                unsigned row=(unsigned)action-AA_ACTION-1U;
                if(state->settings_open!=5)manage55(row);
                else if(row==3){
                    settings55.system_origin=5;
                    state->settings_open=4;
                    redraw55();
                }else if(row==2 && state->radio_state){
                    const volatile HomeRadioState *av=state->radio_state;
                    if(av->window==(uint32_t)(uintptr_t)state->panel && !av->command &&
                       (av->controls & HOME_AV_CAN_OPEN) && home_source_context(av->sample,av->controls)==
                           home_source_context(state->radio,state->radio_controls)){
                        state->settings_open=0;
                        redraw55();
                        radio_command(5);
                    }
                }
#else
            if (within && action == STARTUP_ACTION) {
#ifdef OASIS_HOME54
#ifdef OASIS_HOME55
                detach55();
#endif
                state->settings_open=!state->settings_open;
                state->setting_error=0;
                if (state->settings_open) options54();
                InvalidateRect(state->panel,&header,0);
                InvalidateRect(state->panel,&radio_rect,0);
            } else if (within && action>AA_ACTION && state->settings_open) {
                unsigned row=(unsigned)action-AA_ACTION-1U;
#ifdef OASIS_HOME55
#ifdef OASIS_HOME56
                if(state->settings_open==5) {
                    if (row==0) launch_projection54();
                    else if (row==1) {
                        options54();
                        state->settings_open=1;
                        redraw55();
                    } else if (row==2 && state->radio_state && state->radio_state->listener &&
                               (state->radio_controls & HOME_AV_CAN_OPEN)) {
#ifdef OASIS_HOME59
                        const volatile HomeRadioState *av=state->radio_state;
                        if (av->window!=(uint32_t)(uintptr_t)state->panel || av->command ||
                            !(av->controls & HOME_AV_CAN_OPEN) ||
                            home_source_context(av->sample,av->controls)!=
                            home_source_context(state->radio,state->radio_controls))
                            return 1;
#endif
                        state->settings_open=0;
                        redraw55();
                        radio_command(5);
                    } else if (row==3) {
#ifdef OASIS_HOME61
                        settings55.system_origin=5;
#endif
                        state->settings_open=4;
                        redraw55();
                    }
                    return 1;
                }
#endif
                if(state->settings_open>1){
                    manage55(row);
                    return 1;
                }
#endif
#ifdef OASIS_HOME62
                if (!save_guard62()) state->setting_error=1;
                else
#elif defined(OASIS_HOME61)
                if (settings55.thread || !allowed55() || startup55()!=(int)state->prefer_home)
                    state->setting_error=1;
                else
#endif
                if (!row) toggle_startup();
                else if (row<=3) {
                    state->setting_error=!toggle_option54(row-1,state->options[row-1]);
                    options54();
                }
                InvalidateRect(state->panel,&header,0);
                InvalidateRect(state->panel,&radio_rect,0);
#else
                toggle_startup();
#endif
#endif /* settings layout */
            } else if (within && action == QUICK_ACTION) {
                CE_HANDLE input = state->map_input;
#ifdef OASIS_ROUTE70
                OutputDebugStringW(input ? L"O70 quick\r\n" : L"O70 absent\r\n");
#endif
                close_home(1);
                if (input && stock_home_active_shot() == 12 && display_allowed(map_owner(input)))
                    open_stock_shortcut(input);
            } else if (within && action >= 4) {
                radio_command((unsigned)action-1);
            } else if (within) {
                close_home(1);
                if (action != 1)
                    stock_home_navigation((unsigned)action);
            }
        }
    }
    return 1;
}

/* Run before the stock preprocessor caches a down event for later map dragging. */
#ifdef OASIS_MAPCLOCK72
static void tick72(void);
#endif
int i30_home_preprocess(uint32_t *message)
{
    HomeState *state = &home_state;
#ifdef OASIS_HOME55
    poll55();
#endif
    const CE_HANDLE window = (CE_HANDLE)(uintptr_t)message[0];
    const uint32_t msg = message[1];
    const int touch = msg >= WM_MOUSEMOVE && msg <= WM_UP;
#ifdef OASIS_QUICK68
    /* Delayed shortcut requests never win over a later physical gesture.
     * Consume stale synthetic events even if Home has reopened. */
    if ((msg==WM_DOWN || msg==WM_UP) && (message[2]&HOME_QUICK_TOUCH)) {
        const int valid = !state->active && window && state->quick_input==window &&
            state->quick_down68==(msg==WM_UP) && message[3]==stock_shortcut_point() &&
            GetTickCount()-state->quick_tick<=1000U && stock_home_active_shot()==12 &&
            display_allowed(map_owner(window));
#ifdef OASIS_ROUTE70
        OutputDebugStringW(valid ? (msg==WM_DOWN ? L"O70 down\r\n" : L"O70 up\r\n") :
            !state->quick_input ? L"O70 revoked\r\n" : GetTickCount()-state->quick_tick>1000U ?
            L"O70 stale\r\n" : L"O70 owner\r\n");
#endif
        state->quick_down68 = valid && msg==WM_DOWN;
        if (!state->quick_down68) state->quick_input=0;
        message[2]&=~HOME_QUICK_TOUCH;
        return !valid;
    }
    if (msg==WM_DOWN || msg==WM_CANCELMODE || msg==WM_CAPTURECHANGED) {
#ifdef OASIS_ROUTE70
        if(state->quick_input) OutputDebugStringW(msg==WM_DOWN ? L"O70 physical\r\n" :
            msg==WM_CANCELMODE ? L"O70 cancel\r\n" : L"O70 capture\r\n");
#endif
        state->quick_input=0;
        state->quick_down68=0;
    }
#endif
#ifdef OASIS_MAP65
    /* A cancel sent to the foreground proxy never reaches the render
     * child. Invalidate the gesture before another window consumes UP. */
    if (state->routed65==2 && window==state->entry_owner &&
        (msg==WM_MOUSEMOVE || msg==WM_UP)) {
        if (msg==WM_UP) state->routed65=0;
        return 1;
    }
    if (state->routed65 && (msg==WM_DOWN || msg==WM_CANCELMODE ||
        msg==WM_CAPTURECHANGED || (touch && window!=state->entry_owner))) {
        state->routed65=0;
        if (state->entry) entry_proc(state->entry,WM_CANCELMODE,0,0);
    }
#endif
#ifdef OASIS_NATIVE55
    if (!state->clock_settings && state->clock_pressed==-1) {
        U elapsed=GetTickCount()-settings55.tick;
        if (!owns55() || elapsed>1800 || msg==WM_DOWN || msg==WM_CANCELMODE) {
            OutputDebugStringW(L"O55 cancelled\r\n");
            state->clock_pressed=0;
        } else if (msg==WM_UP) {
            /* Wake normal dispatch once after the checkbox releases capture.
             * No polling thread and no synthetic gesture. */
            PostMessageW(state->clock_owner,0,0,0);
        } else if (!touch && !GetCapture() && !(GetKeyState(1)&0x8000)) {
            state->clock_pressed=0;
            native_open55(state->clock_owner);
            if(state->clock_settings)OutputDebugStringW(L"O55 opened\r\n");
        }
    }
    if (state->clock_settings) {
        const int popup=window==state->clock_settings;
        if (!owns55()) {
            DestroyWindow(state->clock_settings);
            if (popup) return 1;
#ifdef OASIS_REFRESH80
        } else if (!touch && msg!=WM_CANCELMODE && msg!=WM_CAPTURECHANGED &&
                   refresh80(GetTickCount())) {
            InvalidateRect(state->clock_settings,0,0);
#endif
        } else if (touch && !popup) {
            /* Like the map panel, .061 may dispatch to the parent. Only
             * redirect when the real screen point belongs to this window. */
            CePoint p={(int16_t)message[3],(int16_t)(message[3]>>16)};
            if (map_owner(window)==state->clock_owner && ClientToScreen(window,&p) &&
                WindowFromPoint(p)==state->clock_settings && p.x>=0 && p.x<800 && p.y>=0 && p.y<480) {
                native_proc55(state->clock_settings,msg,message[2],(p.y<<16)|p.x);
            } else state->clock_pressed=0;
            return 1;
        }
    }
#endif
    if (window && (window == state->clock_listener || window == state->clock_settings)) {
        DispatchMessageW(message);
        return 1;
    }
    if (!state->active) {
#ifndef OASIS_QUICK68
#ifdef OASIS_SETTINGS63
        if ((msg == WM_DOWN || msg == WM_UP) && (message[2] & HOME_QUICK_TOUCH)) {
            const int valid = message[3] == stock_shortcut_point() && state->quick_input == window && GetTickCount() - state->quick_tick <= 1000 &&
#else
        if ((msg == WM_DOWN || msg == WM_UP) && (message[2] & HOME_QUICK_TOUCH) &&
            message[3] == QUICK_POINT) {
            const int valid = state->quick_input == window && GetTickCount() - state->quick_tick <= 1000 &&
#endif
                              stock_home_active_shot() == 12 && display_allowed(map_owner(window));
            if (!valid || msg == WM_UP)
                state->quick_input = 0;
            message[2] &= ~HOME_QUICK_TOUCH;
            return !valid;
        }
#endif
        const uint32_t tick = GetTickCount();
        if ((state->clock_checked || tick >= 4000) && tick - state->clock_update_tick >= 250) {
            state->clock_update_tick = tick;
            poll_clock(window,tick);
#ifdef OASIS_MAPCLOCK72
            tick72();
#endif
        }
#ifdef OASIS_HOME54
        if (!state->startup_checked && msg==WM_DOWN && stock_home_active_shot()==12 &&
            map_owner(window) && display_allowed(map_owner(window))) {
            state->startup_checked=1;
            state->prefer_home=selected_startup();
        }
        if (state->restore_map && ((msg==WM_DOWN && !stock_camera_active() &&
            (state->reopen_home!=3 || !FindWindowW(projection_class,0))) ||
            (state->reopen_home==3 && stock_home_active_shot()!=12) ||
            (state->reopen_home==2 && (stock_home_active_shot()!=12 ||
             tick-state->retry_tick>2500U)))) {
            /* Cancel only the panel. The map still needs its full-size
             * viewport invalidated when it regains the display. */
            state->reopen_home=-1;
            state->clear_since=0;
        }
#endif
        if (state->restore_map && tick - state->check_tick >= 100
#ifdef OASIS_SESSION89
            /* A parked projection is still live. A NAVI press must leave
             * the full map in front until the user chooses another action. */
            && (state->reopen_home!=3 || !FindWindowW(projection_class,0))
#endif
        ) {
            state->check_tick = tick;
            if (!state->reopen_home)
#ifdef OASIS_RETURN65
                state->reopen_home = stock_camera_active() ||
                    (FindWindowW(projection_class,0) && !hidden_or_absent63(state->restore_map));
#else
                state->reopen_home = stock_camera_active() || !!FindWindowW(projection_class, 0);
#endif
            CE_HANDLE map = stock_home_active_shot() == 12 ? map_owner(state->restore_map) : 0;
            if (!map && state->reopen_home && stock_home_active_shot() == 12)
                map = map_owner(stock_home_map_window());
#ifdef OASIS_HOME54
            /* Do not reopen in a transient map grant during camera hand-off.
             * Require consecutive valid samples. A new press cancels replay. */
            if (!map && stock_home_active_shot()==12)
                map=map_owner(stock_home_map_window());
            if (state->reopen_home==3 && !FindWindowW(projection_class,0)) {
                state->reopen_home=2;
                state->retry_tick=tick;
            }
#ifdef OASIS_REJOIN87
            /* map_owner also accepts a temporary foreground from this process.
             * Do not spend the single camera retry on that window or count
             * time over another owner towards the original map's grant. */
            if (state->reopen_home==2 && map!=state->restore_map)
                map=0;
#endif
            if (state->reopen_home>0 && !display_allowed(map))
                state->clear_since=0;
            else if (state->reopen_home>0 && !state->clear_since)
                state->clear_since=tick;
            if (display_allowed(map) && (state->reopen_home<=0 ||
                (state->clear_since && tick-state->clear_since>=350U))) {
                state->clear_since=0;
#else
            if (display_allowed(map)) {
#endif
                CE_HANDLE input = state->restore_input;
#ifdef OASIS_RETURN65
                const int reopen = state->reopen_home>0 &&
                    prior_map65(state->restore_map,map,input) ? state->reopen_home : 0;
#else
                const int reopen = state->reopen_home;
#endif
                state->restore_map = 0;
                state->restore_input = 0;
                state->reopen_home = 0;
                if (reopen>0) {
                    open_home(map_owner(input) == map ? input : map);
#ifdef OASIS_HOME54
                    state->restoring=state->active && reopen==1;
#endif
                }
                if (!state->active) {
                    refresh_map_view();
#ifdef OASIS_EXPOSE87
                    /* A pending map-only return may have consumed both entry
                     * paints before the OEM refresh above. Restore only the
                     * child's bounded repaint budget, not foreground rights. */
                    if (state->entry && state->child63 && !state->entry_pressed &&
                        GetParent(state->entry)==stock_home_map_window())
                        state->entry_refresh63=2;
#endif
                }
            }
        }
#ifdef OASIS_MAP64
        /* On .061 the visible map may dispatch LCD input to its foreground
         * plane while the child renders exactly one screen to the right.
         * Never translate arbitrary same-process windows or covered points. */
        if (state->entry && state->child63 && window && window!=state->entry &&
            (msg==WM_DOWN || (state->entry_pressed && (msg==WM_UP || msg==WM_MOUSEMOVE)))) {
            CePoint p={(int16_t)message[3],(int16_t)(message[3]>>16)};
            CePoint base={0,0}, corner={0,0}, origin;
            CeRect bounds;
            CE_HANDLE render=stock_home_map_window(), input=window;
#ifdef OASIS_MAP65
            /* A different route cannot finish a native child press. */
            if (msg != WM_DOWN && !state->routed65) {
                entry_proc(state->entry,WM_CANCELMODE,0,0);
                return 0;
            }
#endif
            if ((unsigned)(p.x-ENTRY_X)<ENTRY_WIDTH && (unsigned)(p.y-ENTRY_Y)<ENTRY_HEIGHT &&
                stock_home_active_shot()==12 && window==GetForegroundWindow() &&
                (msg==WM_DOWN || window==state->entry_owner) &&
                render && render==GetParent(state->entry) && IsWindowVisible(state->entry) &&
                map_owner(render)==window && display_allowed(window) &&
                home_origin(window,&origin,&input) && !origin.x && !origin.y &&
                GetClientRect(render,&bounds) && full_map_client(bounds) &&
                ClientToScreen(render,&base) && base.x==SCREEN_WIDTH && !base.y &&
                ClientToScreen(state->entry,&corner) &&
                corner.x==base.x+ENTRY_X && corner.y==ENTRY_Y && WindowFromPoint(p)==window) {
#ifdef OASIS_MAP65
                if(msg==WM_DOWN) state->routed65=1;
                if(msg==WM_UP) state->routed65=0;
#endif
                if(msg==WM_DOWN) state->entry_owner=window;
                entry_proc(state->entry,msg,message[2],((p.y-ENTRY_Y)<<16)|(p.x-ENTRY_X));
                return 1;
            }
            if (state->entry_pressed) {
#ifdef OASIS_MAP65
                state->routed65=msg==WM_MOUSEMOVE ? 2 : 0;
                entry_proc(state->entry,WM_CANCELMODE,0,0);
#else
                if (msg!=WM_MOUSEMOVE) entry_proc(state->entry,WM_CANCELMODE,0,0);
#endif
                return 1;
            }
        }
#endif
        if (state->entry && window == state->entry) {
            DispatchMessageW(message);
            return 1;
        }
#ifdef OASIS_REPAINT87
        /* A .061 map gesture (including stop/resume guidance) can redraw
         * straight over an already exposed child. Re-arm its existing check
         * for the next dispatch. Never paint before stock sees the UP. */
        if (msg==WM_UP && state->entry && state->child63 && !state->entry_pressed &&
            window &&
#ifndef OASIS_MENUPAINT87
            (window==state->entry_owner || window==GetParent(state->entry)) &&
#else
            /* My Menu is another native target. A release is a dirty hint
             * only. update_entry still requires a visible, unoccluded child. */
            window!=state->entry && stock_home_active_shot()==12 &&
#endif
            GetParent(state->entry)==stock_home_map_window()) {
            state->entry_refresh63=2;
            return 0;
        }
#endif
        if (!state->active && tick - state->entry_tick >= 300) {
            state->entry_tick = tick;
#ifdef OASIS_REENTRY110
            if(!touch)idle_map110();
#endif
            update_entry(window);
        }
        if (state->active && touch)
            return 1;
        return 0;
    }
    const uint32_t tick = GetTickCount();
    const unsigned shot = stock_home_active_shot();
    const int panel_target = window == state->panel;
    if (shot != 12 || msg == WM_DOWN || msg == WM_UP || tick - state->check_tick >= 100) {
        state->check_tick = tick;
        if (shot != 12 || !display_allowed(state->map)) {
            const int home_touch = touch && (window == state->map || window == state->map_input);
            OutputDebugStringW(L"I30_HOME stock display preemption\r\n");
            state->restore_map = state->map;
            state->restore_input = state->map_input;
#ifdef OASIS_RETURN65
            /* A parked invisible listener is not a projection interruption. */
            state->reopen_home = stock_camera_active() ||
                (FindWindowW(projection_class,0) && !hidden_or_absent63(state->map));
            state->gesture = OWNER_NONE;
            state->quick_input = 0;
#else
            state->reopen_home = stock_camera_active() || !!FindWindowW(projection_class, 0);
#endif
#ifdef OASIS_HOME54
            /* The map may briefly be granted, then revoked before our first
             * paint. Relinquish it now. Carry only one unpainted camera return
             * across that edge, never a user action or another selected shot. */
            if (!state->reopen_home && state->restoring && !state->art_timed &&
                !touch && shot==12 && !state->quick_input) {
                state->reopen_home=2;
                state->retry_tick=tick;
            }
#endif
            close_home(0);
            return panel_target || home_touch;
        }
    }
#ifdef OASIS_HOME61
    if (tick-settings55.update61>=1000U && !state->pressed && !touch) {
        settings55.update61=tick;
#ifdef OASIS_SETTINGS63
        U minute=minute63();
        if(minute!=settings55.minute63){
            settings55.minute63=minute;
            InvalidateRect(state->panel,&clock_rect63,0);
        }
#endif
        U mode=observe61();
#ifdef OASIS_SOUNDCARD89
        const int sound_changed=refresh_sound89(mode);
#ifdef OASIS_SAMPLE89
        if(!mode && !state->settings_open && !state->radio &&
           !(state->radio_controls&HOME_AV_SOURCE_MASK))
            InvalidateRect(state->panel,&radio_rect,0);
#endif
        if (mode!=settings55.status61 || sound_changed) {
#else
        if (mode!=settings55.status61) {
#endif
            settings55.status61=(uint8_t)mode;
            redraw55();
        }
    }
#endif
    if (!state->radio_state && tick - state->av_connect_tick >= 500)
        connect_radio(state);
    if (touch || msg == WM_CANCELMODE || msg == WM_CAPTURECHANGED) {
        const int result = i30_home_message(window, msg, message[3], shot);
        return panel_target || result;
    }
    if (panel_target)
        DispatchMessageW(message);
    return panel_target;
}

#ifdef OASIS_TIME71
void mark_time71(unsigned site)
{
    OutputDebugStringW(site==1 ? L"O71 timer\r\n" : site==2 ? L"O71 update\r\n" : L"O71 refresh\r\n");
}
#endif

#ifdef OASIS_TIME72
void clock_trace72(unsigned kind,const unsigned *a)
{
    if(kind!=3 && (a[5]<0x80000 || a[5]>=0xa5000))return;
    const unsigned *o=(const unsigned *)a[0];
    volatile unsigned v[7];
    v[0]=kind; v[1]=a[5]; v[2]=a[0]; v[3]=a[1]; v[4]=a[2]; v[5]=v[6]=0;
    if(kind==3){
        v[3]=o[3]; v[4]=o[5]; v[5]=o[0x74/4]; v[6]=o[0x9ac/4];
    }
    unsigned short line[72];
    line[0]='O'; line[1]='7'; line[2]='2'; line[3]=32;
    unsigned n=4;
    for(unsigned k=0;k<7;k++){
        for(int j=28;j>=0;j-=4)line[n++]=L"0123456789ABCDEF"[(v[k]>>j)&15];
        line[n++]=' ';
    }
    line[n++]='\r'; line[n++]='\n'; line[n]=0;
    OutputDebugStringW(line);
}
#endif

#ifdef OASIS_MAPCLOCK72
/* Learn scalar control ID only from a real map clock update. Re-resolve
 * instance/window before calling. Never call a retained receiver. */
typedef struct { unsigned app, window, slot, minute; } ClockBinding72;
extern ClockBinding72 binding72;
extern void update_map_time72(void *,unsigned,unsigned);
static void *app72(void)
{
    void *app=*(void *volatile *)0x4dd88c;
    return app==*(void *volatile *)0x7baa64 ? app : 0;
}
#ifdef OASIS_REENTRY110
static unsigned map_app110(CE_HANDLE map)
{
    return binding72.window==(unsigned)map && binding72.app==(unsigned)app72() ? binding72.app : 0;
}
#endif
#ifdef OASIS_WITNESS108
/* One read-only snapshot on first rejection. No rebinding, focus or input. */
static void witness108(CE_HANDLE map,CE_HANDLE owner,CE_HANDLE w,unsigned gui,uint32_t pid)
{
    const Session89 *s=&session89;
    CE_HANDLE render=stock_home_map_window();
    uint32_t gone=0;
    CeRect r;
    CePoint p={0,0};
    CE_WCHAR row[24];
    row[0]='O'; row[1]='1'; row[2]='0'; row[3]='8'; row[4]=' ';
    row[21]='\r'; row[22]='\n'; row[23]=0;
    const unsigned match[]={
        s->projection==w, s->owner==owner, s->render==render, s->gui==gui && s->pid==pid,
        belongs89(map,gui,pid), belongs89(render,gui,pid), belongs89(owner,gui,pid),
        s->shot && !GetWindowThreadProcessId(s->shot,&gone),
        binding72.app && binding72.app==(unsigned)app72() && binding72.window==(unsigned)map,
        map==GetForegroundWindow() && map==stock_home_current_window() && stock_home_active_shot()==12,
        GetClientRect(map,&r) && !r.left && !r.top && !r.right && !r.bottom &&
            ClientToScreen(map,&p) && !p.x && !p.y,
        surface89(render,1), surface89(owner,owner==render), !IsWindowVisible(w),
        !GetCapture() && !(GetKeyState(1)&0x8000),
        i30_stock_display_safe() && !stock_home_tpeg_visible()
    };
    _Static_assert(sizeof(match)/sizeof(*match)==16,"O108 fields");
    for(unsigned i=0;i<16;++i) row[5+i]=match[i]?'1':'0';
    OutputDebugStringW(row);
}
#endif

void learn72(void *app,unsigned slot,unsigned shot)
{
    if(shot!=12 || slot==~0U || !app || app!=app72() || stock_home_active_shot()!=12)return;
    CE_HANDLE window=stock_home_current_window();
    if(!window)return;
    binding72.app=(unsigned)app;
    binding72.window=(unsigned)window;
    binding72.slot=slot;
    binding72.minute=minute63()+1;
#ifdef OASIS_REENTRY110
    learned110(window);
#endif
    OutputDebugStringW(L"O72 learned\r\n");
}
static void tick72(void)
{
    if(!binding72.window || home_state.active || home_state.settings_open ||
       home_state.clock_settings || stock_home_active_shot()!=12)return;
    unsigned minute=minute63();
    if(minute>=1440 || minute+1==binding72.minute)return;
    void *app=app72();
    CE_HANDLE current=stock_home_current_window();
    if(!app || binding72.app!=(unsigned)app || binding72.window!=(unsigned)current ||
       stock_camera_active() || !display_allowed(map_owner(current)))return;
    binding72.minute=minute+1;
    OutputDebugStringW(L"O72 minute\r\n");
    update_map_time72(app,binding72.slot,12);
}
#endif
