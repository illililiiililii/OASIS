/* Virtual PC-only producer of the same private synchronous UYVY packet.
 * No locked DD addresses are ever visible to the codec. */
#if !defined(OASIS_PC_SW88) || defined(I30_DEVICE_BUILD) || !defined(I30_VID1_STREAM23)
#error PC SW-only color model
#endif
extern int ff10_uy92(I30Video *decoder, uint8_t *dst);
static int present_uyvy(void *,const I30VideoGeometry *,const uint8_t *);

static int packed92(Projection *v,const I30VideoGeometry *g,const uint8_t *pixels)
{
#ifdef OASIS_PACK106
    /* Worker frames already attempted the pack inside the decoder lease.
       A direct synchronous fallback still has its own active FF10 callback. */
    if (pixels) return 0;
#endif
    if (!g || g->width!=800 || g->height!=480 || g->coded_w!=800 || g->coded_h!=480 ||
        g->left || g->top || v->ddraw_disabled)
        return 0;
    if (!v->window || v->granted_focus==NATIVE || v->window!=i30_projection_surface())
        return -1;
    if (!v->ddraw_frame) {
        const uint32_t attr=GetFileAttributesW(I30_DDRAW_PROVIDER_PATH);
        if (attr==UINT32_MAX || (attr&0x10U)) return 0;
    }
    /* Accept only FF10's active callback or the one frame just returned
     * from the worker. No other video may use the codec's current picture. */
#ifdef OASIS_PLANE89
    if (pixels && (g!=v->worker.snapshot || v->worker.pending || v->worker.format!=2 ||
                   pixels!=(const uint8_t *)(g+1)))
        return 0;
#else
    if (pixels) return 0;
#endif
    const unsigned bytes=sizeof(*g)+768000U;
    if (v->ddraw_capacity<bytes) {
        uint8_t *mem=LocalAlloc(0,bytes);
        if (!mem) return 0;
        free_ddraw_frame(v);
        v->ddraw_frame=mem;
        v->ddraw_capacity=bytes;
    }
    I30VideoGeometry *packet=(I30VideoGeometry *)v->ddraw_frame;
    if (!packet || !ff10_uy92(v->decoder,(uint8_t *)(packet+1)))
        return 0;
    *packet=*g;
    return present_uyvy(v,packet,(const uint8_t *)(packet+1));
}
