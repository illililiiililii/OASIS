#ifdef I30_DEVICE_BUILD
#error VID1 experimental code is PC-only. Use the device software adapter.
#endif

#include "ce_dsp_video.h"
#include "../ce_minimal.h"
#include "../ce_aa_field_diag.h"
#include "h264bsd_byte_stream.h"
#include "h264bsd_nal_unit.h"
#include "h264bsd_pic_param_set.h"
#include "h264bsd_seq_param_set.h"
#include "h264bsd_vlc.h"

#include <stddef.h>
#include <stdlib.h>
#include <string.h>

int DeviceIoControl(CE_HANDLE, uint32_t, void *, uint32_t, void *, uint32_t, uint32_t *, void *);
CE_HANDLE CreateEventW(void *, int, int, const CE_WCHAR *);
void SetLastError(uint32_t);

enum {
    VID_ALLOC = 0x220800, VID_FREE = 0x220804, VID_INIT = 0x220808,
    VID_DECODE = 0x22080c, VID_CLEANUP = 0x220810,
    INPUT_CAPACITY = 300 * 1024, HISTORY_CAPACITY = 2 * 1024 * 1024,
    INITIAL_HISTORY_CAPACITY = 64 * 1024,
    CODEC_H264 = 6, ALREADY_EXISTS = 183,
    SPS = 7, PPS = 8, IDR = 5, PARAMETER_CAPACITY = 1024
};

typedef struct VidMemory {
    uint32_t va, pa, bytes;
} VidMemory;

/* .061 GDDTDMB supplies a writable request. The driver writes back both
 * the decoder slot and response fields. Offsets are in DWORDs here. */
typedef struct VidRequest {
    uint32_t codec, status, width, height, reserved10;
    uint32_t surface_width, surface_height, pitch;
    uint32_t input_va, input_pa, input_size, output_va, output_pa;
    uint32_t reserved34[16];
    uint32_t slot, csc[3], reserved84[66], other_slot, reserved190[39];
} VidRequest;

_Static_assert(sizeof(VidMemory) == 12, "VID memory ABI");
_Static_assert(sizeof(VidRequest) == 556, "VID decoder ABI");
_Static_assert(offsetof(VidRequest, other_slot) == 0x18c, "VID separate table slot");
_Static_assert(offsetof(VidRequest, slot) == 0x74, "VID decoder slot");

#ifdef I30_VID1_STREAM23
#if defined(I30_DEVICE_BUILD) || defined(I30_VIDEO_WORKER) || defined(I30_VID1_KNOWN_STREAM) || defined(I30_VID1_SYNTHETIC_TEST)
#error PC-only synchronous stream observer
#endif
enum { PIXELS23 = 800U * 480U * 2U, MAX_AUS23 = 32 };

static int marker23(void)
{
    CE_HANDLE file = CreateFileW(L"\\DiskA\\Application\\NAVI\\VID23.PC", 0x80000000U, 1, 0, 3, 0x80, 0);
    if (!file || file == (CE_HANDLE)(uintptr_t)-1)
        return 0;
    char value[5];
    uint32_t n = 0;
    int ok = ReadFile(file, value, sizeof(value), &n, 0) && n == 4 && !memcmp(value, "PC23", 4);
    return CloseHandle(file) && ok;
}
#endif

struct I30DspVideo {
    CE_HANDLE claim, device;
    VidMemory input, output;
    VidRequest request;
    uint8_t *history;
    unsigned history_size, history_capacity, pending_offset;
    I30VideoGeometry geometry;
    uint8_t sps[PARAMETER_CAPACITY], pps[PARAMETER_CAPACITY];
    unsigned sps_size, pps_size;
    unsigned sps_id, pps_id, pps_sps_id, frame_num_bits;
    int active, software_only, quarantined;
#ifdef I30_VID1_STREAM23
    uint32_t sequence, lengths[MAX_AUS23], count;
    unsigned frame_num, reference, expected_reference, wait_idr, no_replay;
    uint8_t *fixture_snapshot;
#endif
#ifdef I30_VID1_KNOWN_STREAM
    unsigned fixture_index, fixture_stock;
    uint8_t *fixture_snapshot;
#endif
#ifdef I30_FIELD_DIAGNOSTICS
    I30FieldDiag *diag;
#endif
};

#ifdef I30_VID1_KNOWN_STREAM
#ifdef I30_DEVICE_BUILD
#error Known-stream diagnostics are not for deployment
#endif
#ifdef I30_VID1_STOCK_STREAM
#include "oasis_stock_fixture.h"

/* Volatile PC trace. Never log the compressed data or frame pixels. */
static void stock_trace(unsigned stage, uint32_t a, uint32_t b, uint32_t c, uint32_t d)
{
    CE_WCHAR line[] = L"VID21 0 00000000 00000000 00000000 00000000\r\n";
    uint32_t values[] = {a, b, c, d};
    line[6] += stage;
    for (unsigned i = 0; i < 4; ++i)
        for (unsigned j = 0; j < 8; ++j)
            line[8 + 9*i + j] = "0123456789abcdef"[15 & (values[i] >> (28 - 4*j))];
    OutputDebugStringW(line);
}
#ifdef I30_VID1_PHONE_REPLAY
#include "bearssl_hash.h"
#endif

/* AA may deliver codec configuration separately. Match the entire assembled
 * AU before acquiring VID1, then check the mapped bytes before submission. */
static int stock_au(unsigned index, const uint8_t *prefix, unsigned pending,
                    const uint8_t *data, unsigned size)
{
    if (index >= 4 || size > stock_sizes[index] || pending != stock_sizes[index] - size)
        return 0;
#ifdef I30_VID1_PHONE_REPLAY
    br_sha256_context sha;
    uint8_t digest[32];
    br_sha256_init(&sha);
    if (pending)
        br_sha256_update(&sha, prefix, pending);
    br_sha256_update(&sha, data, size);
    br_sha256_out(&sha, digest);
    return !memcmp(digest, stock_sha256[index], sizeof(digest));
#else
    const uint8_t *reference = stock_bytes;
    for (unsigned i = 0; i < index; ++i)
        reference += stock_sizes[i];
    return (!pending || !memcmp(reference, prefix, pending)) &&
           !memcmp(reference + pending, data, size);
#endif
}
#endif
/* Only for the four fixed 800x480 Annex B access units in verify_ce_vid1_matrix.
 * Equality to the previous frame alone is valid for a stationary picture.
 * Compare to an independent per-index reference, never to the preceding pixels.
 * FNV is a test checksum, not authentication or evidence of DMA completion. */
