/* Private same-thread protocol between the map and its own projection window.
 * No external pointer, handle transfer, input forwarding or USB command. */
#ifndef OASIS_ROUTE62_H
#define OASIS_ROUTE62_H
enum { O62_MESSAGE = 0x84a2, O62_QUERY = 1, O62_KEY = 2, O62_RESUME = 3,
       O62_PARKED = 62, O62_HANDLED = 63 };
static inline int route62_action(unsigned op, int parked, int visible, int live,
                                 int safe, int ready, int busy)
{
    if (!live || !safe) return 0;
    if (op==O62_QUERY) return parked && !visible ? O62_PARKED : 0;
    if (op==O62_RESUME) return parked && !visible ? O62_RESUME : 0;
    if (op!=O62_KEY || (!parked && !visible)) return 0;
    if (busy) return O62_HANDLED;
    if (parked) return visible ? 0 : O62_RESUME;
    return ready ? O62_KEY : 0;
}
#endif
