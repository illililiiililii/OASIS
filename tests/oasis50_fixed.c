/* Single-owner ARM soft-float test decoder. No file/device I/O. */
#include <stdint.h>
#include <malloc.h>
#include "libavcodec/codec_internal.h"
#include "libavcodec/avcodec.h"
#include "libavutil/log.h"
#include "libavutil/mem.h"
#include "ce_aac50.h"

extern const FFCodec ff_aac_fixed_decoder;
static AVCodecContext *ctx;
static AVFrame *frame;
static AVPacket *pkt;
_Static_assert(sizeof(int) == 4 && sizeof(long) == 4, "ARM ILP32 only");
#ifdef I30_AAC50_DLL
#include "ce_ffmpeg_heap48.h"
#else
static uintptr_t top = 0x1000000;

void *_sbrk(ptrdiff_t n) {
    uintptr_t old = top;
    if (n > (ptrdiff_t)(0x1400000 - top) || n < -(ptrdiff_t)(top - 0x1000000))
        return (void *)-1;
    top += n;
    return (void *)old;
}
#endif
unsigned used50(void) { return mallinfo().uordblks; }

unsigned stop50(void) {
    av_packet_free(&pkt);
    av_frame_free(&frame);
    avcodec_free_context(&ctx);
    return used50();
}
int start50(const unsigned char *asc, unsigned n) {
    if (ctx || !o50_asc(asc,n)) return -1;
    av_log_set_level(AV_LOG_QUIET);
    ctx = avcodec_alloc_context3(&ff_aac_fixed_decoder.p);
    frame = av_frame_alloc();
    pkt = av_packet_alloc();
    if (!ctx || !frame || !pkt) goto fail;
    ctx->thread_count = 1;
    ctx->err_recognition = AV_EF_EXPLODE;
    ctx->extradata = av_mallocz(2 + AV_INPUT_BUFFER_PADDING_SIZE);
    if (!ctx->extradata) goto fail;
    memcpy(ctx->extradata, asc, 2);
    ctx->extradata_size = 2;
    if (avcodec_open2(ctx, &ff_aac_fixed_decoder.p, NULL) < 0 ||
        av_new_packet(pkt, 1536) < 0) goto fail;
    return 0;
fail:
    stop50();
    return -2;
}
int step50(const unsigned char *p, unsigned n, unsigned adts, int16_t *out) {
    if (!ctx || !n || !out) return -1;
    if (adts) {
        if (o50_adts(p,n) != 1) return -2;
        unsigned skip = p[1] & 1 ? 7 : 9;
        p += skip;
        n -= skip;
    }
    if (n > 1536 || !av_buffer_is_writable(pkt->buf)) return -3;
    memcpy(pkt->data,p,n);
    memset(pkt->data+n,0,AV_INPUT_BUFFER_PADDING_SIZE);
    pkt->size = n;
    if (avcodec_send_packet(ctx,pkt) < 0 ||
        avcodec_receive_frame(ctx,frame) < 0) return -4;
    if (frame->format != AV_SAMPLE_FMT_S32P || frame->nb_samples != 1024 ||
        frame->sample_rate != 48000 || frame->ch_layout.nb_channels != 2 ||
        frame->decode_error_flags || (frame->flags & AV_FRAME_FLAG_CORRUPT)) return -5;
    const int32_t *l = (const int32_t *)frame->data[0], *r = (const int32_t *)frame->data[1];
#ifdef OASIS_PACK79
    /* step50 accepts halfword-aligned output. Only combine stores on word-aligned
       buffers. ARM CE is little endian. No extra PCM allocation or rounding. */
    if (!((uintptr_t)out & 3)) {
        uint32_t *dst = __builtin_assume_aligned(out,4);
        for (int i = 0; i < 1024; i += 4) {
            for (int j = i; j < i+4; j++) {
                uint32_t lr = ((uint32_t)l[j] >> 16) | ((uint32_t)r[j] & 0xffff0000u);
                __builtin_memcpy(dst+j,&lr,4);
            }
        }
    } else
#endif
    for (int i = 0; i < 1024; i++) {
        out[i*2] = l[i] >> 16;
        out[i*2+1] = r[i] >> 16;
    }
    av_frame_unref(frame);
    return 4096;
}