static uint32_t fixture_checksum(const uint8_t *p, unsigned size)
{
    uint32_t h = 2166136261U;
    while (size--)
        h = (h ^ *p++) * 16777619U;
    return h;
}
#endif

static int ioctl_call(I30DspVideo *video, unsigned command, void *buffer, unsigned size, uint32_t *status)
{
    *status = UINT32_MAX;
    /* The stock memory and cleanup wrappers use the BOOL result. The
     * stock INIT/DECODE wrappers consume the four-byte status separately. */
    return DeviceIoControl(video->device, command, buffer, size, status, sizeof(*status), 0, 0);
}

static int release_memory(I30DspVideo *video, VidMemory *memory)
{
    uint32_t status;
    if (!memory->va)
        return 1;
    if (!ioctl_call(video, VID_FREE, memory, sizeof(*memory), &status))
        return 0;
    memory->va = 0;
    return 1;
}

/* Cleanup uses the in-place codec and slot directly (.061 +0xb2cc,
 * +0xb2fc). Never let a reply redirect it or resize a subsequent DMA. */
static int valid_surface(const I30DspVideo *video)
{
    const VidRequest *r = &video->request;
#ifdef I30_VID1_STREAM23
    /* The next submit reuses the in-place request, including the first IDR
     * retry. A driver response must not change the unadjusted CSC fields. */
    if (r->csc[0] || r->csc[1] || r->csc[2])
        return 0;
#endif
    return r->codec == CODEC_H264 && !r->other_slot &&
           r->width == video->geometry.coded_w && r->height == video->geometry.coded_h &&
           r->surface_width == r->width && r->surface_height == r->height &&
           r->pitch == r->width * 2U;
}

#ifdef I30_VID1_STREAM23
/* PC simulator only. A zero sideband is not a physical DMA fence. */
static volatile uint32_t *tokens23(const I30DspVideo *video)
{
    return (volatile uint32_t *)(uintptr_t)(video->output.va + PIXELS23);
}

static int empty23(const volatile uint32_t *tokens, unsigned words)
{
    for (unsigned i = 0; i < words; ++i)
        if (tokens[i])
            return 0;
    return 1;
}

static int matches23(const volatile uint32_t *lease, const uint32_t *expected)
{
    for (unsigned i = 0; i < 8; ++i)
        if (lease[i] != expected[i])
            return 0;
    return 1;
}

/* PC stream23 only. A clean slot before the input copy is not evidence
 * that it stayed clean. Never clear the producer's completion half on
 * request publication. This is a collision check, not a hardware fence. */
static int publish23(volatile uint32_t *tokens, unsigned index, uint32_t sequence,
                     uint32_t input_pa, uint32_t length)
{
    if (!empty23(tokens, 16))
        return 0;
    volatile uint32_t *lease = tokens + index;
    lease[1] = sequence;
    lease[2] = input_pa;
    lease[3] = length;
    if (lease[0] || !empty23(lease + 4, 4))
        return 0;
    lease[0] = 0x244c5345;
    const uint32_t request[8] = {0x244c5345, sequence, input_pa, length, 0, 0, 0, 0};
    return matches23(lease, request) && empty23(tokens + (index ^ 8U), 8);
}

static int retire23(volatile uint32_t *tokens, unsigned index, const uint32_t *expected)
{
    volatile uint32_t *lease = tokens + index;
    /* Re-check both rotating records after copying/scanning the picture.
     * Never erase conflicting evidence or return a partially cleared slot. */
    if (!matches23(lease, expected) || !empty23(tokens + (index ^ 8U), 8))
        return 0;
    for (unsigned i = 8; i > 1; --i)
        lease[i-1] = 0;
    if (!empty23(lease+1, 7) || lease[0] != expected[0])
        return 0;
    lease[0] = 0;
    return empty23(tokens, 16);
}
#endif

static void stop(I30DspVideo *video)
{
    uint32_t status;
    if (video->quarantined)
        return;
    if (video->active) {
#ifdef I30_VID1_STREAM23
        if (video->sequence && !empty23(tokens23(video), 16)) {
            video->quarantined = 1;
            return;
        }
#endif
        /* Match GDDTDMB CloseDSPsession-DecodeVideoCleanup. 0x22081c is
         * encoder cleanup and accesses PM state before checking its slot. */
        /* .061 returns TRUE even for an empty slot. This is only
         * wrapper-level cleanup in the isolated bench, never a DMA fence. */
        const uint32_t slot = video->request.slot;
        if (!ioctl_call(video, VID_CLEANUP, &video->request, sizeof(video->request), &status) ||
            video->request.slot != slot || !valid_surface(video)) {
            video->quarantined = 1;
            return;
        }
#ifdef I30_VID1_STREAM23
        /* CLEANUP can report success despite a racing final completion.
         * Check while we still own the mapping, never after VID_FREE. */
        if (video->sequence && !empty23(tokens23(video), 16)) {
            video->quarantined = 1;
            return;
        }
#endif
        video->active = 0;
    }
    if (video->device) {
        if (!release_memory(video, &video->output) || !release_memory(video, &video->input)) {
            video->quarantined = 1;
            return;
        }
        if (!CloseHandle(video->device)) {
            video->quarantined = 1;
            return;
        }
        video->device = 0;
    }
    if (video->claim) {
        if (!CloseHandle(video->claim)) {
            video->quarantined = 1;
            return;
        }
        video->claim = 0;
    }
}

