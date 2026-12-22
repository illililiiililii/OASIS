#ifndef I30_CE_AA_PROJECTION_H
#define I30_CE_AA_PROJECTION_H

#include "ce_minimal.h"
#include "aa_wire.h"

#define I30_PROJECTION_WINDOW_TITLE L"Android Auto · i30"
#define I30_PROJECTION_VIDEO_CHANNEL 3U
#define I30_PROJECTION_INPUT_CHANNEL 1U
#define I30_PROJECTION_SENSOR_CHANNEL 2U
#define I30_PROJECTION_NIGHT_MODE 10U
#define I30_PROJECTION_AUDIO_CHANNEL 4U
#define I30_PROJECTION_MIC_CHANNEL 5U
#ifdef I30_GUIDANCE_TRIAL
#if defined(I30_DEVICE_BUILD) || !defined(I30_VIRTUAL_LCD_BENCH) || !defined(I30_CE_WAVE_NATIVE)
#error Guidance trial requires isolated virtual LCD and PCM playback
#endif
#define I30_SHARED_AUDIO 1
#endif
#ifdef I30_USB_GUIDANCE
#if !defined(I30_DEVICE_BUILD) || !defined(I30_CE_WAVE_NATIVE) || defined(I30_VIRTUAL_LCD_BENCH)
#error USB guidance requires the native device audio build
#endif
#define I30_SHARED_AUDIO 1
#endif
#ifdef I30_SHARED_AUDIO
#define I30_PROJECTION_GUIDANCE_CHANNEL 6U
#endif

/* Video storage stays LocalAlloc-based. Both CODEC (+2) and DATA (+10)
 * then begin on an eight-byte boundary, with decoder padding outside the
 * protocol capacity. Keep the bench-only exchange option separate. */
#ifdef OASIS_DEV48
enum { I30_AU_HEAD = 6, I30_AU_TAIL = 64 };
#else
enum { I30_AU_HEAD = 0, I30_AU_TAIL = 0 };
#endif

typedef struct I30SecureChannel {
    void *context;
    int (*send)(void *context, unsigned channel, unsigned flags, const uint8_t *data, unsigned size);
    /* The receiver owns the returned message until the next receive. */
    int (*receive)(void *context, unsigned *channel, unsigned *flags, uint8_t **message,
                   I30ReadPoll poll, void *poll_context);
    void (*presented)(void *context);
#if defined(I30_WORKER_EXCHANGE) || defined(OASIS_DEV48)
    /* On success the owner swaps complete LocalAlloc buffers and capacities. */
    int (*exchange)(void *context, uint8_t *message, unsigned length,
                    uint8_t **spare, unsigned *capacity);
#endif
#ifdef OASIS_DEV48
    /* One write slot per audio channel, only during this projection. */
    uint8_t **audio_slots;
#endif
} I30SecureChannel;
struct I30FieldDiag;

/* Returns a verified projection target while the stock display permits drawing. */
CE_HANDLE i30_projection_surface(void);
/* Service discovery can bind the native window during a temporary stock overlay. */
CE_HANDLE i30_projection_target(void);
#ifdef OASIS_COMPACT54
void i30_projection_end_discovery(void);
#endif
int i30_projection_has_input(CE_HANDLE window);
int i30_projection_video(const I30SecureChannel *transport, CE_HANDLE window, int input,
                         int playback, int microphone, int usb_audio, int stock_focus, struct I30FieldDiag *diag);

#endif
