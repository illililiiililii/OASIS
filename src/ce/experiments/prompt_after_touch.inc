/* Private ARM trial at the end of poll_projection, after stock focus.
 * A slow window transaction can cost a complete audio period. Give only
 * an already-refused, isolated guide a chance to run the regular pump
 * once, before returning to the USB wait. Never renew a deadline. */
#if !defined(OASIS_PC_RESERVE205) || !defined(OASIS_PC_IDLE191)
#error Matched isolated receiver required
#endif
if (!video->external91 || !video->busy_deadline || !video->input_bound)
    return poll_touch(video);
const uint32_t touch_start=GetTickCount();
if (!poll_touch(video)) return 0;
const uint32_t touch_end=GetTickCount();
if (touch_end-touch_start<SHARED_AUDIO_PERIOD_MS ||
    !video->busy_deadline || !video->audio_focused || !video->audio_output ||
    !video->shared_audio || video->guidance_state!=STREAMING ||
    video->audio_state==STREAMING || video->close_pending || video->goodbye_sent ||
    video->output_preempted || !video->window || video->granted_focus!=PROJECTED ||
    video->shared_audio_time+(uint32_t)(touch_end-video->shared_audio_tick)>=video->busy_deadline)
    return 1;
if (!yield_preempted_audio(video)) return 0;
if (!video->audio_focused || !video->audio_output || !video->busy_deadline ||
    i30_projection_surface()!=video->window) return 1;
return pump_shared_audio(video);
