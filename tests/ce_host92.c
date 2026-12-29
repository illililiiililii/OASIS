/* Emulator fixture only. Synchronous I420 service for a private FF10 PC guest.
 * LocalAlloc owns BOTH ranges. No physical I/O, DSP, USB or clock setting. */
#if !defined(OASIS_PC_HOST92) || defined(I30_DEVICE_BUILD)
#error isolated desktop experiment only
#endif
#include <stdint.h>

extern void *LocalAlloc(unsigned flags, unsigned bytes);
extern void *LocalFree(void *);
extern void GetSystemTimeAsFileTime(uint32_t *);

enum { INPUT = 524288, OUTPUT = 576000, ABI = 0x3253414f };
enum { OPEN = 1, FRAME, CLOSE };
typedef struct {
    uint32_t abi, op, sequence, input, length, output, capacity, result;
} Request;

static uint8_t *arena;
static uint32_t sequence;
static uint32_t opened_at[2];
static volatile Request mailbox;
#ifdef OASIS_PC_COLOR92
/* Separate mailbox. A GDI worker may run between two decoder instructions. */
static volatile Request color_job;
#endif

/* The PC model watches the entry to this function and completes the
 * request before returning. Without a model the caller sees a failure. */
__attribute__((noinline,noclone,used))
static uint32_t service92(volatile Request *r)
{
    __asm__ volatile ("" : : "r"(r) : "memory");
    return r->result;
}

static int request(uint32_t op, uint32_t size)
{
    mailbox.abi = ABI;
    mailbox.op = op;
    mailbox.sequence = sequence;
    mailbox.input = (uintptr_t)arena;
    mailbox.length = size;
    mailbox.output = (uintptr_t)(arena + INPUT);
    mailbox.capacity = OUTPUT;
    mailbox.result = 0;
    return service92(&mailbox) == ABI;
}

int i30_ce_entry(void *module, unsigned reason, void *reserved)
{
    (void)module;
    (void)reserved;
    if (!reason && arena) {
        LocalFree(arena);
        arena = 0;
    }
    return 1;
}

int decoder_open(void)
{
    if (arena) return -1;
    arena = LocalAlloc(0, INPUT + OUTPUT);
    if (!arena) return -2;
    /* Resolve demand pages in the guest before passing them to the PC. */
    for (unsigned i=0; i<INPUT+OUTPUT; i+=4096)
        ((volatile uint8_t *)arena)[i] = 0;
    ((volatile uint8_t *)arena)[INPUT+OUTPUT-1] = 0;
    GetSystemTimeAsFileTime(opened_at);
    sequence = 0;
    if (request(OPEN, 0)) return 0;
    LocalFree(arena);
    arena = 0;
    return -3;
}

int decoder_step(const uint8_t *au, int length, uint32_t *planes)
{
    if (!arena || !au || !planes || length < 1 || length > INPUT || sequence == UINT32_MAX)
        return -1;
    for (int i=0; i<length; ++i)
        arena[i] = au[i];
    ++sequence;
    if (!request(FRAME, (uint32_t)length)) return -2;
    planes[0] = 800;
    planes[1] = 480;
    planes[2] = (uintptr_t)arena + INPUT;
    planes[3] = planes[2] + 384000;
    planes[4] = planes[3] + 96000;
    planes[5] = 800;
    planes[6] = planes[7] = 400;
    return 0;
}

int decoder_pack(uint8_t *dst, unsigned capacity, unsigned pitch)
{
#ifdef OASIS_PC_UY92
    const uintptr_t d=(uintptr_t)dst, a=(uintptr_t)arena;
    if (!arena || !dst || capacity!=768000 || pitch!=1600 || !sequence || (d&3) ||
        d>UINT32_MAX-capacity || (d<a+INPUT+OUTPUT && a<d+capacity))
        return 0;
    /* Private staging only. Take any demand faults on the CE thread. */
    volatile uint8_t *pages=dst;
    for (unsigned i=0; i<capacity; i+=4096)
        pages[i]=pages[i];
    pages[capacity-1]=pages[capacity-1];
    color_job.abi = ABI;
    color_job.op = 5;
    color_job.sequence = sequence;
    color_job.input = (uintptr_t)arena + INPUT;
    color_job.length = OUTPUT;
    color_job.output = (uintptr_t)dst;
    color_job.capacity = capacity;
    color_job.result = 0;
    return service92(&color_job) == ABI;
#elif defined(OASIS_PC_COLOR92)
    if (!arena || !dst || capacity || !pitch || (((uintptr_t)dst | pitch) & 3))
        return 0;
    color_job.abi = ABI;
    color_job.op = 4;
    color_job.sequence = 0;
    color_job.input = pitch; /* I420 owned by the painting worker. */
    color_job.length = OUTPUT;
    color_job.output = (uintptr_t)dst;
    color_job.capacity = 800 * 480 * 4;
    color_job.result = 0;
    return service92(&color_job) == ABI;
#else
    (void)dst; (void)capacity; (void)pitch;
    return 0;  /* This isolated target has no packed publisher. */
#endif
}

unsigned heap_used(void)
{
    return arena ? INPUT + OUTPUT : 0;
}

unsigned decoder_close(void)
{
    if (!arena) return 0;
    int clean = request(CLOSE, 0);
    if (LocalFree(arena)) return 1;
    arena = 0;
    return clean ? 0 : 1;
}
