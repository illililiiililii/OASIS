    if (code == 53) {
        /* START may detach the phone inside vendor_transfer. Announce it
         * before submission, but never leave a live listener waiting for
         * re-enumeration if the original deadline expires before START. */
        CE_HANDLE notice = session_event(I30_AA_SWITCH);
        int active = transfer_allowed(link);
        if (notice) {
            if (active)
                SetEvent(notice);
            CloseHandle(notice);
        }
        if (!active || !transfer_allowed(link)) {
            if (running(link->stop))
                (void)signal_status_while_running(I30_AA_FAILURE, link->stop);
            return 0;
        }
    } else if (!transfer_allowed(link))
        return 0;
