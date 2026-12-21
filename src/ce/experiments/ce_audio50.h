#ifndef OASIS_AUDIO50_H
#define OASIS_AUDIO50_H
#ifdef OASIS_AUDIO50
#if !defined(OASIS_DEV49) || !defined(I30_SHARED_AUDIO) || (OASIS_AUDIO50 != 0 && OASIS_AUDIO50 != 1 && OASIS_AUDIO50 != 2 && OASIS_AUDIO50 != 4)
#error Unsupported PC audio experiment
#endif
#define O50_MEDIA_CODEC OASIS_AUDIO50
void o50(unsigned type, unsigned channel, unsigned value, unsigned length);
#else
#define O50_MEDIA_CODEC 1
#endif
#endif
