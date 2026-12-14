static void trial_stop(I30Video *video)
{
    if (video->trial == 2) {
        FF->remaining = FF->close();
        FF->owner = 0;
        free(video->au);
        video->au = 0;
    }
    video->trial = 0;
}

static int trial_decode(I30Video *video, const I30VideoTarget *target, uint8_t *data, unsigned n, int replay)
{
    if (video->trial == 1) {
        if (FF->magic != 0x46465438 || FF->owner || !IsProcessorFeaturePresent(I30_PF_ARM_NEON))
            video->trial = 0;
        else {
            video->trial = 2;
            FF->owner = 1;
            video->au = malloc(524288 + 64);
            if (!video->au || FF->open())
                trial_stop(video);
        }
    }
    if (video->trial == 2) {
        unsigned planes[8];
        if (!data || !n || n > 524288)
            return -1;
        __builtin_memcpy(video->au, data, n);
        __builtin_memset(video->au+n, 0, 64);
        FF->input_bytes += n;
        if (FF->step(video->au, n, planes) || planes[0] != 800 || planes[1] != 480) {
            /* Never feed a dependent frame to an empty fallback decoder. */
            trial_stop(video);
            if (video->picture)
                return -1;
        } else {
            unsigned heap = FF->heap();
            if (heap > FF->peak)
                FF->peak = heap;
            FF->decoded++;
            video->picture++;
            if (replay || !target)
                return 0;
            const I30VideoGeometry g = {800,480,0,0,800,480};
#ifdef I30_FF_PLANAR
            if (target->present_yuv) {
                /* Synchronous, single owner. Only copied pixel bytes cross WM_COPYDATA. */
                FF->planes = planes;
                int shown = target->present_yuv(target->context, &g, 0);
                FF->planes = 0;
                if (shown)
                    return shown > 0;
            }
#else
            if (target->present_uyvy) {
                int shown = target->present_uyvy(target->context, &g, 0);
                if (shown)
                    return shown > 0;
            }
#endif
            /* No provider: restore I420 for the existing visibility-checked GDI path. */
            if (video->dsp_i420_bytes < 576000) {
                uint8_t *p = malloc(576000);
                if (!p)
                    return -1;
                free(video->dsp_i420);
                video->dsp_i420 = p;
                video->dsp_i420_bytes = 576000;
            }
            uint8_t *p = video->dsp_i420;
            for (unsigned i=0; i<3; ++i) {
                unsigned w = i ? 400 : 800, h = i ? 240 : 480;
                if (planes[5+i] < w || planes[5+i] > 4096)
                    return -1;
                for (unsigned y=0; y<h; ++y, p+=w)
                    __builtin_memcpy(p, (void *)(uintptr_t)(planes[2+i]+y*planes[5+i]), w);
            }
            I30VideoTarget fallback = *target;
            fallback.present_yuv = 0;
            return account_picture(video, &fallback, paint_i420(video, &fallback, &g, video->dsp_i420), 0);
        }
    }
    return decode_software(video, target, data, n, replay);
}