static int allocate_memory(I30DspVideo *video, VidMemory *memory, unsigned bytes)
{
    uint32_t status;
    memory->bytes = bytes;
    if (!ioctl_call(video, VID_ALLOC, memory, sizeof(*memory), &status)) {
        /* Do not FREE an address returned by a failed allocation. */
        if (memory->va || memory->pa)
            video->quarantined = 1;
        return 0;
    }
    if (!memory->va || !memory->pa || !memory->bytes ||
        memory->bytes - 1U > UINT32_MAX - memory->va ||
        memory->bytes - 1U > UINT32_MAX - memory->pa) {
        video->quarantined = 1;
        return 0;
    }
#ifdef I30_VID1_STREAM23
    /* .061 PC VIDEO pool. Size is the byte count, including the output
     * trailer, not necessarily a page multiple. Both bases must be page
     * aligned. An ambiguous reply cannot be used even to return a VA. */
    if (((memory->va | memory->pa) & 4095U) || memory->bytes < bytes ||
        memory->pa < 0x83600000U || memory->pa >= 0x83c00000U ||
        memory->bytes > 0x83c00000U - memory->pa) {
        video->quarantined = 1;
        return 0;
    }
#endif
    if (memory == &video->output) {
        const VidMemory *in = &video->input;
        /* Check both namespaces before INIT, copying, or freeing either range.
         * A disjoint CPU mapping may still alias the same DMA storage. */
        if ((memory->va >= in->va ? memory->va - in->va < in->bytes : in->va - memory->va < memory->bytes) ||
            (memory->pa >= in->pa ? memory->pa - in->pa < in->bytes : in->pa - memory->pa < memory->bytes)) {
            video->quarantined = 1;
            return 0;
        }
    }
    return memory->bytes >= bytes;
}

static int start(I30DspVideo *video)
{
#ifdef I30_VID1_STREAM23
    if (!marker23())
        return 0;
#endif
    SetLastError(0);
    CE_HANDLE claim = CreateEventW(0, 1, 0, L"i30.GD13MY.VID1.Experimental");
    if (!claim)
        return 0;
    if (GetLastError() == ALREADY_EXISTS) {
        CloseHandle(claim);
        return 0;
    }
    video->claim = claim;
    CE_HANDLE device = CreateFileW(L"VID1:", 0, 0, 0, 3, 0, 0);
    if (!device || device == (CE_HANDLE)(uintptr_t)-1)
        return 0;
    video->device = device;
    const unsigned w = video->geometry.coded_w, h = video->geometry.coded_h;
    unsigned output_bytes = w * h * 2U;
#ifdef I30_VID1_STREAM23
    output_bytes += 4096;
#endif
    if (!allocate_memory(video, &video->input, INPUT_CAPACITY) ||
        !allocate_memory(video, &video->output, output_bytes))
        return 0;

#ifdef I30_VID1_STREAM23
    /* The trailer is private until INIT. Only initialize a new allocation,
     * never reset it in a live session or when retrying the first IDR. */
    for (unsigned i = 0; i < 16; ++i)
        tokens23(video)[i] = 0;
#endif
    VidRequest *request = &video->request;
    request->codec = CODEC_H264;
    request->width = request->surface_width = w;
    request->height = request->surface_height = h;
    request->pitch = w * 2U;
#if defined(I30_VID1_STOCK_STREAM) || defined(I30_VID1_STREAM23)
    /* On .061 the DMB prefixes with zero adjustment force every output
     * to Y=0. Use the verified unadjusted codec request for PC replay. */
    memset(request->csc, 0, sizeof(request->csc));
#else
    /* Preserve the original DMB request for the legacy diagnostic. */
    request->csc[0] = 0x75720000;
    request->csc[1] = 0x15050000;
    request->csc[2] = 0x29020000;
#endif
    uint32_t status;
    if (!ioctl_call(video, VID_INIT, request, sizeof(*request), &status) ||
        status || !request->slot || request->slot > 16U || !valid_surface(video)) {
        /* INIT can have sent commands before the failing return. */
        video->quarantined = 1;
        return 0;
    }
    video->active = 1;
    OutputDebugStringW(L"i30 DSP VID1 decoder initialized.\r\n");
    return 1;
}

static int nal_stream(uint8_t *bytes, unsigned size, strmData_t *data, unsigned kind)
{
    nalUnit_t nal;
    u32 used;
    return !h264bsdExtractNalUnit(bytes, size, data, &used) &&
           !h264bsdDecodeNalUnit(data, &nal) && (unsigned)nal.nalUnitType == kind;
}

static int read_sps(I30DspVideo *video)
{
    uint8_t copy[PARAMETER_CAPACITY];
    memcpy(copy, video->sps, video->sps_size);
    strmData_t data;
    if (!nal_stream(copy, video->sps_size, &data, SPS))
        return 0;
    seqParamSet_t seq = {0};
    const int result = h264bsdDecodeSeqParamSet(&data, &seq);
    free(seq.offsetForRefFrame);
    free(seq.vuiParameters);
    if (result || seq.profileIdc != 66 || seq.levelIdc > 31 || seq.frameCroppingFlag ||
        !seq.picWidthInMbs || seq.picWidthInMbs > I30_VIDEO_WIDTH / 16U ||
        !seq.picHeightInMbs || seq.picHeightInMbs > I30_VIDEO_HEIGHT / 16U)
        return 0;
#ifdef I30_VID1_STREAM23
    if (seq.maxFrameNum < 16 || seq.maxFrameNum > 65536 ||
        seq.numRefFrames > 1 || seq.picWidthInMbs != 50 || seq.picHeightInMbs != 30)
        return 0;
#endif
    const unsigned w = seq.picWidthInMbs * 16U, h = seq.picHeightInMbs * 16U;
    video->geometry = (I30VideoGeometry){w, h, 0, 0, w, h};
    video->sps_id = seq.seqParameterSetId;
    video->frame_num_bits = 0;
    for (unsigned n = seq.maxFrameNum; n > 1U; n >>= 1U)
        ++video->frame_num_bits;
    return 1;
}

