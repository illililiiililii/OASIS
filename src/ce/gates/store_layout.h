/* Shared .061 CE 6 storage ABI. Uses H, W, U and Q from the caller. */
typedef struct { U size,attr,flags,block; W store[32],part[32]; } Volume;
typedef struct {
    U size; W dev[8],name[32]; U cls,type,sdi_size; W profile[32];
    U sdi_class,sdi_type,sdi_flags,flags; Q sectors; U sector_bytes;
    Q unallocated,biggest; U dates[4],attributes,parts,mounts;
} Store;
typedef struct { U length,load,ram,free,page,free_page,virt,free_virt; } Memory;
_Static_assert(sizeof(Volume)==144 && sizeof(Store)==240 && offsetof(Store,sector_bytes)==184,"CE6 StoreMgr ABI");
extern int CeGetVolumeInfoW(const W*,U,Volume*);
extern H FindFirstStore(Store*);
extern int FindNextStore(H,Store*);
extern int FindCloseStore(H);
