/* .061 VID_DECODE request and reply. No hardware access. Caller supplies
 * the exclusive handle's initialized slot, not a global guessed slot. */
#ifndef OASIS_VID061_H
#define OASIS_VID061_H
#include <stddef.h>
#include <stdint.h>
typedef struct {
    uint32_t codec, status, width, height, reserved10;
    uint32_t surface_width, surface_height, pitch;
    uint32_t input_va, input_pa, input_size, output_va, output_pa;
    uint32_t reserved34[16];
    uint32_t slot, csc[3], reserved84[66], other_slot, reserved190[39];
} OASISVid061;
_Static_assert(sizeof(OASISVid061)==0x22c,".061 video request");
_Static_assert(offsetof(OASISVid061,slot)==0x74,".061 slot");
_Static_assert(offsetof(OASISVid061,other_slot)==0x18c,".061 secondary slot");
_Static_assert(offsetof(OASISVid061,reserved34)==0x34,".061 metadata");
#endif