static int read_pps(I30DspVideo *video)
{
    uint8_t copy[PARAMETER_CAPACITY];
    memcpy(copy, video->pps, video->pps_size);
    strmData_t data;
    u32 groups;
    if (!nal_stream(copy, video->pps_size, &data, PPS))
        return 0;
    /* Reject FMO before the full parser can allocate any slice-group maps.
     * The IDs and group count alone also accept a truncated PPS. */
    strmData_t prefix = data;
    if (h264bsdDecodeExpGolombUnsigned(&prefix, &video->pps_id) || video->pps_id >= 256U ||
        h264bsdDecodeExpGolombUnsigned(&prefix, &video->pps_sps_id) || video->pps_sps_id >= 32U ||
        h264bsdGetBits(&prefix, 2U) > 1U ||
        h264bsdDecodeExpGolombUnsigned(&prefix, &groups) || groups)
        return 0;
    picParamSet_t pps;
    return !h264bsdDecodePicParamSet(&data, &pps);
}

typedef struct SliceIdentity {
    u32 first_mb, frame, idr;
    unsigned nal_type;
} SliceIdentity;

static int read_slice(const I30DspVideo *video, const uint8_t *bytes, unsigned size,
                      unsigned kind, SliceIdentity *slice)
{
    if (!video->sps_size || !video->pps_size || video->pps_sps_id != video->sps_id)
        return 0;
    uint8_t prefix[32]; /* Start code, NAL header and leading address fields. */
    if (size > sizeof(prefix))
        size = sizeof(prefix);
    memcpy(prefix, bytes, size);
    strmData_t data;
    u32 mode, pps;
    const unsigned mbs = video->geometry.coded_w / 16U * (video->geometry.coded_h / 16U);
    if (!nal_stream(prefix, size, &data, kind) ||
        h264bsdDecodeExpGolombUnsigned(&data, &slice->first_mb) || slice->first_mb >= mbs ||
        h264bsdDecodeExpGolombUnsigned(&data, &mode) || mode > 9U ||
        (mode % 5U != 2U && (kind == IDR || mode % 5U)) ||
        h264bsdDecodeExpGolombUnsigned(&data, &pps) || pps != video->pps_id)
        return 0;
    slice->nal_type = kind;
    slice->frame = h264bsdGetBits(&data, video->frame_num_bits);
    slice->idr = 0;
    return slice->frame != UINT32_MAX && (kind != IDR || !slice->frame) &&
           (kind != IDR || (!h264bsdDecodeExpGolombUnsigned(&data, &slice->idr) && slice->idr <= 65535U));
}

static unsigned find_start(const uint8_t *data, unsigned size, unsigned start)
{
    for (unsigned i = start + 2U; i < size; ++i) {
        if (!data[i - 2U] && !data[i - 1U] && data[i] == 1U)
            return i - 2U;
    }
    return size;
}

static int record_parameter(uint8_t *saved, unsigned *saved_size, const uint8_t *nal, unsigned length)
{
    while (length > 4U && !nal[length - 1U])
        --length; /* Exclude Annex B trailing zero bytes. */
    if (length > PARAMETER_CAPACITY)
        return 0;
    if (*saved_size)
        return *saved_size == length && !memcmp(saved, nal, length);
    memcpy(saved, nal, length);
    *saved_size = length;
    return 1;
}

static int inspect_packet(I30DspVideo *video, const uint8_t *data, unsigned size, unsigned *kinds)
{
    unsigned offset = find_start(data, size, 0);
    if (offset > 1U || size - offset < 4U || (offset && data[0]))
        return 0;
    SliceIdentity previous = {0};
    for (; offset < size;) {
        if (size - offset < 4U || (data[offset + 3U] & 0x80U))
            return 0;
        const unsigned type = data[offset + 3U] & 31U;
        const unsigned next = find_start(data, size, offset + 3U);
#ifdef I30_VID1_STREAM23
        /* Replacement sets are only legal after leaving VID1. Never let a
         * cached PPS silently bind to an updated SPS, even with the same ID. */
        if (video->software_only && video->no_replay && (type == SPS || type == PPS)) {
            if (previous.nal_type || (*kinds & (1U << type)))
                return 0;
            if (type == SPS && video->sps_size &&
                !record_parameter(video->sps, &video->sps_size, data + offset, next - offset))
                video->sps_size = video->pps_size = 0;
            if (type == PPS)
                video->pps_size = 0;
        }
#endif
        *kinds |= 1U << type;
        if (type == SPS) {
            const int cached = video->sps_size != 0;
            if (!record_parameter(video->sps, &video->sps_size, data + offset, next - offset) ||
                (!cached && !read_sps(video)))
                return 0;
        } else if (type == PPS) {
            const int cached = video->pps_size != 0;
            if (!record_parameter(video->pps, &video->pps_size, data + offset, next - offset) ||
                (!cached && !read_pps(video)))
                return 0;
        } else if (type == 1U || type == IDR) {
            SliceIdentity current;
            if (!read_slice(video, data + offset, next - offset, type, &current))
                return 0;
            if (previous.nal_type ? (current.nal_type != previous.nal_type || current.frame != previous.frame ||
                                     current.idr != previous.idr || current.first_mb <= previous.first_mb) :
                                    current.first_mb != 0)
                return 0;
#ifdef I30_VID1_STREAM23
            const unsigned reference = (data[offset + 3U] & 0x60U) != 0;
            if ((type == IDR && !reference) || (previous.nal_type && video->reference != reference))
                return 0;
            video->reference = reference;
            video->frame_num = current.frame;
#endif
            previous = current;
        } else if (!type || (type >= 2U && type <= 4U) || type >= 13U) {
            return 0;
        }
        offset = next;
    }
    return 1;
}

static int reserve_history(I30DspVideo *video, unsigned required)
{
    if (required <= video->history_capacity)
        return 1;
    unsigned capacity = video->history_capacity ? video->history_capacity : INITIAL_HISTORY_CAPACITY;
    while (capacity < required)
        capacity *= 2U;
    uint8_t *history = malloc(capacity);
    if (!history)
        return 0;
    if (video->history_size)
        memcpy(history, video->history, video->history_size);
    free(video->history);
    video->history = history;
    video->history_capacity = capacity;
    return 1;
}

