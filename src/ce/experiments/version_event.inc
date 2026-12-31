                /* Opening the navigation listener may block after the final
                 * version transfer. Never notify a late listener or start a
                 * new budget after losing the original attachment. The
                 * progress event stays optional when there is no listener. */
                CE_HANDLE notice = session_event(I30_AA_VERSION);
                int current = transfer_allowed(link);
                if (notice) {
                    if (current)
                        SetEvent(notice);
                    CloseHandle(notice);
                }
                if (!current || !transfer_allowed(link)) {
                    report_deadline(link, USB_TRANSFER_BULK_IN);
                    success = 0;
                    goto close_output;
                }
                uint32_t handoff = GetTickCount();
                if (handoff - link->start >= link->timeout) {
                    report_deadline(link, USB_TRANSFER_BULK_IN);
                    success = 0;
                    goto close_output;
                }
                link->start = handoff;
