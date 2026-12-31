/* The session already owns the monitor event. Hide observations during
 * synchronous WaveOut open/prepare and expose the result only after the
 * lease has been published. Never grant focus or retry a device open here. */
#if !defined(OASIS_OBSERVE_WAVE170) || !defined(OASIS_LEASE78)
#error Requires an owned monitor and ordered retirement
#endif
static void acquire_route(Projection *v, int guide)
{
    if (v->monitor77 && !EventModify(v->monitor77, 2U))
        retire_monitor77(v);
#ifdef OASIS_PC_RESERVE205
    v->audio_output = guide ? i30_playback_acquire_guide() : i30_playback_acquire();
#else
    (void)guide;
    v->audio_output = i30_playback_acquire();
#endif
    wave_lease77(v);
    if (v->monitor77 && !SetEvent(v->monitor77)) {
        retire_monitor77(v);
        clear61(&v->wave77);
    }
}
