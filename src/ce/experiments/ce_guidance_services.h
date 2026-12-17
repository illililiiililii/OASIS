/* Research-only service descriptors. Never advertise until the corresponding
 * streaming, ownership and focus paths have been independently verified. */
#ifndef I30_CE_GUIDANCE_SERVICES_H
#define I30_CE_GUIDANCE_SERVICES_H
#include <stddef.h>
#include <stdint.h>

/* IDs 1..5 are already assigned in CE. These IDs do not assert phone support. */
#define I30_TRIAL_GUIDANCE_CHANNEL 6U
#define I30_TRIAL_SYSTEM_CHANNEL 7U

/* Pinned aasdk 9bf6adf9: MediaSinkService codec PCM=1, audio_type guidance=1,
 * system=2; AudioConfiguration is 16000 Hz / 16 bits / mono. The format is
 * the existing PC guidance configuration. The system stream format is an
 * unverified research assumption; neither descriptor establishes phone support. */
static inline int i30_trial_audio_services(uint8_t *out, size_t capacity)
{
    static const uint8_t services[] = {
        0x0a, 17, 8, I30_TRIAL_GUIDANCE_CHANNEL,
        0x1a, 13, 8, 1, 16, 1, 0x1a, 7, 8, 0x80, 0x7d, 16, 16, 24, 1,
        0x0a, 17, 8, I30_TRIAL_SYSTEM_CHANNEL,
        0x1a, 13, 8, 1, 16, 2, 0x1a, 7, 8, 0x80, 0x7d, 16, 16, 24, 1
    };
    if (!out || capacity < sizeof(services))
        return 0;
    for (size_t i = 0; i < sizeof(services); ++i)
        out[i] = services[i];
    return (int)sizeof(services);
}

/* Only this helper is eligible for the virtual CE discovery path. */
static inline int i30_trial_guidance_service(uint8_t *out, size_t capacity, int playback, int usb_audio)
{
    static const uint8_t service[] = {0x0a, 17, 8, I30_TRIAL_GUIDANCE_CHANNEL,
        0x1a, 13, 8, 1, 16, 1, 0x1a, 7, 8, 0x80, 0x7d, 16, 16, 24, 1};
    if (!playback || !usb_audio) return 0;
    if (!out || capacity < sizeof(service)) return -1;
    for (size_t i = 0; i < sizeof(service); ++i) out[i] = service[i];
    return (int)sizeof(service);
}
#endif
