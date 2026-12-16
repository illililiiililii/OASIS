/* Observe committed stores in the PC C64x+ interpreter. No OEM code. */
#include "c6x.h"
#include <string.h>

typedef struct {
    uint32_t dest, size, bad, first_pc, last_pc, stores;
    uint8_t *written;
} footprint;

void c6x_surface_write(c6x_core *c, void *opaque, uint32_t addr, uint32_t val, unsigned n)
{
    footprint *f = (footprint *)opaque;
    (void)val;
    if (addr < f->dest || n > f->size || addr - f->dest > f->size - n) {
        f->bad = 1;
        return;
    }
    if (!f->stores++)
        f->first_pc = c6x_get_exec_pc(c);
    f->last_pc = c6x_get_exec_pc(c);
    memset(f->written + (addr - f->dest), 1, n);
}