#ifdef I30_VID1_STREAM23
/* Long-running phones may send a single IDR followed by unbounded P frames.
 * After discarding the replay window, never feed orphaned P frames to FF10.
 * Only restart on a complete IDR with this session's validated parameters. */
static int resume_software(I30DspVideo *video, void *context, I30DspSoftwareDecode software,
                           uint8_t *bytes, unsigned size)
{
    unsigned kinds = 0;
    if (!inspect_packet(video, bytes, size, &kinds)) {
        /* Parsing can fail after caching a partial parameter set. */
        video->sps_size = video->pps_size = 0;
        return -1;
    }
    if (!(kinds & (1U << IDR)))
        return 0;
    const unsigned headers = (1U << SPS) | (1U << PPS);
    const unsigned prefix = (kinds & headers) == headers ? 0 : video->sps_size + video->pps_size;
    if (size > 524288U - prefix || !reserve_history(video, prefix + size))
        return -1;
    if (prefix) {
        memcpy(video->history, video->sps, video->sps_size);
        memcpy(video->history + video->sps_size, video->pps, video->pps_size);
    }
    memcpy(video->history + prefix, bytes, size);
    int result = software(context, video->history, prefix + size, 1);
    /* A decoded IDR while the surface is hidden returns zero. Its reference
     * is still valid. Waiting for another IDR would discard the next GOP. */
    if (result >= 0) {
        video->no_replay = video->wait_idr = 0;
        free(video->history);
        video->history = 0;
        video->history_size = video->history_capacity = video->pending_offset = 0;
    }
    return result;
}
#endif

static int fallback(I30DspVideo *video, void *context, I30DspSoftwareDecode software,
                    uint8_t *bytes, unsigned size, enum I30DspFallback reason)
{
#ifdef I30_FIELD_ACCEL_DETAIL
    const int owned = video->claim || video->device || video->quarantined;
#endif
    stop(video);
#ifdef I30_FIELD_ACCEL_DETAIL
    I30_FIELD_COUNT(video->diag, vid_return_ok, owned && !video->quarantined);
    I30_FIELD_COUNT(video->diag, vid_return_unconfirmed, owned && video->quarantined);
#endif
#ifdef I30_FIELD_DIAGNOSTICS
    i30_field_event(video->diag, "dsp_fallback", reason, video->quarantined);
#else
    (void)reason;
#endif
#ifdef I30_VID1_STREAM23
    OutputDebugStringW(video->quarantined ?
        L"i30 DSP buffers quarantined. Entering software fallback.\r\n" :
        L"i30 DSP Entering software fallback.\r\n");
#else
    OutputDebugStringW(video->quarantined ?
        L"i30 DSP buffers quarantined. Switching to h264bsd.\r\n" :
        L"i30 DSP switching to h264bsd.\r\n");
#endif
    video->software_only = 1;
#if defined(I30_VID1_KNOWN_STREAM) || defined(I30_VID1_STREAM23)
    free(video->fixture_snapshot);
    video->fixture_snapshot = 0;
#endif
#ifdef I30_VID1_STREAM23
    if (video->wait_idr)
        video->no_replay = 1;
    if (video->no_replay)
        return resume_software(video, context, software, bytes, size);
    /* Retire only complete AUs. The tail may contain separate codec config. */
    unsigned pos = 0;
    int replay = 0;
    for (unsigned i = 0; i < video->count; ++i) {
        unsigned length = video->lengths[i];
        if (!length || length > video->pending_offset - pos ||
            software(context, video->history + pos, length, 0) < 0) {
            replay = -1;
            break;
        }
        pos += length;
    }
    if (pos != video->pending_offset)
        replay = -1;
    if (!replay && pos < video->history_size) {
        unsigned tail = video->history_size - pos;
        if (tail > 524288U || size > 524288U - tail || !reserve_history(video, tail + size)) {
            replay = -1;
        } else {
            memmove(video->history, video->history + pos, tail);
            memcpy(video->history + tail, bytes, size);
            replay = software(context, video->history, tail + size, 1);
            size = 0;
        }
    }
#elif defined(I30_VID1_STOCK_STREAM)
    /* The startup IDR already went to software. Feed each later reference
     * separately, without presentation or ACK. FF10 accepts one AU per call. */
    int replay = 0;
    if (video->fixture_stock) {
        unsigned pos = 0;
        for (unsigned i = 1; i < video->fixture_index && pos < video->history_size; ++i) {
            if (i >= 4 || stock_sizes[i] > video->history_size - pos ||
                software(context, video->history + pos, stock_sizes[i], 0) < 0) {
                replay = -1;
                break;
            }
            pos += stock_sizes[i];
        }
        if (pos != video->history_size)
            replay = -1;
    } else if (video->history_size) {
        replay = software(context, video->history, video->history_size, 0);
    }
#else
    const int replay = video->history_size ?
        software(context, video->history, video->history_size, 0) : 0;
#endif
    free(video->history);
    video->history = 0;
    video->history_size = video->history_capacity = 0;
    return replay < 0 || !size ? replay : software(context, bytes, size, 1);
}

I30DspVideo *i30_dsp_video_open(void)
{
    I30DspVideo *video = malloc(sizeof(*video));
    if (video)
        memset(video, 0, sizeof(*video));
    return video;
}

#ifdef I30_FIELD_DIAGNOSTICS
void i30_dsp_video_measure(I30DspVideo *video, I30FieldDiag *diag)
{
    video->diag = diag;
}
#endif

