/* Private ARM test. Actual CE conversion, crop and rejection path, memory-only GDI. */
#define I30_VIDEO_RGB565 1
#include "../src/ce/ce_aa_video.c"

static I30Video video;
static unsigned calls,ends,blocks,frees,debug,wrong,revoked;
static unsigned char source[96];
static uint16_t narrow[I30_VIDEO_WIDTH*I30_VIDEO_HEIGHT];
static u32 wide[64],ref[64];

CE_HANDLE GetProcessHeap(void) { return (CE_HANDLE)1; }
void *HeapAlloc(CE_HANDLE h,uint32_t flags,uint32_t bytes)
{
    ++blocks;
    if (h!=(CE_HANDLE)1 || flags) wrong=1;
    if (bytes==sizeof(narrow)) return narrow;
    if (bytes==sizeof(wide)) return wide;
    wrong=1;
    return 0;
}
int HeapFree(CE_HANDLE h,uint32_t flags,void *p)
{
    if (h!=(CE_HANDLE)1 || flags || p!=(frees?(void*)wide:(void*)narrow)) wrong=1;
    ++frees;
    return 1;
}
void OutputDebugStringW(const CE_WCHAR *s) { if (!s) wrong=1; ++debug; }
static CE_HANDLE begin(void *p) { return revoked ? 0 : p; }
static void end(void *p,CE_HANDLE dc) { if (p!=dc) wrong=1; ++ends; }

int StretchDIBits(CE_HANDLE dc,int dx,int dy,int dw,int dh,int sx,int sy,int sw,int sh,
                  const void *data,const BitmapHeader *info,unsigned mode,uint32_t raster)
{
    ++calls;
    if (dc!=&video || dx || dy || dw!=800 || dh!=480 || sx!=2 || sy!=1 || sw!=6 || sh!=5 ||
        mode || raster!=I30_SRCCOPY || info->width!=8 || info->height!=-8 || info->planes!=1)
        wrong=1;
    if (calls<=2) {
        if (data!=narrow || info->bits!=16 || info->format!=I30_BI_BITFIELDS) wrong=1;
        for (unsigned i=0;i<64;i++) {
            u32 p=ref[i];
            if (narrow[i]!=(((p>>8)&0xf800)|((p>>5)&0x7e0)|((p>>3)&0x1f))) wrong=1;
        }
        return calls==1 ? 5 : 0;
    }
    if (data!=wide || info->bits!=32 || info->format) wrong=1;
    for (unsigned i=0;i<64;i++) if (wide[i]!=ref[i]) wrong=1;
    return 5;
}

int exercise(void)
{
    const I30VideoTarget target={&video,begin,end};
    const I30VideoGeometry g={8,8,2,1,6,5};
    for (unsigned n=0;n<4;n++) {
        for (unsigned i=0;i<sizeof(source);i++) source[i]=(unsigned char)(i*91+n*19);
        h264bsdConvertToBGRA(8,8,source,ref);
        narrow[64]=0x6b4d;
        revoked=n==3;
        int result=paint_i420(&video,&target,&g,source);
        if (result!=(int)!revoked || wrong || calls!=ends || narrow[64]!=0x6b4d) return 1;
        if (!n && (blocks!=1 || calls!=1 || frees || debug || video.rgb565_rejected)) return 2;
        if (n && (!video.rgb565_rejected || video.frame565 || video.bgra_frame!=wide ||
                  blocks!=2 || frees!=1 || debug!=1 || calls!=(n==1?3:4))) return 3;
    }
    free(video.bgra_frame);
    return wrong || frees!=2;
}
