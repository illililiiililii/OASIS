/* Single-owner ARM benchmark. Optional PE adapter is for Unicorn only. */
#include <stdint.h>
#include <stdlib.h>
#include <malloc.h>
#include "libavcodec/avcodec.h"
#include "libavutil/cpu.h"
#include "libavutil/log.h"

static AVCodecContext *decoder;
static AVFrame *frame;
static AVPacket *packet;
#ifdef I30_CE_PE_BENCH
#include "ce_ffmpeg_heap.h"
#else
static uintptr_t brk_top = 0x1000000;
void *_sbrk(ptrdiff_t bytes) {
    uintptr_t before = brk_top;
    if (bytes > (ptrdiff_t)(0x2800000 - before) || bytes < -(ptrdiff_t)(before - 0x1000000))
        return (void *)-1;
    brk_top += bytes;
    return (void *)before;
}

#endif

unsigned heap_used(void) { return mallinfo().uordblks; }

int decoder_close(void) {
    av_frame_free(&frame);
    av_packet_free(&packet);
    avcodec_free_context(&decoder);
    return heap_used();
}

int decoder_open(void) {
    av_log_set_level(AV_LOG_QUIET);
    if (!(av_get_cpu_flags() & AV_CPU_FLAG_NEON)) return -1;
    const AVCodec *codec = avcodec_find_decoder(AV_CODEC_ID_H264);
    if (!codec) return -2;
    decoder = avcodec_alloc_context3(codec);
    packet = av_packet_alloc();
    frame = av_frame_alloc();
    if (!decoder || !packet || !frame) return -3;
    decoder->thread_count = 1;
#ifdef I30_CE_PE_BENCH
    /* Never acknowledge a concealed reference picture in this experiment. */
    decoder->err_recognition |= AV_EF_EXPLODE;
#endif
    return avcodec_open2(decoder, codec, NULL);
}

/* Read-only padded input resides in the caller until send returns. Output
 * stays in decoder storage until the next call. Return planes and pitches. */
int decoder_step(uint8_t *input, int size, uint32_t *planes) {
    if (!frame || !packet || !decoder) return -1;
    av_frame_unref(frame);
    if (!input || !planes || size < 1 || size > 512*1024) return -1;
    packet->data = input;
    packet->size = size;
    int result = avcodec_send_packet(decoder, packet);
    packet->data = NULL;
    packet->size = 0;
    if (result < 0) return result;
    result = avcodec_receive_frame(decoder, frame);
    if (result < 0) return result;
#ifdef I30_CE_PE_BENCH
    if ((frame->flags & AV_FRAME_FLAG_CORRUPT) || frame->decode_error_flags) return -3;
#endif
    if (frame->format != AV_PIX_FMT_YUV420P) return -2;
    planes[0] = frame->width;
    planes[1] = frame->height;
    for (int i = 0; i < 3; ++i) {
        planes[2+i] = (uintptr_t)frame->data[i];
        planes[5+i] = frame->linesize[i];
    }
    return 0;
}
#include "../src/ce/experiments/ce_uyvy_planes.h"
int decoder_pack(uint8_t *dst, size_t capacity, size_t pitch) {
    if (!frame || frame->format != AV_PIX_FMT_YUV420P) return 0;
    const uint8_t *planes[3] = {frame->data[0], frame->data[1], frame->data[2]};
    return i30_pack_planes(planes, frame->linesize, frame->width, frame->height, dst, capacity, pitch);
}