void i30_dsp_video_close(I30DspVideo *video)
{
    if (!video)
        return;
#ifdef I30_FIELD_ACCEL_DETAIL
    const int owned = !video->software_only && (video->claim || video->device || video->quarantined);
#endif
    stop(video);
#ifdef I30_FIELD_ACCEL_DETAIL
    I30_FIELD_COUNT(video->diag, vid_return_ok, owned && !video->quarantined);
    I30_FIELD_COUNT(video->diag, vid_return_unconfirmed, owned && video->quarantined);
#endif
#ifdef I30_FIELD_DIAGNOSTICS
    if (video->quarantined && !video->software_only)
        i30_field_event(video->diag, "dsp_fallback", I30_DSP_CLOSE_QUARANTINED, 1);
#endif
    /* After an ambiguous completion the retained CE handles keep the driver
     * mappings and the named claim alive until the process/target resets. */
    free(video->history);
#if defined(I30_VID1_KNOWN_STREAM) || defined(I30_VID1_STREAM23)
    free(video->fixture_snapshot);
#endif
    free(video);
}

int i30_dsp_video_push(I30DspVideo *video, uint8_t *bytes, unsigned size, void *context,
                       I30DspSoftwareDecode software, I30DspPresentUyvy present)
{
#ifdef I30_VID1_STREAM23
    if (video && video->software_only && video->no_replay)
        return resume_software(video, context, software, bytes, size);
#endif
    if (!video || video->software_only)
        return software(context, bytes, size, 1);

#if defined(I30_VID1_SYNTHETIC_TEST) && defined(I30_DEVICE_BUILD)
#error Synthetic VID replies are not a device completion contract
#endif
#if !defined(I30_VID1_KNOWN_STREAM) && !defined(I30_VID1_SYNTHETIC_TEST) && !defined(I30_VID1_STREAM23)
    /* The OEM reply has no demonstrated per-frame completion or release
     * fence. Do not acquire the shared DMB slot or submit unverified DMA. */
    return fallback(video, context, software, bytes, size, I30_DSP_NO_FENCE);
#endif
    unsigned kinds = 0;
    if (!inspect_packet(video, bytes, size, &kinds)) {
        return fallback(video, context, software, bytes, size, I30_DSP_UNSUPPORTED_PACKET);
    }

    const unsigned headers = (1U << SPS) | (1U << PPS);
    const int keyframe = (kinds & (1U << IDR)) != 0;
    const int picture = keyframe || (kinds & (1U << 1));
    const int can_restart = keyframe && video->sps_size && video->pps_size;
#ifdef I30_VID1_STREAM23
    if (picture && !keyframe && video->active) {
        /* No decoder can recover a missing reference by replaying this GOP.
         * Suppress dependent pictures until an IDR supplies a fresh reference.
         * frame_num is modulo MaxFrameNum. Non-reference pictures need not
         * advance it and are handled by the software parser. */
        if (video->wait_idr || (video->reference && video->frame_num != video->expected_reference)) {
            if (!video->wait_idr)
                OutputDebugStringW(L"VID23 reference gap. Waiting for IDR.\r\n");
            video->wait_idr = 1;
            video->history_size = video->pending_offset;
            return 0;
        }
        if (!video->reference)
            return fallback(video, context, software, bytes, size, I30_DSP_UNSUPPORTED_PACKET);
    }
#endif
    const unsigned restart_size = (kinds & headers) == headers ? 0 : video->sps_size + video->pps_size;
#ifdef I30_VID1_STREAM23
    /* Preserve unsubmitted config. Never truncate a reference chain and
     * replay its suffix. Bound fallback latency as well as CE heap use. */
    if (!can_restart && !video->no_replay && video->count &&
        (video->count >= MAX_AUS23 || size > HISTORY_CAPACITY - video->history_size)) {
        video->no_replay = 1;
        video->count = 0;
        video->history_size -= video->pending_offset;
        memmove(video->history, video->history + video->pending_offset, video->history_size);
        video->pending_offset = 0;
        OutputDebugStringW(L"VID23 recovery waits for IDR.\r\n");
    }
#endif
    const unsigned history_needed = can_restart ? restart_size : video->history_size;
    if (size > HISTORY_CAPACITY - history_needed || !reserve_history(video, history_needed + size))
        return fallback(video, context, software, bytes, size, I30_DSP_HISTORY_LIMIT);
#ifdef I30_VID1_STOCK_STREAM
    /* Only the first AU carries separately deliverable codec configuration. */
    if (!picture && video->fixture_stock)
        return fallback(video, context, software, bytes, size, I30_DSP_UNSUPPORTED_PACKET);
#endif
    if (!picture) {
        memcpy(video->history + video->history_size, bytes, size);
        video->history_size += size;
        return 0;
    }
    const unsigned prefix = video->active ? video->pending_offset : 0;
    const unsigned pending = video->history_size - prefix;
    if (size > INPUT_CAPACITY || pending > INPUT_CAPACITY - size)
        return fallback(video, context, software, bytes, size, I30_DSP_INPUT_LIMIT);
#ifdef I30_VID1_STOCK_STREAM
    if (!stock_au(video->fixture_index, video->history + prefix, pending, bytes, size))
        return fallback(video, context, software, bytes, size, I30_DSP_UNSUPPORTED_PACKET);
#endif
#ifdef I30_VID1_STREAM23
    if (video->sequence == UINT32_MAX || (!can_restart && video->count == MAX_AUS23))
        return fallback(video, context, software, bytes, size, I30_DSP_HISTORY_LIMIT);
    if (!video->fixture_snapshot)
        video->fixture_snapshot = malloc(PIXELS23 + sizeof(video->geometry));
    if (!video->fixture_snapshot)
        return fallback(video, context, software, bytes, size, I30_DSP_DECODE_FAILED);
#endif
    if (!video->active) {
        if (!can_restart)
            return fallback(video, context, software, bytes, size, I30_DSP_NO_RANDOM_ACCESS);
        I30_FIELD_COUNT(video->diag, vid_init_attempts, 1);
        if (!start(video))
            return fallback(video, context, software, bytes, size, I30_DSP_START_FAILED);
        I30_FIELD_COUNT(video->diag, vid_init_ok, 1);
    }

    uint8_t *input = (uint8_t *)(uintptr_t)video->input.va;
#ifdef I30_VID1_STREAM23
    int retry_startup = 0;
submit_au:
    if (!empty23(tokens23(video), 16)) {
        I30_FIELD_COUNT(video->diag, vid_failed, 1);
        video->quarantined = 1;
        return fallback(video, context, software, bytes, size, I30_DSP_DECODE_FAILED);
    }
#endif
    memcpy(input, video->history + prefix, pending);
    memcpy(input + pending, bytes, size);
    VidRequest *request = &video->request;
    request->codec = CODEC_H264;
    request->input_va = video->input.va;
    request->input_pa = 0;
    request->input_size = pending + size;
#ifdef I30_VID1_KNOWN_STREAM
#ifndef I30_VID1_STOCK_STREAM
    static const uint32_t encoded[] = {0x3e93158f, 0x5dfda703, 0xa58f9bd9, 0x2f9df409};
    static const uint32_t uyvy[] = {0x0422bdc5, 0x3bfc86ae, 0x82ceb4bc, 0xadd970ef};
#endif
    if (!video->fixture_snapshot)
        video->fixture_snapshot = malloc(800U * 480U * 2U
#ifdef I30_VID1_STOCK_STREAM
                                         + sizeof(video->geometry)
#endif
        );
    if (!video->fixture_snapshot)
        return fallback(video, context, software, bytes, size, I30_DSP_DECODE_FAILED);
    const unsigned index = video->fixture_index;
    if (index >= 4 || video->geometry.coded_w != 800 || video->geometry.coded_h != 480)
        return fallback(video, context, software, bytes, size, I30_DSP_DECODE_FAILED);
#ifndef I30_VID1_STOCK_STREAM
    if (fixture_checksum(input, request->input_size) != encoded[index])
        return fallback(video, context, software, bytes, size, I30_DSP_DECODE_FAILED);
#else
    if (!stock_au(index, 0, 0, input, request->input_size))
        return fallback(video, context, software, bytes, size, I30_DSP_DECODE_FAILED);
#endif
#endif
    request->output_va = video->output.va;
    request->output_pa = 0;
    request->status = UINT32_MAX;
#ifdef I30_VID1_STREAM23
    /* The sideband belongs exclusively to the PC simulator. The stock
     * driver sees the unchanged 556-byte request and one UYVY surface. */
    const uint32_t sequence = ++video->sequence;
    const unsigned index23 = ((sequence - 1U) & 1U) * 8U;
    volatile uint32_t *lease = tokens23(video) + index23;
    if (!publish23(tokens23(video), index23, sequence, video->input.pa, pending + size)) {
        I30_FIELD_COUNT(video->diag, vid_failed, 1);
        video->quarantined = 1;
        return fallback(video, context, software, bytes, size, I30_DSP_DECODE_FAILED);
    }
#endif
#if defined(I30_VID1_KNOWN_STREAM) || defined(I30_VID1_STREAM23)
    /* ARM +9b7c/+9b84 copy the picture flag and consumed byte count. */
    request->reserved34[1] = request->reserved34[2] = UINT32_MAX;
#endif

    /* Restricted fixtures only. A successful IOCTL alone does not establish
     * that the DSP has written this frame or retired its previous leases. */
    uint32_t status;
#ifdef I30_FIELD_DIAGNOSTICS
    uint32_t started = video->diag ? i30_field_decode_start(video->diag) : 0;
#endif
    I30_FIELD_COUNT(video->diag, vid_requests, 1);
    /* An in-place driver response must not redirect later decode or cleanup. */
    const uint32_t owned_slot = request->slot;
    int completed = ioctl_call(video, VID_DECODE, request, sizeof(*request), &status);
#ifdef I30_FIELD_DIAGNOSTICS
    if (video->diag)
        i30_field_decode_end(video->diag, started);
#endif
#ifdef I30_VID1_STOCK_STREAM
    stock_trace(1, completed, status, request->status, request->slot ^ owned_slot);
    stock_trace(2, request->input_pa, request->output_pa, video->input.pa, video->output.pa);
    stock_trace(3, request->reserved34[1], request->reserved34[2],
                request->input_va ^ video->input.va, request->output_va ^ video->output.va);
#endif
    if (!completed || request->slot != owned_slot || !valid_surface(video) ||
        request->input_va != video->input.va || request->output_va != video->output.va ||
        /* .061 +0xb20c/+0xb214 write the translated PAs before submit. */
        request->input_pa != video->input.pa ||
        request->output_pa != video->output.pa ||
        status || (request->status != 0U && request->status != 0x65U)) {
        I30_FIELD_COUNT(video->diag, vid_failed, 1);
        video->quarantined = 1;
#ifdef I30_FIELD_DIAGNOSTICS
        i30_field_event(video->diag, "dsp_decode_status", status, request->status);
#endif
        return fallback(video, context, software, bytes, size, I30_DSP_DECODE_FAILED);
    }
    const uint8_t *frame = (const uint8_t *)(uintptr_t)video->output.va;
#ifdef I30_VID1_STREAM23
    /* A real all-black IDR and the firmware startup clear have the same
     * pixels. Only accept black on retry with a single-pass writer proof. */
    const int normal_black = retry_startup && sequence == 2 && lease[4] == 0x23424c4b;
    const uint32_t expected23[8] = {
        0x244c5345, sequence, video->input.pa, pending + size,
        normal_black ? 0x23424c4b : 0x23444f4e, sequence, video->output.pa, pending + size
    };
    if (request->status || request->input_size != pending + size ||
        request->reserved34[1] != pending + size || request->reserved34[2] != (unsigned)keyframe ||
        !matches23(lease, expected23)) {
        I30_FIELD_COUNT(video->diag, vid_failed, 1);
        video->quarantined = 1;
        return fallback(video, context, software, bytes, size, I30_DSP_DECODE_FAILED);
    }
    memcpy(video->fixture_snapshot, &video->geometry, sizeof(video->geometry));
    uint8_t *snapshot = video->fixture_snapshot + sizeof(video->geometry);
    memcpy(snapshot, frame, PIXELS23);
    frame = snapshot;
    int black = 0;
    if (sequence == 1 || retry_startup) {
        unsigned i = 0;
        while (i < PIXELS23 && frame[i] == 128 && frame[i+1] == 16)
            i += 2;
        black = i == PIXELS23;
        if (normal_black && !black) {
            /* The writer's classification contradicts the private copy.
             * Keep the lease outstanding and never reuse either mapping. */
            I30_FIELD_COUNT(video->diag, vid_failed, 1);
            video->quarantined = 1;
            return fallback(video, context, software, bytes, size, I30_DSP_DECODE_FAILED);
        }
    }
    if (!retire23(tokens23(video), index23, expected23)) {
        I30_FIELD_COUNT(video->diag, vid_failed, 1);
        video->quarantined = 1;
        return fallback(video, context, software, bytes, size, I30_DSP_DECODE_FAILED);
    }
    if (black && !normal_black) {
        /* The stock first-call fill overwrites a decoded IDR. Only
         * after retiring that lease, submit the original AU once more.
         * There is still one history entry, one presentation and one ACK. */
        if (retry_startup || !can_restart)
            return fallback(video, context, software, bytes, size, I30_DSP_DECODE_FAILED);
        OutputDebugStringW(L"VID23 startup fill.\r\n");
        retry_startup = 1;
        goto submit_au;
    }
#elif defined(I30_VID1_KNOWN_STREAM)
    /* Check and synchronously present the same private bytes even if the
     * device writes to its mapping again after reporting completion. */
    uint8_t *snapshot = video->fixture_snapshot;
#ifdef I30_VID1_STOCK_STREAM
    /* Own one contiguous packet through synchronous WM_COPYDATA. No driver
     * mapping escapes to the window, including on a rejected presentation. */
    memcpy(snapshot, &video->geometry, sizeof(video->geometry));
    snapshot += sizeof(video->geometry);
#endif
    memcpy(snapshot, frame, 800U * 480U * 2U);
    frame = snapshot;
    uint32_t actual = fixture_checksum(frame, 800U * 480U * 2U);
#ifdef I30_VID1_STOCK_STREAM
    stock_trace(4, index, actual, can_restart, pending + size);
#endif
#ifdef I30_FIELD_DIAGNOSTICS
    if (video->diag)
        i30_field_event(video->diag, "vid_fixture", index, actual);
#endif
    /* Only these four fixed AUs, in a non-device build. The stock first
     * output is black even though the internal reference picture is ready.
     * Prime the software decoder once and keep the DSP reference state. */
#ifndef I30_VID1_PHONE_REPLAY
    static const uint32_t stock[] = {0x2bcdfdc5, 0xd41af9e7, 0x44a9ec0a, 0x6c330de3};
#endif
    const int metadata = !request->status && request->reserved34[1] == pending + size &&
                         request->reserved34[2] == (index == 0);
#ifdef I30_VID1_STOCK_STREAM
    if (!index && metadata && can_restart && actual == stock[0] && frame[1] == 16) {
        for (unsigned i = 0; i < 800U * 480U * 2U; i += 2) {
            if (frame[i] != 128 || frame[i + 1] != frame[1]) {
                video->quarantined = 1;
                return fallback(video, context, software, bytes, size, I30_DSP_DECODE_FAILED);
            }
        }
        if (pending) {
            /* The first matched AU fits the initial 64 KiB allocation.
             * Software may modify it, so use our private copy. */
            memcpy(video->history + pending, bytes, size);
            bytes = video->history;
            size += pending;
        }
#else
    if (!index && metadata && actual == stock[0] && !pending && keyframe && headers == (kinds & headers)) {
#endif
        video->fixture_stock = 1;
        ++video->fixture_index;
        video->history_size = video->pending_offset = 0;
        int first = software(context, bytes, size, 1);
        if (first < 0) {
            video->quarantined = 1;
            video->software_only = 1;
        }
        return first;
    }
#ifdef I30_VID1_STOCK_STREAM
    if (!video->fixture_stock || !metadata || actual != stock[index]) {
#else
    if (video->fixture_stock ? (!metadata || actual != stock[index]) : actual != uyvy[index]) {
#endif
        I30_FIELD_COUNT(video->diag, vid_failed, 1);
        video->quarantined = 1;
        return fallback(video, context, software, bytes, size, I30_DSP_DECODE_FAILED);
    }
    ++video->fixture_index;
#endif
    I30_FIELD_COUNT(video->diag, vid_completed, 1);
    /* A successful decode can still fail in the presenter, for example
     * allocating its packed-to-planar fallback. Replay up to this packet and
     * let the software path try it once. A hidden surface returns zero. */
#if defined(I30_VID1_STOCK_STREAM) || defined(I30_VID1_STREAM23)
    const I30VideoGeometry *geometry = (const I30VideoGeometry *)video->fixture_snapshot;
#else
    const I30VideoGeometry *geometry = &video->geometry;
#endif
    const int painted = present ? present(context, geometry, frame) : 0;
    if (painted < 0)
        return fallback(video, context, software, bytes, size, I30_DSP_PRESENT_FAILED);
#ifdef I30_VID1_STREAM23
    if (video->no_replay && !can_restart) {
        video->history_size = video->pending_offset = 0;
        video->expected_reference = (video->frame_num + 1U) & ((1U << video->frame_num_bits) - 1U);
        return painted;
    }
    video->no_replay = 0;
#endif
    if (can_restart) {
        if (restart_size) {
            memcpy(video->history, video->sps, video->sps_size);
            memcpy(video->history + video->sps_size, video->pps, video->pps_size);
        }
        video->history_size = restart_size;
    }
    memcpy(video->history + video->history_size, bytes, size);
    video->history_size += size;
#ifdef I30_VID1_STREAM23
    if (can_restart) {
        video->count = 0;
        video->pending_offset = 0;
    }
    video->lengths[video->count++] = video->history_size - video->pending_offset;
    video->expected_reference = (video->frame_num + 1U) & ((1U << video->frame_num_bits) - 1U);
    video->wait_idr = 0;
#endif
    video->pending_offset = video->history_size;
    return painted;
}
