#include "ce_aa_tls.h"
#include "ce_minimal.h"
#include "ce_aa_usb.h"
#include "bearssl.h"
#include "ce_aa_field_diag.h"
#ifdef I30_NATIVE_VIDEO
#include "ce_aa_projection.h"
#include "ce_aa_video.h"
#include "ce_startup_pref.h"
#endif
#ifdef I30_CE_WAVE_NATIVE
#include "ce_wave.h"
#endif
#ifdef I30_SHARED_AUDIO
#include "experiments/ce_guidance_services.h"
#endif
#if defined(I30_SHARED_AUDIO) && I30_TRIAL_GUIDANCE_CHANNEL != I30_PROJECTION_GUIDANCE_CHANNEL
#error Guidance discovery and projection channel mismatch
#endif
#ifdef I30_UI_CONFIG_DISCOVERY
#include "ce_aa_uiconfig.h"
#endif

#include <string.h>

#ifdef I30_NATIVE_VIDEO
uint32_t GetFileAttributesW(const CE_WCHAR *path);
#endif

#ifndef USE_EXTERNAL_TLS_CREDS
#define USE_EXTERNAL_TLS_CREDS 0
#endif
#ifndef I30_LOCAL_MTLS_TEST
#define I30_LOCAL_MTLS_TEST 0
#endif
#ifndef I30_CUSTOM_PEER_VALIDATION
#define I30_CUSTOM_PEER_VALIDATION 0
#endif
#ifndef I30_CUSTOM_PEER_POLICY
#define I30_CUSTOM_PEER_POLICY 1
#endif
#ifndef I30_CUSTOM_KEY_TYPE
#define I30_CUSTOM_KEY_TYPE 0
#endif
#ifndef I30_AA_DIAGNOSTICS
#define I30_AA_DIAGNOSTICS 0
#endif

#define I30_CUSTOM_POLICY_REGISTERED_KEY 1U
#define I30_CUSTOM_POLICY_CA_CHAIN 2U
#define I30_CUSTOM_POLICY_EXTRACT_ONLY 3U
#define I30_CUSTOM_POLICY_ACCEPT_ANY 4U

/* Named policies for the custom validation profiles. ACCEPT_ANY is diagnostic
   only: it parses and copies the leaf key but never trusts the chain. */
typedef enum I30PeerPolicy {
    I30_PEER_REGISTERED_KEY = I30_CUSTOM_POLICY_REGISTERED_KEY,
    I30_PEER_CA_CHAIN = I30_CUSTOM_POLICY_CA_CHAIN,
    I30_PEER_EXTRACT_ONLY = I30_CUSTOM_POLICY_EXTRACT_ONLY,
    I30_PEER_ACCEPT_ANY = I30_CUSTOM_POLICY_ACCEPT_ANY
} I30PeerPolicy;

#if I30_CUSTOM_PEER_VALIDATION
#if !(USE_EXTERNAL_TLS_CREDS && I30_LOCAL_MTLS_TEST)
#error "Custom peer validation requires local mTLS profile"
#endif
#if I30_CUSTOM_PEER_POLICY < 1U || I30_CUSTOM_PEER_POLICY > 4U
#error Unsupported custom peer validation policy
#endif
#if I30_CUSTOM_PEER_POLICY == I30_CUSTOM_POLICY_EXTRACT_ONLY || \
    I30_CUSTOM_PEER_POLICY == I30_CUSTOM_POLICY_ACCEPT_ANY
#define I30_DIAG_CERTS 1
#else
#define I30_DIAG_CERTS 0
#endif
#include "tls_creds.h"
#endif
#ifndef I30_DIAG_CERTS
#define I30_DIAG_CERTS 0
#endif

#if USE_EXTERNAL_TLS_CREDS && !I30_LOCAL_MTLS_TEST
#error External test credentials require local mTLS test mode
#endif
#if I30_LOCAL_MTLS_TEST && !USE_EXTERNAL_TLS_CREDS
#error Local mTLS test mode requires external test credentials
#endif
#if I30_LOCAL_MTLS_TEST
#include "tls_creds.h"
#if !defined(I30_LOCAL_TEST_CREDS) || I30_LOCAL_TEST_CREDS != 1
#error Local test credential header required
#endif
#endif

CE_HANDLE LocalAlloc(uint32_t, uint32_t);
CE_HANDLE LocalFree(CE_HANDLE);
int CeGenRandom(uint32_t size, uint8_t *bytes);
void GetSystemTimeAsFileTime(uint64_t *time);

#define TLS_FRAME_MAX 0x4200U
#define TLS_MESSAGE_MAX (2U * 1024U * 1024U)
#define TLS_MESSAGE 3U
#define DISCOVERY_REQUEST 5U
#define BYEBYE_REQUEST 15U
#define FILETIME_EPOCH_DAY 584754U
#define SECONDS_PER_DAY 86400U
#define TLS_PATH L"\\DiskA\\Application\\NAVI\\"
#define CLIENT_CHAIN_MAX 4U

enum { FILE_MISSING = -1, FILE_UNREADABLE = -2, FILE_FORMAT = -3 };

typedef struct Utc {
    uint32_t day, second;
} Utc;

#ifdef OASIS_ENROLLED
#if !defined(I30_DEVICE_BUILD) || I30_LOCAL_MTLS_TEST || I30_CUSTOM_PEER_VALIDATION
#error Invalid device identity profile
#endif
#include "oasis_identity.h"
#endif

#if defined(OASIS_CARSERVICE) && !defined(OASIS_ENROLLED)
#error CarService requires an enrolled CA and head unit
#endif

typedef struct PinnedChain {
    const br_x509_class *vtable;
    const br_x509_class **chain;
#ifdef OASIS_CARSERVICE
    uint8_t *leaf_der;
    size_t capacity, used;
#else
    br_sha256_context leaf;
    uint8_t expected[32];
#endif
    unsigned count;
    int matched, rejected;
#ifdef I30_DEVICE_BUILD
    br_x509_decoder_context *dates;
    Utc peer_end;
    int dates_failed;
#endif
} PinnedChain;

typedef struct Credential {
    uint8_t *bytes;
    size_t length, capacity;
    int overflow;
} Credential;

typedef struct ProtectedMessage {
    unsigned used, total, flags;
} ProtectedMessage;

typedef struct HandshakeTrace {
#ifdef OASIS_ENROLLED
    /* Retain record boundaries for alert handling, never trace identities. */
    uint8_t record[5];
    unsigned record_used, record_left;
#else
    br_sha256_context leaf_hash;
    uint8_t record[5], message[4], certificate[6];
    unsigned record_used, message_used, certificate_used;
    unsigned record_left, message_left, leaf_left;
#endif
    int encrypted;
} HandshakeTrace;

#if I30_CUSTOM_PEER_VALIDATION
#define CUSTOM_CERT_MAX 8192U
#define CUSTOM_CHAIN_MAX 4U
#define CUSTOM_KEY_BLOB_MAX 1024U

typedef struct CustomValidator {
    const br_x509_class *vtable;
    const br_x509_class **chain;
    uint8_t cert[CUSTOM_CERT_MAX];
    size_t cert_len;
    unsigned cert_count;
    int overflow;
    br_x509_decoder_context decoder;
    uint8_t key_blob[CUSTOM_KEY_BLOB_MAX];
    br_x509_pkey leaf;
    uint8_t leaf_digest[32];
    unsigned usages;
    int extracted, copied, registered, leaf_valid;
    unsigned error;
} CustomValidator;
#endif

typedef struct Session {
#ifdef I30_DEVICE_BUILD
    uint32_t start_day, start_second, start_tick, end_day, end_second;
#endif
    br_ssl_client_context client;
    br_x509_minimal_context validation;
    br_x509_decoder_context cert;
    br_x509_decoder_context client_decoder;
    br_pem_decoder_context pem;
    Credential decoded;
    br_x509_trust_anchor anchor;
    br_skey_decoder_context identity_key;
    br_x509_certificate identity[CLIENT_CHAIN_MAX];
    PinnedChain pinned;
#if I30_LOCAL_MTLS_TEST
    br_x509_knownkey_context test_server_validation;
#endif
#if I30_CUSTOM_PEER_VALIDATION
    CustomValidator custom;
#endif
    HandshakeTrace tx, rx;
    uint8_t io[BR_SSL_BUFSIZE_BIDI];
    uint8_t wire[TLS_FRAME_MAX + 6U];
#ifdef OASIS_ENROLLED
    /* PEM/DER input is temporary. All validated credentials have separate
     * storage before the first TLS record. Scrub before switching to AAP. */
    union { uint8_t encoded[12289]; uint8_t control[0x4000]; };
#else
    uint8_t control[0x4000];
#endif
    ProtectedMessage control_rx, input_rx;
#ifdef I30_NATIVE_VIDEO
    ProtectedMessage video_rx;
    uint8_t *video_buffer;
    unsigned video_capacity;
#endif
    uint8_t input[128];
#ifdef I30_PROJECTION_NIGHT_SENSOR
    ProtectedMessage sensor_rx;
    uint8_t sensor[128];
#endif
#ifdef I30_CE_WAVE_NATIVE
    ProtectedMessage audio_rx;
    uint8_t audio[0x4000];
#endif
#ifdef I30_SHARED_AUDIO
#ifdef OASIS_DEV48
    uint8_t *audio_slots[2];
#endif
    ProtectedMessage guidance_rx;
    uint8_t guidance[0x4000];
#endif
#ifdef I30_CE_WAVE_CAPTURE
    ProtectedMessage microphone_rx;
    uint8_t microphone[128];
#endif
#ifndef OASIS_CARSERVICE
    uint8_t ca[4096];
#endif
    uint8_t dn[512];
    uint8_t client_cert[8192], key_der[4096];
#ifndef OASIS_ENROLLED
    uint8_t encoded[12289];
#endif
#ifndef OASIS_CARSERVICE
    char peer[256];
#endif
    unsigned dn_size, fragment_remaining, message_remaining;
#if I30_AA_DIAGNOSTICS
    unsigned diag_tx_messages, diag_rx_messages, diag_rx_fragments;
#endif
#ifdef I30_FIELD_ACCEL_DETAIL
    I30FieldDiag *diag;
#endif
} Session;

#if I30_LOCAL_MTLS_TEST || I30_CUSTOM_PEER_VALIDATION
/* The selected profile does not call configure(); keep the default helper
   compiled without changing its body or losing -Wunused-function coverage. */
static const CE_WCHAR *configure(Session *s, CE_HANDLE ca_file) __attribute__((unused));
#endif

typedef struct Der {
    const uint8_t *bytes;
    size_t length;
} Der;

static int utc_before(Utc first, Utc second);

#ifdef OASIS_CARSERVICE
static int carservice_leaf(Der input);
#endif

static void pin_start(const br_x509_class **context, const char *name)
{
    PinnedChain *pin = (PinnedChain *)context;
    pin->count = 0;
    pin->matched = 0;
    pin->rejected = 0;
#ifdef I30_DEVICE_BUILD
    pin->peer_end = (Utc){UINT32_MAX, 0};
    pin->dates_failed = 0;
#endif
#ifdef OASIS_CARSERVICE
    pin->used = 0;
#else
    br_sha256_init(&pin->leaf);
#endif
    (*pin->chain)->start_chain(pin->chain, name);
}

static void pin_certificate(const br_x509_class **context, uint32_t length)
{
    PinnedChain *pin = (PinnedChain *)context;
#ifdef I30_DEVICE_BUILD
    br_x509_decoder_init(pin->dates, 0, 0);
#endif
    (*pin->chain)->start_cert(pin->chain, length);
}

static void pin_append(const br_x509_class **context, const uint8_t *bytes, size_t length)
{
    PinnedChain *pin = (PinnedChain *)context;
#ifdef OASIS_CARSERVICE
    if (!pin->count) {
        if (length > pin->capacity - pin->used) {
            pin->dates_failed = 1;
        } else {
            memcpy(pin->leaf_der + pin->used, bytes, length);
            pin->used += length;
        }
    }
#else
    if (!pin->count)
        br_sha256_update(&pin->leaf, bytes, length);
#endif
#ifdef I30_DEVICE_BUILD
    br_x509_decoder_push(pin->dates, bytes, length);
#endif
    (*pin->chain)->append(pin->chain, bytes, length);
}

static void pin_end_certificate(const br_x509_class **context)
{
    PinnedChain *pin = (PinnedChain *)context;
    if (!pin->count++) {
#ifdef OASIS_CARSERVICE
        pin->matched = !pin->dates_failed && !br_x509_decoder_last_error(pin->dates) &&
            !br_x509_decoder_isCA(pin->dates) && carservice_leaf((Der){pin->leaf_der, pin->used});
#else
        uint8_t digest[32];
        unsigned difference = 0;
        br_sha256_out(&pin->leaf, digest);
        for (unsigned i = 0; i < sizeof(digest); ++i)
            difference |= digest[i] ^ pin->expected[i];
        pin->matched = difference == 0;
#endif
    }
#ifdef I30_DEVICE_BUILD
    /* The minimal validator checks the chain at the initial UTC sample.
     * Preserve only the most restrictive peer expiry for the final sample.
     * BearSSL 0.6 decoder dates use the same day epoch as the validator. */
    if (br_x509_decoder_last_error(pin->dates)) {
        pin->dates_failed = 1;
    } else {
        Utc end = {pin->dates->notafter_days, pin->dates->notafter_seconds};
        if (!end.day || end.second >= 86400U) pin->dates_failed = 1;
        if (utc_before(end, pin->peer_end)) pin->peer_end = end;
    }
#endif
    (*pin->chain)->end_cert(pin->chain);
}

static unsigned pin_end(const br_x509_class **context)
{
    PinnedChain *pin = (PinnedChain *)context;
    unsigned result = (*pin->chain)->end_chain(pin->chain);
    pin->rejected = !result && !pin->matched;
    return pin->rejected ? BR_ERR_X509_NOT_TRUSTED : result;
}

static const br_x509_pkey *pin_key(const br_x509_class *const *context, unsigned *uses)
{
    const PinnedChain *pin = (const PinnedChain *)context;
    return (*pin->chain)->get_pkey(pin->chain, uses);
}

static const br_x509_class pinned_chain = {
    sizeof(PinnedChain), pin_start, pin_certificate, pin_append, pin_end_certificate, pin_end, pin_key
};

static unsigned read_bounded(CE_HANDLE file, void *bytes, unsigned capacity)
{
    uint32_t length = 0, end = 0;
    uint8_t surplus;
    if (!ReadFile(file, bytes, capacity, &length, 0) ||
        !ReadFile(file, &surplus, 1, &end, 0) || end)
        length = 0;
    CloseHandle(file);
    return length;
}

#ifndef OASIS_CARSERVICE
static unsigned bounded_file(const CE_WCHAR *path, void *bytes, unsigned capacity)
{
    CE_HANDLE file = CreateFileW(path, 0x80000000U, 1, 0, 3, 0x80, 0);
    return file == (CE_HANDLE)-1 ? 0 : read_bounded(file, bytes, capacity);
}

#endif

static void append_credential(void *context, const void *data, size_t length)
{
    Credential *out = context;
    if (length > out->capacity - out->length) {
        out->overflow = 1;
        return;
    }
    memcpy(out->bytes + out->length, data, length);
    out->length += length;
}

static int missing_file(uint32_t error)
{
    return error == 2U || error == 3U; /* ERROR_FILE_NOT_FOUND or ERROR_PATH_NOT_FOUND */
}

static CE_HANDLE open_credential(const CE_WCHAR *der, const CE_WCHAR *pem)
{
    CE_HANDLE file = CreateFileW(der, 0x80000000U, 1, 0, 3, 0x80, 0);
    if (file == (CE_HANDLE)-1 && missing_file(GetLastError()))
        file = CreateFileW(pem, 0x80000000U, 1, 0, 3, 0x80, 0);
    return file;
}

#ifdef OASIS_CE_PROTECTED_KEY
#if !defined(OASIS_ENROLLED) || !defined(I30_DEVICE_BUILD) || !defined(OASIS_CARSERVICE)
#error Protected storage requires the enrolled CarService device receiver
#endif
static int der_read(Der *source, uint8_t tag, Der *field);
typedef struct { uint32_t length; uint8_t *data; } ProtectedBlob;
int CryptUnprotectData(ProtectedBlob *, CE_WCHAR **, ProtectedBlob *, void *, void *,
                       uint32_t, ProtectedBlob *);

/* The issuer provisions a DER OCTET STRING containing a CE DPAPI blob on
 * this unit. The public binding separates identities, it is not a secret.
 * Never retry with the input bytes as a key, including on provider failure. */
static unsigned unseal_key(Session *s, unsigned length)
{
    Der envelope = {s->encoded, length}, body;
    if (!der_read(&envelope, 4, &body) || envelope.length || !body.length)
        return 0;
    ProtectedBlob input = {body.length, (uint8_t *)body.bytes};
    ProtectedBlob context = {32, (uint8_t *)oasis_client};
    ProtectedBlob output = {0, 0};
    if (!CryptUnprotectData(&input, 0, &context, 0, 0, 1U, &output))
        return 0;
    if (!output.data) return 0;
    unsigned used = 0;
    if (output.length && output.length <= sizeof(s->key_der) && output.data[0] == 0x30) {
        memcpy(s->encoded, output.data, output.length);
        used = output.length;
    }
    for (unsigned i = 0; i < output.length; ++i)
        ((volatile uint8_t *)output.data)[i] = 0;
    if (LocalFree(output.data)) return 0;
    return used;
}
#endif

static int decode_credentials(Session *s, CE_HANDLE file, uint8_t *bytes, size_t capacity,
                              br_x509_certificate *objects, unsigned limit, int private_key)
{
    unsigned length = read_bounded(file, s->encoded, sizeof(s->encoded) - 1U);
#ifdef OASIS_CE_PROTECTED_KEY
    if (private_key && length) {
        length = unseal_key(s, length);
        if (!length) return FILE_FORMAT;
    }
#endif
    if (!length)
        return FILE_UNREADABLE;
    if (s->encoded[0] == 0x30) {
        if (length > capacity)
            return FILE_FORMAT;
        memcpy(bytes, s->encoded, length);
        objects[0] = (br_x509_certificate){bytes, length};
        return 1;
    }
    /* BearSSL's PEM decoder expects LF. Accept Windows text files without
     * changing their decoded bytes, certificate chain, or peer pin. */
    unsigned normalized = 0;
    for (unsigned i = 0; i < length; ++i) {
        if (s->encoded[i] != '\r' || i + 1U == length || s->encoded[i + 1U] != '\n')
            s->encoded[normalized++] = s->encoded[i];
    }
    length = normalized;
    s->decoded = (Credential){bytes, 0, capacity, 0};
    unsigned count = 0;
    int open = 0;
    s->encoded[length++] = '\n';
    br_pem_decoder_init(&s->pem);
    for (unsigned offset = 0; offset < length;) {
        size_t consumed = br_pem_decoder_push(&s->pem, s->encoded + offset, length - offset);
        int event = br_pem_decoder_event(&s->pem);
        if (event == BR_PEM_BEGIN_OBJ) {
            const char *name = br_pem_decoder_name(&s->pem);
            if (open || count == limit ||
                (private_key ? (strcmp(name, "PRIVATE KEY") && strcmp(name, "RSA PRIVATE KEY"))
                             : strcmp(name, "CERTIFICATE")))
                return FILE_FORMAT;
            objects[count].data = bytes + s->decoded.length;
            open = 1;
            br_pem_decoder_setdest(&s->pem, append_credential, &s->decoded);
        } else if (event == BR_PEM_END_OBJ) {
            if (!open || s->decoded.overflow || objects[count].data == bytes + s->decoded.length)
                return FILE_FORMAT;
            objects[count].data_len = (size_t)(bytes + s->decoded.length - objects[count].data);
            ++count;
            open = 0;
        } else if (event == BR_PEM_ERROR || !consumed) {
            return FILE_FORMAT;
        }
        offset += (unsigned)consumed;
    }
    return open || !count ? FILE_FORMAT : (int)count;
}

static int read_credentials(Session *s, const CE_WCHAR *der, const CE_WCHAR *pem,
                            uint8_t *bytes, size_t capacity, br_x509_certificate *objects,
                            unsigned limit, int private_key)
{
    CE_HANDLE file = open_credential(der, pem);
    if (file == (CE_HANDLE)-1)
        return missing_file(GetLastError()) ? FILE_MISSING : FILE_UNREADABLE;
#ifdef OASIS_CE_PROTECTED_KEY
    int result = decode_credentials(s, file, bytes, capacity, objects, limit, private_key);
    if (private_key)
        for (unsigned i = 0; i < sizeof(s->encoded); ++i)
            ((volatile uint8_t *)s->encoded)[i] = 0;
    return result;
#else
    return decode_credentials(s, file, bytes, capacity, objects, limit, private_key);
#endif
}

static int der_read(Der *source, uint8_t tag, Der *field)
{
    if (source->length < 2 || source->bytes[0] != tag)
        return 0;
    size_t length = source->bytes[1], header = 2;
    if (length >= 128) {
        unsigned count = (unsigned)length & 127U;
        if (!count || count > 2 || count > source->length - header || !source->bytes[header])
            return 0;
        length = 0;
        while (count--)
            length = (length << 8) | source->bytes[header++];
        if (length < 128)
            return 0;
    }
    if (length > source->length - header)
        return 0;
    field->bytes = source->bytes + header;
    field->length = length;
    source->bytes += header + length;
    source->length -= header + length;
    return 1;
}

#ifdef OASIS_CARSERVICE
/* The minimal validator establishes the chain and TLS key usage. The service
 * has no DNS hostname. Require exactly one signed O=CarService on the leaf
 * and an explicit serverAuth purpose whenever EKU is present. */
static int carservice_leaf(Der input)
{
    static const uint8_t org[] = {0x55, 4, 10}, eku[] = {0x55, 0x1d, 0x25};
    static const uint8_t server[] = {0x2b, 6, 1, 5, 5, 7, 3, 1};
    Der outer, tbs, field, subject, extensions, list;
    if (!der_read(&input,0x30,&outer) || input.length || !der_read(&outer,0x30,&tbs))
        return 0;
    if (tbs.length && tbs.bytes[0]==0xa0 && !der_read(&tbs,0xa0,&field)) return 0;
    if (!der_read(&tbs,2,&field) || !der_read(&tbs,0x30,&field) ||
        !der_read(&tbs,0x30,&field) || !der_read(&tbs,0x30,&field) ||
        !der_read(&tbs,0x30,&subject) || !der_read(&tbs,0x30,&field)) return 0;
    int found = 0, seen_eku = 0;
    while (subject.length) {
        Der rdn, pair, oid, text;
        if (!der_read(&subject,0x31,&rdn) || !rdn.length) return 0;
        while (rdn.length) {
            if (!der_read(&rdn,0x30,&pair) || !der_read(&pair,6,&oid)) return 0;
            if (oid.length != sizeof(org) || memcmp(oid.bytes,org,sizeof(org))) continue;
            if (found || (!der_read(&pair,0x0c,&text) && !der_read(&pair,0x13,&text)) ||
                pair.length || text.length != 10 || memcmp(text.bytes,"CarService",10)) return 0;
            found = 1;
        }
    }
    if (!found) return 0;
    if (!tbs.length) return 1;
    if (!der_read(&tbs,0xa3,&extensions) || tbs.length ||
        !der_read(&extensions,0x30,&list) || extensions.length) return 0;
    while (list.length) {
        Der ext, oid, contents, uses;
        if (!der_read(&list,0x30,&ext) || !der_read(&ext,6,&oid)) return 0;
        if (oid.length != sizeof(eku) || memcmp(oid.bytes,eku,sizeof(eku))) continue;
        if (seen_eku++) return 0;
        if (ext.length && ext.bytes[0]==1 && !der_read(&ext,1,&field)) return 0;
        if (!der_read(&ext,4,&contents) || ext.length ||
            !der_read(&contents,0x30,&uses) || contents.length) return 0;
        int allowed = 0;
        while (uses.length) {
            if (!der_read(&uses,6,&oid)) return 0;
            if (oid.length == sizeof(server) && !memcmp(oid.bytes,server,sizeof(server)))
                allowed = 1;
        }
        if (!allowed) return 0;
    }
    return 1;
}
#endif

static unsigned date_number(const uint8_t *text, unsigned length)
{
    unsigned value = 0;
    for (unsigned i = 0; i < length; ++i) {
        if (text[i] < '0' || text[i] > '9')
            return 10000;
        value = 10U * value + text[i] - '0';
    }
    return value;
}

static int der_time(Der *source, Utc *out)
{
    static const uint8_t month_days[] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
    if (!source->length)
        return 0;
    int short_year = source->bytes[0] == 0x17;
    unsigned year_length = short_year ? 2U : 4U;
    Der field;
    if (!der_read(source, short_year ? 0x17 : 0x18, &field) ||
        field.length != year_length + 11 || field.bytes[field.length - 1] != 'Z')
        return 0;
    unsigned year = date_number(field.bytes, year_length);
    if (year > 9999)
        return 0;
    if (short_year)
        year += year < 50 ? 2000U : 1900U;
    const uint8_t *days = field.bytes + year_length;
    unsigned month = date_number(days, 2), day = date_number(days + 2, 2);
    unsigned h = date_number(days + 4, 2), m = date_number(days + 6, 2), sec = date_number(days + 8, 2);
    int leap = year % 4 == 0 && (year % 100 != 0 || year % 400 == 0);
    if (!month || month > 12 || !day || day > month_days[month - 1U] + (unsigned)(month == 2 && leap) ||
        h >= 24 || m >= 60 || sec >= 60)
        return 0;
    out->day = year * 365U + (year + 3U) / 4U - (year + 99U) / 100U + (year + 399U) / 400U;
    for (unsigned i = 1; i < month; ++i)
        out->day += month_days[i - 1U];
    out->day += day - 1U + (unsigned)(month > 2 && leap);
    out->second = h * 3600U + m * 60U + sec;
    return 1;
}

static int utc_before(Utc first, Utc second)
{
    return first.day < second.day || (first.day == second.day && first.second < second.second);
}

static int client_validity(const br_x509_certificate *cert, Utc *start, Utc *end)
{
    Der input = {cert->data, cert->data_len}, outer, tbs, field, validity;
    if (!der_read(&input, 0x30, &outer) || input.length || !der_read(&outer, 0x30, &tbs))
        return 0;
    if (tbs.length && tbs.bytes[0] == 0xa0 && !der_read(&tbs, 0xa0, &field))
        return 0;
    return der_read(&tbs, 2, &field) && der_read(&tbs, 0x30, &field) && der_read(&tbs, 0x30, &field) &&
           der_read(&tbs, 0x30, &validity) && der_time(&validity, start) && der_time(&validity, end) &&
           !validity.length && !utc_before(*end, *start);
}

static int matches_key(const br_rsa_public_key *public_key, const br_rsa_private_key *private_key, Der encoded)
{
    uint8_t modulus[512];
    Der sequence, field, wrapped, exponent;
    br_rsa_compute_modulus compute_modulus = br_rsa_compute_modulus_get_default();
    if (!der_read(&encoded, 0x30, &sequence) || encoded.length || !der_read(&sequence, 2, &field))
        return 0;
    if (sequence.length && sequence.bytes[0] == 0x30) {
        /* PKCS#8 wraps the PKCS#1 RSA key in an OCTET STRING. */
        if (!der_read(&sequence, 0x30, &field) || !der_read(&sequence, 4, &wrapped) ||
            !der_read(&wrapped, 0x30, &sequence) || wrapped.length || !der_read(&sequence, 2, &field))
            return 0;
    }
    if (!der_read(&sequence, 2, &field) || !der_read(&sequence, 2, &exponent) || !compute_modulus)
        return 0;
    if (exponent.length > 1 && !exponent.bytes[0]) {
        ++exponent.bytes;
        --exponent.length;
    }
    size_t length = compute_modulus(0, private_key);
    return length && length <= sizeof(modulus) && length == public_key->nlen &&
           exponent.length == public_key->elen && !memcmp(exponent.bytes, public_key->e, exponent.length) &&
           compute_modulus(modulus, private_key) == length && !memcmp(modulus, public_key->n, length);
}

static void debug_number(const CE_WCHAR *label, uint32_t value)
{
    CE_WCHAR line[96];
    unsigned length = 0, digits = 0;
    char reverse[10];
    while (*label && length < 82)
        line[length++] = *label++;
    do {
        reverse[digits++] = '0' + value % 10U;
        value /= 10U;
    } while (value);
    while (digits)
        line[length++] = (CE_WCHAR)reverse[--digits];
    line[length++] = '\r';
    line[length++] = '\n';
    line[length] = 0;
    OutputDebugStringW(line);
}

#if I30_AA_DIAGNOSTICS
static int aa_diag_message_sample(unsigned channel, unsigned code, unsigned sequence)
{
    if (channel != I30_PROJECTION_VIDEO_CHANNEL ||
        (code != 0U && code != 1U && code != 0x8004U))
        return 1;
    return sequence <= 4U || sequence % 30U == 0U;
}

static void aa_diag_message(Session *s, int outgoing, unsigned channel, unsigned flags,
                            const uint8_t *message, unsigned length)
{
    unsigned sequence = outgoing ? ++s->diag_tx_messages : ++s->diag_rx_messages;
    unsigned code = length >= 2U ? ((unsigned)message[0] << 8) | message[1] : 0xffffffffU;
    if (!aa_diag_message_sample(channel, code, sequence))
        return;
    OutputDebugStringW(outgoing ? L"I30_AA_DIAG event=aap_tx\r\n" : L"I30_AA_DIAG event=aap_rx\r\n");
    debug_number(L"I30_AA_DIAG guest_tick=", GetTickCount());
    debug_number(L"I30_AA_DIAG message_seq=", sequence);
    debug_number(L"I30_AA_DIAG channel=", channel);
    debug_number(L"I30_AA_DIAG flags=", flags);
    debug_number(L"I30_AA_DIAG message_id=", code);
    debug_number(L"I30_AA_DIAG message_len=", length);
}

static void aa_diag_rx_fragment(Session *s, unsigned channel, unsigned flags, unsigned wire_len,
                                unsigned record_bytes, unsigned plain_len, unsigned result)
{
    unsigned sequence = ++s->diag_rx_fragments;
    if (channel == I30_PROJECTION_VIDEO_CHANNEL && sequence > 8U && sequence % 30U != 0U && !result)
        return;
    OutputDebugStringW(L"I30_AA_DIAG event=tls_rx_fragment\r\n");
    debug_number(L"I30_AA_DIAG guest_tick=", GetTickCount());
    debug_number(L"I30_AA_DIAG fragment_seq=", sequence);
    debug_number(L"I30_AA_DIAG channel=", channel);
    debug_number(L"I30_AA_DIAG flags=", flags);
    debug_number(L"I30_AA_DIAG aap_wire_len=", wire_len);
    debug_number(L"I30_AA_DIAG tls_record_bytes=", record_bytes);
    debug_number(L"I30_AA_DIAG plaintext_bytes=", plain_len);
    debug_number(L"I30_AA_DIAG bearssl_state=", br_ssl_engine_current_state(&s->client.eng));
    debug_number(L"I30_AA_DIAG bearssl_error=", br_ssl_engine_last_error(&s->client.eng));
    debug_number(L"I30_AA_DIAG fragment_result=", result);
}
#endif

#ifdef OASIS_ENROLLED
#define debug_fingerprint(label, digest) ((void)0)
#else
static void debug_fingerprint(const CE_WCHAR *label, const uint8_t *digest)
{
    static const char hex[] = "0123456789abcdef";
    CE_WCHAR line[128];
    unsigned length = 0;
    while (*label)
        line[length++] = *label++;
    for (unsigned i = 0; i < 32; ++i) {
        line[length++] = hex[digest[i] >> 4];
        line[length++] = hex[digest[i] & 15U];
    }
    line[length++] = '\r';
    line[length++] = '\n';
    line[length] = 0;
    OutputDebugStringW(line);
}

#endif

static void debug_file_error(int result)
{
    OutputDebugStringW(result == FILE_MISSING ? L"i30 CE TLS credential file missing.\r\n" :
                       result == FILE_UNREADABLE ? L"i30 CE TLS credential file empty, unreadable or oversized.\r\n" :
                       L"i30 CE TLS credential file format invalid.\r\n");
}

#if I30_DIAG_CERTS
#define I30_TLS_DIAG(message) OutputDebugStringW(message)

static unsigned diag_rsa_modulus_bits(const uint8_t *modulus, size_t length)
{
    unsigned shift, leading = 0;
    if (!length)
        return 0;
    for (shift = 0; shift < 8U && !(modulus[0] & (0x80U >> shift)); ++shift)
        continue;
    leading = 8U - shift;
    return (unsigned)((length - 1U) * 8U) + leading;
}

/* Domain-separated hash of the copied public key parameters. It is not the
   certificate DER hash and is never derived from private material. */
static void diag_public_key_hash(const CustomValidator *cv, uint8_t digest[32])
{
    static const uint8_t domain[] = "I30_TLS_DIAG_PKEY_SHA256_V1";
    br_sha256_context hash;
    uint8_t kind;
    uint32_t length;
    br_sha256_init(&hash);
    br_sha256_update(&hash, domain, sizeof(domain) - 1U);
    kind = (uint8_t)cv->leaf.key_type;
    br_sha256_update(&hash, &kind, 1U);
    if (cv->leaf.key_type == BR_KEYTYPE_RSA) {
        const br_rsa_public_key *rsa = &cv->leaf.key.rsa;
        length = (uint32_t)rsa->nlen;
        br_sha256_update(&hash, &length, sizeof(length));
        br_sha256_update(&hash, rsa->n, rsa->nlen);
        length = (uint32_t)rsa->elen;
        br_sha256_update(&hash, &length, sizeof(length));
        br_sha256_update(&hash, rsa->e, rsa->elen);
    } else if (cv->leaf.key_type == BR_KEYTYPE_EC) {
        const br_ec_public_key *ec = &cv->leaf.key.ec;
        kind = (uint8_t)ec->curve;
        br_sha256_update(&hash, &kind, 1U);
        length = (uint32_t)ec->qlen;
        br_sha256_update(&hash, &length, sizeof(length));
        br_sha256_update(&hash, ec->q, ec->qlen);
    }
    br_sha256_out(&hash, digest);
}

static void diag_copied_key(const CustomValidator *cv)
{
    uint8_t digest[32];
    if (!cv->copied) {
        I30_TLS_DIAG(L"I30_TLS_DIAG key.type=NONE\r\n");
        return;
    }
    if (cv->leaf.key_type == BR_KEYTYPE_RSA) {
        const br_rsa_public_key *rsa = &cv->leaf.key.rsa;
        I30_TLS_DIAG(L"I30_TLS_DIAG key.type=RSA\r\n");
        debug_number(L"I30_TLS_DIAG rsa.modulus_bits=", diag_rsa_modulus_bits(rsa->n, rsa->nlen));
        debug_number(L"I30_TLS_DIAG rsa.exponent_len=", (uint32_t)rsa->elen);
    } else {
        const br_ec_public_key *ec = &cv->leaf.key.ec;
        I30_TLS_DIAG(L"I30_TLS_DIAG key.type=EC\r\n");
        debug_number(L"I30_TLS_DIAG ec.curve_id=", (uint32_t)ec->curve);
        debug_number(L"I30_TLS_DIAG ec.point_len=", (uint32_t)ec->qlen);
    }
    diag_public_key_hash(cv, digest);
    debug_fingerprint(L"I30_TLS_DIAG public_key.sha256=", digest);
}
#endif /* I30_DIAG_CERTS */

#if I30_CUSTOM_PEER_VALIDATION
static const br_x509_class custom_validator;

static int custom_pkey_equal(const br_x509_pkey *first, const br_x509_pkey *second) __attribute__((unused));

static int custom_pkey_equal(const br_x509_pkey *first, const br_x509_pkey *second)
{
    if (!first || !second || first->key_type != second->key_type)
        return 0;
    if (first->key_type == BR_KEYTYPE_RSA) {
        const br_rsa_public_key *a = &first->key.rsa, *b = &second->key.rsa;
        return a->nlen == b->nlen && a->elen == b->elen &&
               !memcmp(a->n, b->n, a->nlen) && !memcmp(a->e, b->e, a->elen);
    }
    if (first->key_type == BR_KEYTYPE_EC) {
        const br_ec_public_key *a = &first->key.ec, *b = &second->key.ec;
        return a->curve == b->curve && a->qlen == b->qlen && !memcmp(a->q, b->q, a->qlen);
    }
    return 0;
}

static int custom_copy_key(CustomValidator *cv, const br_x509_pkey *source)
{
    if (!source || (source->key_type != BR_KEYTYPE_RSA && source->key_type != BR_KEYTYPE_EC))
        return 0;
    memset(&cv->leaf, 0, sizeof(cv->leaf));
    cv->leaf.key_type = source->key_type;
    if (source->key_type == BR_KEYTYPE_RSA) {
        const br_rsa_public_key *rsa = &source->key.rsa;
        if (!rsa->nlen || !rsa->elen || rsa->nlen + rsa->elen > sizeof(cv->key_blob))
            return 0;
        memcpy(cv->key_blob, rsa->n, rsa->nlen);
        memcpy(cv->key_blob + rsa->nlen, rsa->e, rsa->elen);
        cv->leaf.key.rsa = (br_rsa_public_key){cv->key_blob, rsa->nlen,
                                               cv->key_blob + rsa->nlen, rsa->elen};
    } else {
        const br_ec_public_key *ec = &source->key.ec;
        if (!ec->qlen || (size_t)ec->qlen > sizeof(cv->key_blob))
            return 0;
        memcpy(cv->key_blob, ec->q, ec->qlen);
        cv->leaf.key.ec = (br_ec_public_key){ec->curve, cv->key_blob, ec->qlen};
    }
    cv->copied = 1;
    return 1;
}

#if I30_CUSTOM_PEER_POLICY == I30_CUSTOM_POLICY_REGISTERED_KEY
static void custom_find_registered(CustomValidator *cv)
{
    unsigned begin = 0, end = I30_TEST_REGISTERED_KEY_COUNT;
#if I30_CUSTOM_KEY_TYPE == 1U
    end = I30_TEST_KEY_ECC;
#elif I30_CUSTOM_KEY_TYPE == 2U
    begin = I30_TEST_KEY_ECC;
#endif
    for (unsigned i = begin; i < end; ++i) {
        if (custom_pkey_equal(&cv->leaf, &I30_TEST_REGISTERED_KEYS[i])) {
            cv->registered = 1;
            debug_number(L"i30 CE TLS custom registered key index: ", i);
            return;
        }
    }
    debug_number(L"i30 CE TLS custom peer key type: ", cv->leaf.key_type);
    OutputDebugStringW(L"i30 CE TLS custom peer public key is not registered.\r\n");
}
#endif

static void custom_start(const br_x509_class **context, const char *server_name)
{
    CustomValidator *cv = (CustomValidator *)context;
    cv->vtable = &custom_validator;
    cv->cert_len = 0;
    cv->cert_count = 0;
    cv->overflow = 0;
    cv->extracted = 0;
    cv->copied = 0;
    cv->registered = 0;
    cv->leaf_valid = 0;
    cv->usages = 0;
    cv->error = 0;
    memset(cv->leaf_digest, 0, sizeof(cv->leaf_digest));
    if (cv->chain)
        (*cv->chain)->start_chain(cv->chain, server_name);
}

static void custom_start_cert(const br_x509_class **context, uint32_t length)
{
    CustomValidator *cv = (CustomValidator *)context;
    cv->cert_len = 0;
#if I30_DIAG_CERTS
    debug_number(L"I30_TLS_DIAG cert.index=", cv->cert_count);
    debug_number(L"I30_TLS_DIAG cert.der_len=", length);
#endif
    if (length > CUSTOM_CERT_MAX || cv->cert_count >= CUSTOM_CHAIN_MAX) {
        cv->overflow = 1;
        cv->error = BR_ERR_X509_TRUNCATED;
        debug_number(L"i30 CE TLS custom certificate rejected at chain index: ", cv->cert_count);
    }
    if (cv->chain)
        (*cv->chain)->start_cert(cv->chain, length);
}

static void custom_append(const br_x509_class **context, const uint8_t *bytes, size_t length)
{
    CustomValidator *cv = (CustomValidator *)context;
    if (!cv->overflow && length <= CUSTOM_CERT_MAX - cv->cert_len) {
        memcpy(cv->cert + cv->cert_len, bytes, length);
        cv->cert_len += length;
    } else {
        cv->overflow = 1;
        cv->error = BR_ERR_X509_TRUNCATED;
    }
    if (cv->chain)
        (*cv->chain)->append(cv->chain, bytes, length);
}

static void custom_end_cert(const br_x509_class **context)
{
    CustomValidator *cv = (CustomValidator *)context;
    int error;
    br_sha256_context hash;
    const br_x509_pkey *pkey;
    if (cv->chain)
        (*cv->chain)->end_cert(cv->chain);
    if (cv->cert_count++ || cv->overflow)
        return;
    br_sha256_init(&hash);
    br_sha256_update(&hash, cv->cert, cv->cert_len);
    br_sha256_out(&hash, cv->leaf_digest);
    debug_fingerprint(L"i30 CE TLS custom extracted leaf SHA-256: ", cv->leaf_digest);
    br_x509_decoder_init(&cv->decoder, 0, 0);
    br_x509_decoder_push(&cv->decoder, cv->cert, cv->cert_len);
    error = br_x509_decoder_last_error(&cv->decoder);
    debug_number(L"i30 CE TLS custom leaf decoder result: ", (uint32_t)error);
    pkey = br_x509_decoder_get_pkey(&cv->decoder);
    if (error || !custom_copy_key(cv, pkey)) {
        cv->error = error ? (unsigned)error : BR_ERR_X509_INVALID_VALUE;
#if I30_DIAG_CERTS
        debug_number(L"I30_TLS_DIAG leaf.parse=", 0U);
        debug_number(L"I30_TLS_DIAG leaf.decoder_error=", (uint32_t)error);
#endif
        return;
    }
    cv->extracted = 1;
    cv->leaf_valid = 1;
#if I30_DIAG_CERTS
    debug_number(L"I30_TLS_DIAG leaf.parse=", 1U);
    debug_number(L"I30_TLS_DIAG leaf.decoder_error=", (uint32_t)error);
    debug_fingerprint(L"I30_TLS_DIAG cert_der.sha256=", cv->leaf_digest);
    diag_copied_key(cv);
#endif
#if I30_CUSTOM_PEER_POLICY == I30_CUSTOM_POLICY_REGISTERED_KEY
    custom_find_registered(cv);
#endif
}

static unsigned custom_end_chain(const br_x509_class **context)
{
    CustomValidator *cv = (CustomValidator *)context;
    unsigned result = 0;
#if I30_DIAG_CERTS
    debug_number(L"I30_TLS_DIAG chain_count=", cv->cert_count);
#endif
    if (!cv->cert_count) {
#if I30_DIAG_CERTS
        I30_TLS_DIAG(L"I30_TLS_DIAG authentication=NOT_TRUSTED\r\n");
#endif
        return BR_ERR_X509_EMPTY_CHAIN;
    }
    if (cv->error) {
#if I30_DIAG_CERTS
        I30_TLS_DIAG(L"I30_TLS_DIAG authentication=NOT_TRUSTED\r\n");
#endif
        return cv->error;
    }
    if (cv->chain) {
        result = (*cv->chain)->end_chain(cv->chain);
        if (result) {
            debug_number(L"i30 CE TLS custom chain validation error: ", result);
            return result;
        }
    }
#if I30_CUSTOM_PEER_POLICY == I30_CUSTOM_POLICY_ACCEPT_ANY
    if (!cv->leaf_valid) {
        I30_TLS_DIAG(L"I30_TLS_DIAG authentication=NOT_TRUSTED\r\n");
        return BR_ERR_X509_NOT_TRUSTED;
    }
    cv->usages = BR_KEYTYPE_SIGN; /* ECDHE-RSA / ECDHE-ECDSA signature verification only. */
    I30_TLS_DIAG(L"I30_TLS_DIAG validation=ACCEPTED_UNVERIFIED_NO_CHAIN_TRUST\r\n");
    return 0;
#elif I30_CUSTOM_PEER_POLICY == I30_CUSTOM_POLICY_EXTRACT_ONLY
    debug_fingerprint(L"i30 CE TLS custom EXTRACT_ONLY leaf SHA-256: ", cv->leaf_digest);
    OutputDebugStringW(L"i30 CE TLS custom EXTRACT_ONLY did not authenticate the peer.\r\n");
    return BR_ERR_X509_NOT_TRUSTED;
#elif I30_CUSTOM_PEER_POLICY == I30_CUSTOM_POLICY_REGISTERED_KEY
    if (!cv->extracted || !cv->registered)
        return BR_ERR_X509_NOT_TRUSTED;
    OutputDebugStringW(L"i30 CE TLS custom validator deep copy preserved.\r\n");
    cv->usages = BR_KEYTYPE_SIGN;
    return 0;
#else
    {
    unsigned usages = 0;
    const br_x509_pkey *validated;
    if (!cv->extracted)
        return BR_ERR_X509_NOT_TRUSTED;
    validated = (*cv->chain)->get_pkey(cv->chain, &usages);
    if (!custom_pkey_equal(validated, &cv->leaf)) {
        OutputDebugStringW(L"i30 CE TLS custom CA chain leaf key mismatch.\r\n");
        return BR_ERR_X509_NOT_TRUSTED;
    }
    cv->usages = usages ? usages : BR_KEYTYPE_SIGN;
    debug_number(L"i30 CE TLS custom preserved key usages: ", cv->usages);
    return 0;
    }
#endif
}

static const br_x509_pkey *custom_key(const br_x509_class *const *context, unsigned *usages)
{
    const CustomValidator *cv = (const CustomValidator *)context;
    if (!cv->copied)
        return 0;
    if (usages)
        *usages = cv->usages;
    return &cv->leaf;
}

static const br_x509_class custom_validator = {
    sizeof(CustomValidator), custom_start, custom_start_cert, custom_append,
    custom_end_cert, custom_end_chain, custom_key
};
#endif

static unsigned big_endian(const uint8_t *bytes, unsigned size)
{
    unsigned value = 0;
    while (size--)
        value = (value << 8) | *bytes++;
    return value;
}

#ifndef OASIS_ENROLLED
static void trace_certificate(HandshakeTrace *trace, const CE_WCHAR *label, const uint8_t *bytes, unsigned size)
{
    while (size && trace->certificate_used < sizeof(trace->certificate)) {
        trace->certificate[trace->certificate_used++] = *bytes++;
        --size;
        if (trace->certificate_used == sizeof(trace->certificate)) {
            unsigned list_size = big_endian(trace->certificate, 3);
            unsigned leaf_size = big_endian(trace->certificate + 3, 3);
            if (list_size >= 3 && leaf_size <= list_size - 3)
                trace->leaf_left = leaf_size;
            br_sha256_init(&trace->leaf_hash);
        }
    }
    if (trace->leaf_left && size) {
        if (size > trace->leaf_left)
            size = trace->leaf_left;
        br_sha256_update(&trace->leaf_hash, bytes, size);
        trace->leaf_left -= size;
        if (!trace->leaf_left) {
            uint8_t digest[32];
            br_sha256_out(&trace->leaf_hash, digest);
            debug_fingerprint(label, digest);
        }
    }
}

/* Observe completed plaintext handshake messages across TLS record boundaries.
   BearSSL handles validation and authenticates the encrypted Finished messages. */
static void trace_handshake(Session *s, HandshakeTrace *trace, const uint8_t *bytes, unsigned size)
{
    while (size) {
        if (trace->message_used < sizeof(trace->message)) {
            trace->message[trace->message_used++] = *bytes++;
            --size;
            if (trace->message_used < sizeof(trace->message))
                continue;
            trace->message_left = big_endian(trace->message + 1, 3);
            trace->certificate_used = trace->leaf_left = 0;
        }
        unsigned take = size < trace->message_left ? size : trace->message_left;
        unsigned type = trace->message[0];
        if (type == 11U)
            trace_certificate(trace, trace == &s->tx ? L"i30 CE TLS sent leaf SHA-256: " :
                              L"i30 CE TLS received phone leaf SHA-256: ", bytes, take);
        bytes += take;
        size -= take;
        trace->message_left -= take;
        if (!trace->message_left) {
            trace->message_used = 0;
            debug_number(trace == &s->tx ? L"i30 CE TLS handshake message sent: " :
                         L"i30 CE TLS handshake message received: ", type);
            if (trace == &s->tx && type == 1U)
                OutputDebugStringW(L"i30 CE TLS ClientHello sent.\r\n");
        }
    }
}

#endif

static void trace_records(Session *s, HandshakeTrace *trace, const uint8_t *bytes, unsigned size)
{
    while (size && !trace->encrypted) {
        if (trace->record_used < sizeof(trace->record)) {
            trace->record[trace->record_used++] = *bytes++;
            --size;
            if (trace->record_used < sizeof(trace->record))
                continue;
            trace->record_left = big_endian(trace->record + 3, 2);
        }
        unsigned take = size < trace->record_left ? size : trace->record_left;
#ifndef OASIS_ENROLLED
        if (trace->record[0] == 22U)
            trace_handshake(s, trace, bytes, take);
#endif
        bytes += take;
        size -= take;
        trace->record_left -= take;
        if (!trace->record_left) {
            trace->record_used = 0;
            if (trace->record[0] == 20U) {
                trace->encrypted = 1;
                OutputDebugStringW(trace == &s->tx ? L"i30 CE TLS ChangeCipherSpec sent.\r\n" :
                                   L"i30 CE TLS ChangeCipherSpec received.\r\n");
            }
        }
    }
}

static int read_utc(Utc *utc)
{
    uint64_t filetime = 0;
    GetSystemTimeAsFileTime(&filetime);
    uint64_t seconds = filetime / 10000000U;
    utc->day = (uint32_t)(seconds / SECONDS_PER_DAY) + FILETIME_EPOCH_DAY;
    utc->second = (uint32_t)(seconds % SECONDS_PER_DAY);
#ifndef OASIS_A009
    debug_number(L"i30 CE TLS clock UTC day since 0000-01-01: ", utc->day);
    debug_number(L"i30 CE TLS clock UTC second of day: ", utc->second);
#endif
    /* This firmware is newer than 2000. Reject an unset or out-of-range clock. */
    return utc->day >= 730485U && utc->day < 3652425U;
}

#ifdef I30_DEVICE_BUILD
/* Check again before AUTH_COMPLETE. Never set the CE clock or extend
 * a certificate lifetime when GPS/RTC synchronization changes UTC. */
static int device_time_ok(Session *s)
{
    Utc now, start={s->start_day,s->start_second}, end={s->end_day,s->end_second};
    const PinnedChain *peer = &s->pinned;
    if (!peer->count || !peer->matched || peer->dates_failed ||
        peer->peer_end.day == UINT32_MAX || !read_utc(&now) ||
        utc_before(now,start) || utc_before(end,now) ||
        utc_before(peer->peer_end,now)) return 0;
    uint32_t elapsed=(uint32_t)(GetTickCount()-s->start_tick);
    if (elapsed>120000u || now.day-start.day>1u) return 0;
    uint32_t delta=((now.day-start.day)*86400u+now.second-start.second)*1000u;
    return delta<=elapsed+2000u && elapsed<=delta+2000u;
}
#endif

static void append_dn(void *context, const void *data, size_t count)
{
    Session *s = context;
    if (s->dn_size > sizeof(s->dn) || count > sizeof(s->dn) - s->dn_size) {
        s->dn_size = sizeof(s->dn) + 1U;
        return;
    }
    memcpy(s->dn + s->dn_size, data, count);
    s->dn_size += count;
}

#ifndef OASIS_CARSERVICE
static unsigned trim_line(const char *data, unsigned size)
{
    while (size && (data[size - 1U] == '\r' || data[size - 1U] == '\n'))
        --size;
    return size;
}

static int digit(unsigned c)
{
    if (c >= '0' && c <= '9')
        return (int)(c - '0');
    c |= 32;
    return c >= 'a' && c <= 'f' ? (int)(c - 'a') + 10 : -1;
}

static int parse_pin(uint8_t *digest, const char *text, unsigned size)
{
    if (size != 64)
        return 0;
    for (unsigned i = 0; i < 32; ++i) {
        int high = digit((uint8_t)text[2 * i]), low = digit((uint8_t)text[2 * i + 1]);
        if (high < 0 || low < 0)
            return 0;
        digest[i] = (uint8_t)((high << 4) | low);
    }
    return 1;
}

#endif

static int client_chain_valid(Session *s, unsigned count, Utc now)
{
    br_x509_trust_anchor issuer;
    Utc start, end;
    for (unsigned i = 1; i < count; ++i) {
        const br_x509_certificate *cert = &s->identity[i];
        if (!client_validity(cert, &start, &end) || utc_before(now, start) || utc_before(end, now)) {
            debug_number(L"i30 CE TLS issuer validity rejected at chain index: ", i);
            return 0;
        }
        s->dn_size = 0;
        br_x509_decoder_init(&s->client_decoder, append_dn, s);
        br_x509_decoder_push(&s->client_decoder, cert->data, cert->data_len);
        const br_x509_pkey *key = br_x509_decoder_get_pkey(&s->client_decoder);
        if (!key || !br_x509_decoder_isCA(&s->client_decoder) || !s->dn_size || s->dn_size > sizeof(s->dn)) {
            debug_number(L"i30 CE TLS issuer certificate rejected at chain index: ", i);
            debug_number(L"i30 CE TLS issuer decoder result: ", br_x509_decoder_last_error(&s->client_decoder));
            return 0;
        }
        issuer = (br_x509_trust_anchor){{s->dn, s->dn_size}, BR_X509_TA_CA, *key};
        /* Check every prefix against its next issuer, using only the supplied chain.
           The remote peer still decides whether the chain ends at a trusted root. */
        br_x509_minimal_init_full(&s->validation, &issuer, 1);
        br_x509_minimal_set_time(&s->validation, now.day, now.second);
        const br_x509_class **validator = &s->validation.vtable;
        (*validator)->start_chain(validator, 0);
        for (unsigned j = 0; j < i; ++j) {
            const br_x509_certificate *member = &s->identity[j];
            (*validator)->start_cert(validator, (uint32_t)member->data_len);
            (*validator)->append(validator, member->data, member->data_len);
            (*validator)->end_cert(validator);
        }
        unsigned error = (*validator)->end_chain(validator);
        if (error) {
            debug_number(L"i30 CE TLS supplied client chain validation error: ", error);
            return 0;
        }
    }
    return 1;
}

static const CE_WCHAR *configure(Session *s, CE_HANDLE ca_file)
{
    uint8_t seed[32], digest[32];
    br_sha256_context hash;
#ifndef OASIS_CARSERVICE
    char pin[67];
    unsigned name_size, pin_size;
#endif
    Utc now, start, end;
    br_x509_certificate ca, key_file;
    const br_x509_pkey *key;
    const br_rsa_private_key *client_key;
#ifdef OASIS_CARSERVICE
    /* BearSSL's certificate descriptor is non-const. The DER is read only. */
    (void)ca_file;
    int result;
    ca = (br_x509_certificate){(unsigned char *)oasis_root, sizeof(oasis_root)};
#else
    int result = decode_credentials(s, ca_file, s->ca, sizeof(s->ca), &ca, 1, 0);
    if (result < 0) {
        debug_file_error(result);
        return L"i30 CE TLS trust CA missing, unreadable or invalid.\r\n";
    }
#endif
#ifdef OASIS_CARSERVICE
    /* The OEM clock may settle while the USB link starts. Never authorize
     * against an invented date or a time supplied by the peer. */
    if (!read_utc(&now) || now.day < 739982U) { /* 2026-01-01 UTC */
        OutputDebugStringW(L"i30 CE TLS waiting for stock UTC synchronization.\r\n");
#ifdef OASIS_A009
        /* One pre-ClientHello wait on this AOA attachment. This uses the
         * existing eight-second link budget and never resets the timer. */
        const unsigned polls = 25;
        const uint32_t began = GetTickCount();
#else
        const unsigned polls = 15;
#endif
        unsigned attempts = 0;
        do {
#ifdef OASIS_A009
            if (GetTickCount() - began >= polls * 100U) {
                attempts = polls;
                break;
            }
#endif
            Sleep(100);
            if (read_utc(&now) && now.day >= 739982U) break;
        } while (++attempts < polls);
        if (attempts == polls)
#ifdef OASIS_A009
            return L"i30 CE TLS guest UTC unavailable. Check vehicle clock and reconnect USB.\r\n";
#else
            return L"i30 CE TLS guest UTC unavailable or invalid.\r\n";
#endif
    }
#else
    if (!read_utc(&now))
        return L"i30 CE TLS guest UTC unavailable or invalid.\r\n";
#endif
#ifdef I30_DEVICE_BUILD
    s->start_day=now.day;
    s->start_second=now.second;
    s->start_tick=GetTickCount();
    Utc earliest;
    if (!client_validity(&ca,&start,&earliest) || utc_before(now,start) || utc_before(earliest,now))
        return L"i30 CE TLS trust CA outside device UTC validity.\r\n";
#endif
#ifndef OASIS_CARSERVICE
    name_size = 0U;
    pin_size = bounded_file(TLS_PATH L"i30-aare-peer-sha256.txt", pin, sizeof(pin));
    name_size = trim_line(s->peer, name_size);
    pin_size = trim_line(pin, pin_size);
    if ((name_size != 0) == (pin_size != 0) ||
        (pin_size && !parse_pin(s->pinned.expected, pin, pin_size)))
        return L"i30 CE TLS peer hostname or fingerprint configuration invalid.\r\n";
    for (unsigned i = 0; i < name_size; ++i) {
        unsigned c = (uint8_t)s->peer[i];
        if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
              (c >= '0' && c <= '9') || c == '.' || c == '-'))
            return L"i30 CE TLS peer hostname or fingerprint configuration invalid.\r\n";
    }
    s->peer[name_size] = '\0';
#endif
    int identity_count = read_credentials(s, TLS_PATH L"i30-aare-client.der",
                                          TLS_PATH L"i30-aare-client.pem",
                                          s->client_cert, sizeof(s->client_cert), s->identity, CLIENT_CHAIN_MAX, 0);
    if (identity_count < 0) {
        debug_file_error(identity_count);
        return L"i30 CE TLS head unit certificate missing, unreadable or invalid.\r\n";
    }
    br_sha256_init(&hash);
    br_sha256_update(&hash, s->identity[0].data, s->identity[0].data_len);
    br_sha256_out(&hash, digest);
    debug_fingerprint(L"i30 CE TLS loaded leaf SHA-256: ", digest);
    br_x509_decoder_init(&s->client_decoder, 0, 0);
    br_x509_decoder_push(&s->client_decoder, s->identity[0].data, s->identity[0].data_len);
    debug_number(L"i30 CE TLS head unit certificate decoder result: ", br_x509_decoder_last_error(&s->client_decoder));
    key = br_x509_decoder_get_pkey(&s->client_decoder);
    if (!key || key->key_type != BR_KEYTYPE_RSA)
        return L"i30 CE TLS head unit certificate missing, unreadable or invalid.\r\n";
    if (!client_validity(&s->identity[0], &start, &end))
        return L"i30 CE TLS head unit certificate validity field invalid.\r\n";
    if (utc_before(now, start))
        return L"i30 CE TLS head unit certificate is not yet valid at guest UTC.\r\n";
    if (utc_before(end, now))
        return L"i30 CE TLS head unit certificate expired at guest UTC.\r\n";
#ifdef I30_DEVICE_BUILD
    for (int i=0; i<identity_count; ++i) {
        if (!client_validity(&s->identity[i],&start,&end) || utc_before(now,start) || utc_before(end,now))
            return L"i30 CE TLS identity outside device UTC validity.\r\n";
        if (utc_before(end,earliest)) earliest=end;
    }
    s->end_day=earliest.day;
    s->end_second=earliest.second;
#endif
#ifdef OASIS_ENROLLED
#ifdef OASIS_CARSERVICE
    if (memcmp(digest,oasis_client,32))
#else
    if (memcmp(digest,oasis_client,32) || !pin_size || memcmp(s->pinned.expected,oasis_peer,32))
#endif
        return L"i30 CE TLS device enrollment mismatch.\r\n";
    br_sha256_init(&hash);
    br_sha256_update(&hash,ca.data,ca.data_len);
    br_sha256_out(&hash,digest);
    if (memcmp(digest,oasis_ca,32))
        return L"i30 CE TLS device trust anchor mismatch.\r\n";
#endif
    result = read_credentials(s, TLS_PATH L"i30-aare-client-key.der",
                              TLS_PATH L"i30-aare-client-key.pem",
                              s->key_der, sizeof(s->key_der), &key_file, 1, 1);
    if (result < 0) {
        debug_file_error(result);
        return L"i30 CE TLS head unit RSA key missing, unreadable or invalid.\r\n";
    }
    br_skey_decoder_init(&s->identity_key);
    br_skey_decoder_push(&s->identity_key, key_file.data, key_file.data_len);
    client_key = br_skey_decoder_get_rsa(&s->identity_key);
    if (!client_key)
        return L"i30 CE TLS head unit RSA key missing, unreadable or invalid.\r\n";
    if (!matches_key(&key->key.rsa, client_key, (Der){key_file.data, key_file.data_len}))
        return L"i30 CE TLS head unit certificate and RSA key do not match.\r\n";
    if (!client_chain_valid(s, (unsigned)identity_count, now))
        return L"i30 CE TLS head unit certificate chain invalid.\r\n";
    s->dn_size = 0;
    br_x509_decoder_init(&s->cert, append_dn, s);
    br_x509_decoder_push(&s->cert, ca.data, ca.data_len);
    debug_number(L"i30 CE TLS trust CA decoder result: ", br_x509_decoder_last_error(&s->cert));
    key = br_x509_decoder_get_pkey(&s->cert);
    Der ca_der = {ca.data, ca.data_len}, ca_sequence;
    if (!key || !br_x509_decoder_isCA(&s->cert) || !s->dn_size || s->dn_size > sizeof(s->dn) ||
        !der_read(&ca_der, 0x30, &ca_sequence) || ca_der.length)
        return L"i30 CE TLS trust CA missing, unreadable or invalid.\r\n";
    s->anchor = (br_x509_trust_anchor){{s->dn, s->dn_size}, BR_X509_TA_CA, *key};
    br_ssl_client_init_full(&s->client, &s->validation, &s->anchor, 1);
#ifdef OASIS_CARSERVICE
    {
        s->pinned.leaf_der = s->encoded;
        s->pinned.capacity = sizeof(s->encoded);
#else
    if (pin_size) {
#endif
#ifndef OASIS_ENROLLED
        br_sha256_init(&hash);
        br_sha256_update(&hash, ca.data, ca.data_len);
        br_sha256_out(&hash, digest);
        debug_fingerprint(L"i30 CE TLS trust anchor SHA-256: ", digest);
        debug_fingerprint(L"i30 CE TLS expected phone leaf SHA-256: ", s->pinned.expected);
#endif
#ifdef I30_DEVICE_BUILD
        /* Client-chain checking has finished. The live trust anchor uses
         * s->cert, not client_decoder. No extra DER buffer or key copy. */
        s->pinned.dates = &s->client_decoder;
#endif
        s->pinned.vtable = &pinned_chain;
        s->pinned.chain = &s->validation.vtable;
        br_ssl_engine_set_x509(&s->client.eng, &s->pinned.vtable);
    }
    br_ssl_client_set_single_rsa(&s->client, s->identity, (unsigned)identity_count, client_key,
                                 br_rsa_pkcs1_sign_get_default());
    br_ssl_engine_set_versions(&s->client.eng, BR_TLS12, BR_TLS12);
    br_ssl_engine_set_buffer(&s->client.eng, s->io, sizeof(s->io), 1);
    br_x509_minimal_set_time(&s->validation, now.day, now.second);
    if (!CeGenRandom(sizeof(seed), seed))
        return L"i30 CE TLS secure randomness unavailable.\r\n";
    br_ssl_engine_inject_entropy(&s->client.eng, seed, sizeof(seed));
    for (unsigned i = 0; i < sizeof(seed); ++i)
        ((volatile uint8_t *)seed)[i] = 0;
#ifdef OASIS_CARSERVICE
    if (!br_ssl_client_reset(&s->client, 0, 0)) {
#else
    if (!br_ssl_client_reset(&s->client, pin_size ? 0 : s->peer, 0)) {
#endif
        debug_number(L"i30 CE TLS BearSSL error: ", br_ssl_engine_last_error(&s->client.eng));
        return L"i30 CE TLS client initialization failed.\r\n";
    }
    return 0;
}

#if I30_LOCAL_MTLS_TEST
#if I30_CUSTOM_PEER_VALIDATION
static const CE_WCHAR *configure_local_test(Session *s) __attribute__((unused));
#endif
static const CE_WCHAR *configure_local_test(Session *s)
{
    uint8_t seed[32];
    OutputDebugStringW(L"i30 CE TLS profile: LOCAL_MTLS_TEST.\r\n");
    br_ssl_client_init_full(&s->client, &s->validation, 0, 0);
    br_x509_knownkey_init_rsa(&s->test_server_validation, &I30_TEST_SERVER_KEY, BR_KEYTYPE_SIGN);
    br_ssl_engine_set_x509(&s->client.eng, &s->test_server_validation.vtable);
    br_ssl_client_set_single_rsa(&s->client, I30_TEST_CLIENT_CHAIN, (size_t)I30_TEST_CLIENT_CHAIN_LEN,
                                 &I30_TEST_CLIENT_KEY, br_rsa_pkcs1_sign_get_default());
    br_ssl_engine_set_versions(&s->client.eng, BR_TLS12, BR_TLS12);
    br_ssl_engine_set_buffer(&s->client.eng, s->io, sizeof(s->io), 1);
    if (!CeGenRandom(sizeof(seed), seed))
        return L"i30 CE TLS test randomness unavailable.\r\n";
    br_ssl_engine_inject_entropy(&s->client.eng, seed, sizeof(seed));
    for (unsigned i = 0; i < sizeof(seed); ++i)
        ((volatile uint8_t *)seed)[i] = 0;
    if (!br_ssl_client_reset(&s->client, 0, 0)) {
        debug_number(L"i30 CE TLS local test BearSSL error: ", br_ssl_engine_last_error(&s->client.eng));
        return L"i30 CE TLS local test initialization failed.\r\n";
    }
    return 0;
}
#endif

#if I30_CUSTOM_PEER_VALIDATION
static const CE_WCHAR *configure_custom(Session *s)
{
    uint8_t seed[32];
    Utc now;
    const br_x509_trust_anchor *anchor = 0;
    size_t anchors = 0;
    (void)now;

#if I30_CUSTOM_PEER_POLICY == I30_CUSTOM_POLICY_REGISTERED_KEY
    OutputDebugStringW(L"i30 CE TLS profile: CUSTOM_PEER_VALIDATION REGISTERED_KEY.\r\n");
#elif I30_CUSTOM_PEER_POLICY == I30_CUSTOM_POLICY_CA_CHAIN
    OutputDebugStringW(L"i30 CE TLS profile: CUSTOM_PEER_VALIDATION CA_CHAIN.\r\n");
    if (!read_utc(&now))
        return L"i30 CE TLS guest UTC unavailable or invalid.\r\n";
    anchor = &I30_TEST_CA_ANCHOR;
    anchors = 1;
#elif I30_CUSTOM_PEER_POLICY == I30_CUSTOM_POLICY_ACCEPT_ANY
    (void)I30_PEER_ACCEPT_ANY;
    OutputDebugStringW(L"i30 CE TLS profile: CUSTOM_PEER_VALIDATION ACCEPT_ANY.\r\n");
    I30_TLS_DIAG(L"I30_TLS_DIAG policy=ACCEPT_ANY\r\n");
#else
    OutputDebugStringW(L"i30 CE TLS profile: CUSTOM_PEER_VALIDATION EXTRACT_ONLY.\r\n");
    I30_TLS_DIAG(L"I30_TLS_DIAG policy=EXTRACT_ONLY\r\n");
#endif
    br_ssl_client_init_full(&s->client, &s->validation, anchor, anchors);
#if I30_CUSTOM_PEER_POLICY == I30_CUSTOM_POLICY_CA_CHAIN
    br_x509_minimal_set_time(&s->validation, now.day, now.second);
    s->custom.chain = &s->validation.vtable;
#endif
    s->custom.vtable = &custom_validator;
    br_ssl_engine_set_x509(&s->client.eng, &s->custom.vtable);
    br_ssl_client_set_single_rsa(&s->client, I30_TEST_CLIENT_CHAIN, (size_t)I30_TEST_CLIENT_CHAIN_LEN,
                                 &I30_TEST_CLIENT_KEY, br_rsa_pkcs1_sign_get_default());
    br_ssl_engine_set_versions(&s->client.eng, BR_TLS12, BR_TLS12);
    br_ssl_engine_set_buffer(&s->client.eng, s->io, sizeof(s->io), 1);
    if (!CeGenRandom(sizeof(seed), seed))
        return L"i30 CE TLS custom test randomness unavailable.\r\n";
    br_ssl_engine_inject_entropy(&s->client.eng, seed, sizeof(seed));
    for (unsigned i = 0; i < sizeof(seed); ++i)
        ((volatile uint8_t *)seed)[i] = 0;
    if (!br_ssl_client_reset(&s->client, 0, 0)) {
        debug_number(L"i30 CE TLS custom validation BearSSL error: ", br_ssl_engine_last_error(&s->client.eng));
        return L"i30 CE TLS custom validation initialization failed.\r\n";
    }
    return 0;
}
#endif

static int read_exact(const I30Link *link, uint8_t *bytes, unsigned length)
{
    while (length) {
        int read = link->read(link->context, bytes, length);
        if (read <= 0 || (unsigned)read > length)
            return 0;
        bytes += read;
        length -= (unsigned)read;
    }
    return 1;
}

static int send_record(Session *s, const I30Link *link, const uint8_t *data, size_t length)
{
    unsigned size = (unsigned)length + 2U;
    if (!length || size > TLS_FRAME_MAX)
        return 0;
    s->wire[0] = 0;
    s->wire[1] = 3; /* First and last, plaintext control channel. */
    s->wire[2] = (uint8_t)(size >> 8);
    s->wire[3] = (uint8_t)size;
    s->wire[4] = 0;
    s->wire[5] = TLS_MESSAGE;
    memcpy(s->wire + 6, data, length);
    return link->write(link->context, s->wire, size + 4U) == (int)(size + 4U);
}

static int receive_handshake_frame(Session *s, const I30Link *link, int first)
{
    uint8_t header[4];
    if (!read_exact(link, header, sizeof(header)))
        return 0;
    unsigned flags = header[1], size = ((unsigned)header[2] << 8) | header[3];
    if (header[0] || flags > 3U || ((flags & 1U) != 0) != first || !size || size > TLS_FRAME_MAX)
        return -1;
    if (first) {
        unsigned total = size;
        if (!(flags & 2U)) {
            if (!read_exact(link, header, sizeof(header)))
                return 0;
            total = ((unsigned)header[0] << 24) | ((unsigned)header[1] << 16) |
                    ((unsigned)header[2] << 8) | header[3];
            if (total <= size)
                return -1;
        }
        if (total <= 2U || total > TLS_MESSAGE_MAX)
            return -1;
        s->message_remaining = total;
    }
    if (size > s->message_remaining || ((flags & 2U) != 0) != (size == s->message_remaining))
        return -1;
    s->message_remaining -= size;
    s->fragment_remaining = size;
    return 1;
}

static int receive_record(Session *s, const I30Link *link, uint8_t *data, size_t capacity)
{
    if (!s->fragment_remaining) {
        int first = !s->message_remaining;
        int status = receive_handshake_frame(s, link, first);
        if (status <= 0)
            return status;
        if (first) {
            /* Only the logical message starts with a message ID. It can span fragments. */
            uint8_t code[2];
            for (unsigned i = 0; i < sizeof(code); ++i) {
                if (!s->fragment_remaining) {
                    status = receive_handshake_frame(s, link, 0);
                    if (status <= 0)
                        return status;
                }
                if (!read_exact(link, code + i, 1))
                    return 0;
                --s->fragment_remaining;
            }
            if (code[0] || code[1] != TLS_MESSAGE)
                return -1;
            if (!s->fragment_remaining) {
                status = receive_handshake_frame(s, link, 0);
                if (status <= 0)
                    return status;
            }
        }
    }
    if (capacity > s->fragment_remaining)
        capacity = s->fragment_remaining;
    if (!capacity || !read_exact(link, data, (unsigned)capacity))
        return 0;
    s->fragment_remaining -= (unsigned)capacity;
    return (int)capacity;
}

#ifdef OASIS_STAGE64
#ifndef OASIS_FUSION58
#error PC fusion markers only
#endif
extern void o50(unsigned, unsigned, unsigned, unsigned);
#endif

static int secure_write(Session *s, const I30Link *link, unsigned channel, unsigned flags,
                        const uint8_t *message, unsigned length)
{
    br_ssl_engine_context *engine = &s->client.eng;
    size_t capacity;
    uint8_t *app = br_ssl_engine_sendapp_buf(engine, &capacity);
    if (!app || length > capacity)
        return 0;
    memcpy(app, message, length);
    br_ssl_engine_sendapp_ack(engine, length);
    br_ssl_engine_flush(engine, 0);
    uint8_t *record = br_ssl_engine_sendrec_buf(engine, &capacity);
    if (!record || !capacity || capacity > TLS_FRAME_MAX)
        return 0;
    s->wire[0] = (uint8_t)channel;
    s->wire[1] = (uint8_t)(11U | flags); /* First, last and encrypted. */
    s->wire[2] = (uint8_t)(capacity >> 8);
    s->wire[3] = (uint8_t)capacity;
    memcpy(s->wire + 4, record, capacity);
#if I30_AA_DIAGNOSTICS
    aa_diag_message(s, 1, channel, flags, message, length);
    debug_number(L"I30_AA_DIAG tls_tx_record_len=", (uint32_t)capacity);
    debug_number(L"I30_AA_DIAG tls_tx_expected=", (uint32_t)capacity + 4U);
#endif
#ifdef OASIS_STAGE64
    o50(71,channel,capacity,length);
#endif
    int written = link->write(link->context, s->wire, (unsigned)capacity + 4U);
#if I30_AA_DIAGNOSTICS
    debug_number(L"I30_AA_DIAG tls_tx_actual=", written < 0 ? 0U : (uint32_t)written);
#endif
    if (written != (int)capacity + 4)
        return 0;
    br_ssl_engine_sendrec_ack(engine, capacity);
    unsigned error = br_ssl_engine_last_error(engine);
#if I30_AA_DIAGNOSTICS
    debug_number(L"I30_AA_DIAG tls_tx_bearssl_error=", error);
#endif
    return error == 0;
}

static int secure_read_header(Session *s, const I30Link *link, unsigned *channel, unsigned *flags,
                              unsigned *total, I30ReadPoll poll, void *poll_context)
{
    uint8_t header[4];
#if !I30_AA_DIAGNOSTICS
    (void)s;
#endif
    if (poll && link->poll_read)
        link->poll_read(link->context, poll, poll_context);
    int received = read_exact(link, header, sizeof(header));
    if (poll && link->poll_read)
        link->poll_read(link->context, 0, 0);
    if (!received) {
#if I30_AA_DIAGNOSTICS
        aa_diag_rx_fragment(s, 0xffffffffU, 0U, 0U, 0U, 0U, 1U);
#endif
        return -1;
    }
    if ((header[1] & 0xf8U) != 8U) {
        debug_number(L"i30 CE protected AAP header flags rejected: ", header[1]);
#if I30_AA_DIAGNOSTICS
        aa_diag_rx_fragment(s, header[0], header[1], 0U, 0U, 0U, 2U);
#endif
        return -1;
    }
    *channel = header[0];
    *flags = header[1] & 7U;
    const unsigned length = ((unsigned)header[2] << 8) | header[3];
    if (!length || length > TLS_FRAME_MAX) {
#if I30_AA_DIAGNOSTICS
        aa_diag_rx_fragment(s, *channel, *flags, length, 0U, 0U, 3U);
#endif
        return -1;
    }
    *total = 0;
    if ((*flags & 3U) == 1U) {
        if (!read_exact(link, header, sizeof(header))) {
#if I30_AA_DIAGNOSTICS
            aa_diag_rx_fragment(s, *channel, *flags, length, 0U, 0U, 4U);
#endif
            return -1;
        }
        *total = ((unsigned)header[0] << 24) | ((unsigned)header[1] << 16) |
                 ((unsigned)header[2] << 8) | header[3];
        if (*total < 2U) {
#if I30_AA_DIAGNOSTICS
            aa_diag_rx_fragment(s, *channel, *flags, length, 0U, 0U, 5U);
#endif
            return -1;
        }
    }
    return (int)length;
}

static int secure_read_payload(Session *s, const I30Link *link, unsigned channel, unsigned flags,
                               unsigned length, uint8_t *output, unsigned limit)
{
    br_ssl_engine_context *engine = &s->client.eng;
    unsigned decoded = 0;
    size_t capacity;
#if I30_AA_DIAGNOSTICS
    const unsigned wire_len = length;
    unsigned record_bytes = 0;
#else
    (void)channel;
    (void)flags;
#endif
#ifdef OASIS_PCM_WINDOW
    /* AAP channel is a scheduling hint only. Keep the transport, record
     * boundaries, BearSSL verification and AAP credit policy unchanged. */
    I30Link pcm;
    if (link->read_pcm && (channel == I30_PROJECTION_AUDIO_CHANNEL ||
#ifdef OASIS_LEAD89
#if !defined(OASIS_STAGE64) || !defined(OASIS_ENROLLED) || !defined(I30_DEVICE_BUILD) || I30_LOCAL_MTLS_TEST || I30_CUSTOM_PEER_VALIDATION
#error lead89 requires authenticated virtual CE
#endif
                           /* No extra TLS consumer or credit. Use the existing
                            * single packet IN only on a final video fragment. */
                           (channel == I30_PROJECTION_VIDEO_CHANNEL && (flags & 2U)) ||
#endif
                           channel == I30_PROJECTION_GUIDANCE_CHANNEL)) {
        pcm = *link;
        pcm.read = link->read_pcm;
        link = &pcm;
    }
#endif
    while (length) {
        uint8_t *record = br_ssl_engine_recvrec_buf(engine, &capacity);
        if (!record || !capacity) {
#if I30_AA_DIAGNOSTICS
            aa_diag_rx_fragment(s, channel, flags, wire_len, record_bytes, decoded, 6U);
#endif
            return -1;
        }
        if (capacity > length)
            capacity = length;
        if (!read_exact(link, record, (unsigned)capacity)) {
#if I30_AA_DIAGNOSTICS
            aa_diag_rx_fragment(s, channel, flags, wire_len, record_bytes, decoded, 7U);
#endif
            return -1;
        }
#if I30_AA_DIAGNOSTICS
        record_bytes += (unsigned)capacity;
#endif
#ifdef OASIS_STAGE64
        o50(68,channel,capacity,length);
#endif
        I30_STAGE_BEGIN(tls_tick, s->diag);
        br_ssl_engine_recvrec_ack(engine, capacity);
        length -= (unsigned)capacity;
        uint8_t *app = br_ssl_engine_recvapp_buf(engine, &capacity);
        I30_STAGE_END(tls_tick, s->diag, tls_ms);
        I30_FIELD_COUNT(s->diag, stages.tls_chunks, 1);
        if (app) {
            if (capacity > limit - decoded) {
#if I30_AA_DIAGNOSTICS
                aa_diag_rx_fragment(s, channel, flags, wire_len, record_bytes, decoded, 8U);
#endif
                return -1;
            }
            I30_STAGE_BEGIN(copy_tick, s->diag);
            memcpy(output + decoded, app, capacity);
            I30_STAGE_END(copy_tick, s->diag, copy_ms);
            I30_FIELD_COUNT(s->diag, stages.copy_bytes, capacity);
            decoded += capacity;
            br_ssl_engine_recvapp_ack(engine, capacity);
#ifdef OASIS_STAGE64
            o50(69,channel,capacity,length);
#endif
        }
    }
    unsigned error = br_ssl_engine_last_error(engine);
    if (error) {
        debug_number(L"i30 CE protected AAP BearSSL error: ", error);
#if I30_AA_DIAGNOSTICS
        aa_diag_rx_fragment(s, channel, flags, wire_len, record_bytes, decoded, 9U);
#endif
        return -1;
    }
    if (!decoded) {
#if I30_AA_DIAGNOSTICS
        aa_diag_rx_fragment(s, channel, flags, wire_len, record_bytes, decoded, 10U);
#endif
        return -1;
    }
#if I30_AA_DIAGNOSTICS
    aa_diag_rx_fragment(s, channel, flags, wire_len, record_bytes, decoded, 0U);
#endif
    return (int)decoded;
}

#ifdef I30_NATIVE_VIDEO
enum { VIDEO_MESSAGE_LIMIT = I30_VIDEO_INPUT_LIMIT + 10U };

static uint8_t *video_message(Session *s)
{
    return s->video_buffer ? s->video_buffer + I30_AU_HEAD : 0;
}

static int reserve_video_message(Session *s, unsigned size)
{
    if (size <= s->video_capacity)
        return 1;
#ifdef OASIS_DEV49
    /* Round the compressed data, not its AAP timestamp/header. Oversize
     * messages must still be authenticated and assembled in full, but
     * the decoder cannot consume them, so don't double the allocation. */
    unsigned capacity = 16384U;
    while (capacity + 10U < size && capacity < I30_SCALAR_PACKET_LIMIT)
        capacity *= 2U;
    capacity = capacity + 10U < size ? size : capacity + 10U;
#else
    unsigned capacity = s->video_capacity ? s->video_capacity : 16384U;
    while (capacity < size)
        capacity *= 2U;
    if (capacity > VIDEO_MESSAGE_LIMIT)
        capacity = VIDEO_MESSAGE_LIMIT;
#endif
    /* Only grow before the first fragment. The previous message was consumed. */
    if (s->video_buffer)
        LocalFree(s->video_buffer);
    s->video_buffer = LocalAlloc(0, I30_AU_HEAD + capacity + I30_AU_TAIL);
    s->video_capacity = s->video_buffer ? capacity : 0;
    return s->video_buffer != 0;
}
#endif

static int secure_read(Session *s, const I30Link *link, unsigned *channel, unsigned *flags,
                       int allow_media, uint8_t **message, I30ReadPoll poll, void *poll_context)
{
#ifndef I30_NATIVE_VIDEO
    (void)allow_media;
#endif
    for (;;) {
        unsigned raw, total;
        int wire_size = secure_read_header(s, link, channel, &raw, &total, poll, poll_context);
        if (wire_size <= 0)
            return -1;
        ProtectedMessage *pending = &s->control_rx;
        uint8_t *output = s->control;
        unsigned limit = sizeof(s->control);
        if (*channel != 0) {
#ifdef I30_NATIVE_VIDEO
            if (!allow_media)
                return -1;
            if (*channel == I30_PROJECTION_VIDEO_CHANNEL) {
                pending = &s->video_rx;
                output = video_message(s);
                limit = VIDEO_MESSAGE_LIMIT;
            } else if (*channel == I30_PROJECTION_INPUT_CHANNEL) {
                pending = &s->input_rx;
                output = s->input;
                limit = sizeof(s->input);
#ifdef I30_PROJECTION_NIGHT_SENSOR
            } else if (*channel == I30_PROJECTION_SENSOR_CHANNEL) {
                pending = &s->sensor_rx;
                output = s->sensor;
                limit = sizeof(s->sensor);
#endif
#ifdef I30_CE_WAVE_NATIVE
            } else if (*channel == I30_PROJECTION_AUDIO_CHANNEL) {
                pending = &s->audio_rx;
#ifdef OASIS_DEV48
                output = s->audio_slots[0];
                if (!output) return -1;
#else
                output = s->audio;
#endif
                limit = sizeof(s->audio);
#endif
#ifdef I30_SHARED_AUDIO
            } else if (*channel == I30_PROJECTION_GUIDANCE_CHANNEL) {
                pending = &s->guidance_rx;
#ifdef OASIS_DEV48
                output = s->audio_slots[1];
                if (!output) return -1;
#else
                output = s->guidance;
#endif
                limit = sizeof(s->guidance);
#endif
#ifdef I30_CE_WAVE_CAPTURE
            } else if (*channel == I30_PROJECTION_MIC_CHANNEL) {
                pending = &s->microphone_rx;
                output = s->microphone;
                limit = sizeof(s->microphone);
#endif
            } else {
                return -1;
            }
#else
            return -1;
#endif
        }
        int first = (raw & 1U) != 0, last = (raw & 2U) != 0;
        unsigned message_flags = raw & 4U;
        if (first ? pending->total != 0 : !pending->total || pending->flags != message_flags)
            return -1;
        unsigned declared = first ? total : pending->total;
        if (declared > limit || (declared && pending->used >= declared))
            return -1;
        unsigned remaining = (declared ? declared : limit) - pending->used;
        if (remaining > (unsigned)wire_size)
            remaining = (unsigned)wire_size;
        uint8_t *fragment;
#ifdef I30_NATIVE_VIDEO
        /* Do not allocate on the strength of an unauthenticated AAP length.
         * Only stage a first video fragment when the existing buffer cannot hold it. */
        if (pending == &s->video_rx && first &&
            (declared ? declared : remaining) > s->video_capacity)
            fragment = s->wire;
        else
#endif
            fragment = output + pending->used;
#ifdef OASIS_EDGE65
/* build_ff10 uses the strict device authentication profile only in
 * this translation unit. Require the enrolled PC timing harness too. */
#if !defined(OASIS_STAGE64) || !defined(OASIS_ENROLLED) || !defined(I30_DEVICE_BUILD) || I30_LOCAL_MTLS_TEST || I30_CUSTOM_PEER_VALIDATION
#error Video boundary trial is PC-only
#endif
        /* The next body can occupy many USB requests with the TLS record
         * borrowed. Retire previous work here, before taking that pointer.
         * Don't act on unverified DATA, change focus or credit this header. */
        if (pending == &s->video_rx && first && wire_size > 512 && poll) {
            o50(83,3,wire_size,0);
            if (!poll(poll_context)) return -1;
        }
#endif
#ifdef OASIS_PUBLISH66
#if !defined(OASIS_STAGE64) || !defined(OASIS_ENROLLED) || !defined(I30_DEVICE_BUILD) || I30_LOCAL_MTLS_TEST || I30_CUSTOM_PEER_VALIDATION
#error Isolated enrolled PC profile required
#endif
        /* The ordinary poll can transmit. Never install it for a borrowed
         * BearSSL record. This callback may ONLY publish a prior PCM slot. */
        extern I30ReadPoll i30_body_poll66(I30ReadPoll, void *);
        I30ReadPoll body66 = i30_body_poll66(poll,poll_context);
        if (body66 && link->poll_read) {
            o50(88,*channel,wire_size,0);
            link->poll_read(link->context,body66,poll_context);
        }
#endif
        int size = secure_read_payload(s, link, *channel, raw, (unsigned)wire_size, fragment, remaining);
#ifdef OASIS_PUBLISH66
        if (body66 && link->poll_read) {
            link->poll_read(link->context,0,0);
            o50(89,*channel,wire_size,size);
        }
#endif
        if (size <= 0)
            return -1;
        if (first) {
            pending->total = last ? (unsigned)size : total;
            pending->flags = message_flags;
            if (pending->total < 2U)
                return -1;
#ifdef I30_NATIVE_VIDEO
            if (fragment == s->wire) {
                if (!reserve_video_message(s, pending->total)) {
                    OutputDebugStringW(L"i30 CE video message allocation failed.\r\n");
                    return -1;
                }
                output = video_message(s);
                I30_STAGE_BEGIN(copy_tick, s->diag);
                memcpy(output, fragment, (unsigned)size);
                I30_STAGE_END(copy_tick, s->diag, copy_ms);
                I30_FIELD_COUNT(s->diag, stages.copy_bytes, (unsigned)size);
            }
#endif
        }
        pending->used += (unsigned)size;
        if (last != (pending->used == pending->total))
            return -1;
#ifdef I30_NATIVE_VIDEO
        /* A busy pipe can complete every read without running the wait hook.
         * Yield at authenticated video fragment boundaries only, after BearSSL
         * released the record and any scratch bytes moved into video_buffer.
         * This does not publish a picture or ACK an incomplete access unit. */
        if (!last && pending == &s->video_rx && poll && !poll(poll_context))
            return -1;
#endif
        if (last) {
            unsigned decoded = pending->used;
            pending->used = pending->total = 0;
            *flags = message_flags;
            *message = output;
#if I30_AA_DIAGNOSTICS
            aa_diag_message(s, 0, *channel, message_flags, output, decoded);
#endif
            return (int)decoded;
        }
    }
}

#ifdef I30_NATIVE_VIDEO
typedef struct MediaLink {
    Session *session;
    const I30Link *link;
    void (*presented)(void *);
} MediaLink;

#include "experiments/ce_audio50.h"
#ifdef OASIS_AUDIO50
/* PC monitor hook. Only scalar event fields cross this boundary. */
__attribute__((naked,noipa))
void o50(unsigned type __attribute__((unused)), unsigned channel __attribute__((unused)),
         unsigned value __attribute__((unused)), unsigned length __attribute__((unused)))
{
    __asm__ volatile ("mov r12,r12\n mov r10,r10\n mov r11,r11\n bx lr");
}
#endif

static int send_media(void *context, unsigned channel, unsigned flags, const uint8_t *message, unsigned length)
{
    MediaLink *media = context;
#ifdef OASIS_STAGE64
    o50(70,channel,length>=2 ? message[0]*256u+message[1] : 0,length);
#endif
    int ok = secure_write(media->session, media->link, channel, flags, message, length);
#ifdef OASIS_AUDIO50
    if (length >= 2) {
        unsigned id = message[0] * 256u + message[1];
        unsigned field = length >= 4 && (id == 19 || id == 0x8008) ? message[3] : 0;
        o50(ok ? 2 : 3, channel, id, field);
    }
#endif
    return ok;
}

static int receive_media(void *context, unsigned *channel, unsigned *flags, uint8_t **message,
                         I30ReadPoll poll, void *poll_context)
{
    MediaLink *media = context;
    int n = secure_read(media->session, media->link, channel, flags, 1, message, poll, poll_context);
#ifdef OASIS_AUDIO50
    if (n >= 2) {
        unsigned id = (*message)[0] * 256u + (*message)[1];
        o50(1, *channel, id, n);
        if (n >= 4 && (*message)[2] == 8 && (id == 18 || id == 0x8000 || id == 0x8007))
            o50(4, *channel, id, (*message)[3]);
    }
#endif
    return n;
}

#if defined(I30_WORKER_EXCHANGE) || defined(OASIS_DEV48)
static int exchange_media(void *context, uint8_t *message, unsigned length,
                          uint8_t **spare, unsigned *capacity)
{
    Session *s = ((MediaLink *)context)->session;
    /* Only secure_read can publish complete, authenticated media. Do not
     * exchange control/scratch storage or an assembly in progress. */
    if (!message || message != video_message(s) || length > s->video_capacity ||
        s->video_rx.used || s->video_rx.total || *spare == s->video_buffer ||
        (*spare != 0) != (*capacity != 0) || *capacity > VIDEO_MESSAGE_LIMIT)
        return 0;
    uint8_t *base = s->video_buffer;
    unsigned ready = s->video_capacity;
    s->video_buffer = *spare;
    s->video_capacity = *capacity;
    *spare = base;
    *capacity = ready;
    return 1;
}
#endif

static void present_media(void *context)
{
    MediaLink *media = context;
    media->presented(media->link->context);
}
#endif

#ifdef I30_UI_CONFIG_DISCOVERY
/* Add VideoConfiguration.ui_config (field 11) to the verified service bytes.
 * Length prefixes here are one-byte varints, so refuse an experiment payload
 * that can no longer be represented in that form. */
static unsigned append_discovery_uiconfig(uint8_t *service, unsigned length, unsigned capacity)
{
    enum { INSERT_OFFSET = 17 };
    I30UiConfig config;
    uint8_t ui[96];
    unsigned ui_size, delta;
    if (length < INSERT_OFFSET || service[0] != 0x0a || service[4] != 0x1a ||
        service[8] != 0x22 || service[9] != 7U)
        return 0;
    i30_uiconfig_experiment_default(&config);
    ui_size = i30_uiconfig_encode_ui(ui, sizeof(ui), &config);
    if (!ui_size || ui_size >= 128U)
        return 0;
    delta = 2U + ui_size;
    if (length + delta > capacity || (unsigned)service[1] + delta >= 128U ||
        (unsigned)service[5] + delta >= 128U || (unsigned)service[9] + delta >= 128U)
        return 0;
    memmove(service + INSERT_OFFSET + delta, service + INSERT_OFFSET, length - INSERT_OFFSET);
    service[INSERT_OFFSET] = 0x5a; /* field 11, wire type 2 */
    service[INSERT_OFFSET + 1U] = (uint8_t)ui_size;
    memcpy(service + INSERT_OFFSET + 2U, ui, ui_size);
    service[1] = (uint8_t)(service[1] + delta);
    service[5] = (uint8_t)(service[5] + delta);
    service[9] = (uint8_t)(service[9] + delta);
    return length + delta;
}
#endif

static int discover(Session *s, const I30Link *link, void (*start_video)(void *),
                    void (*video_presented)(void *), struct I30FieldDiag *diag)
{
    static const uint8_t verified[] = {0, 3, 0, 4, 0, 4, 8, 0}; /* AuthResponse(status=0). */
    /* ServiceDiscoveryResponse with GD13MY identity and no advertised media channels. */
    static const uint8_t identity[] = {0, 6, 0x72, 3, 'i', '3', '0', 0x8a, 1, 25,
        0x2a, 7, 'H', 'y', 'u', 'n', 'd', 'a', 'i', 0x32, 6, 'G', 'D', '1', '3', 'M', 'Y',
        0x42, 6, '0', '0', '.', '0', '6', '1'};
    static const uint8_t disconnect[] = {0, BYEBYE_REQUEST, 8, 1};
    unsigned channel, flags;
    uint8_t *message;
    if (link->write(link->context, verified, sizeof(verified)) != (int)sizeof(verified))
        return 0;
    OutputDebugStringW(L"i30 CE Android Auto AUTH_COMPLETE sent.\r\n");
#if I30_AA_DIAGNOSTICS
    OutputDebugStringW(L"I30_AA_DIAG event=auth_complete_tx\r\n");
    debug_number(L"I30_AA_DIAG guest_tick=", GetTickCount());
#endif
    if (secure_read(s, link, &channel, &flags, 0, &message, 0, 0) < 2 ||
        channel || flags || message[0] || message[1] != DISCOVERY_REQUEST)
        return 0;
    OutputDebugStringW(L"i30 CE Android Auto encrypted service discovery request received.\r\n");
#if I30_AA_DIAGNOSTICS
    OutputDebugStringW(L"I30_AA_DIAG event=service_discovery_request_valid\r\n");
#endif
#ifdef I30_NATIVE_VIDEO
    CE_HANDLE surface = i30_projection_target();
    if (surface) {
        static const uint8_t video_channel[] = {0x0a, 0x0f, 8, 3, 0x1a, 11, 8, 3,
            0x22, 7, 8, 1, 16, 2, 40, 0xa0, 1};
        static const uint8_t input_channel[] = {0x0a, 12, 8, 1, 0x22, 8, 0x12, 6,
            8, 0xa0, 6, 16, 0xe0, 3}; /* TouchScreen 800 x 480, no key codes. */
        const int input = i30_projection_has_input(surface);
        int playback = 0;
        int microphone = 0;
        const int stock_focus = GetFileAttributesW(I30_AA_AARE_MODE) == UINT32_MAX;
#ifdef I30_CE_WAVE_NATIVE
        /* Keep the AAP channel contract in stock BT mode. Routing is decided
         * separately during projection, without taking the stock speaker. */
        const uint32_t preference = GetFileAttributesW(I30_AA_USB_AUDIO_PREF);
#if defined(OASIS_SW_BT90) || defined(OASIS_PC_SPLIT190)
        const uint32_t preference_error90 = preference == UINT32_MAX ? GetLastError() : 0;
#endif
        const int usb_audio = preference != UINT32_MAX && !(preference & 0x10U);
        OutputDebugStringW(usb_audio ? L"i30 CE audio route: Android Auto USB.\r\n" :
                                      L"i30 CE audio route: stock Bluetooth.\r\n");
#else
        const int usb_audio = 0;
#endif
        unsigned end = sizeof(identity);
        s->control[0] = 0;
        s->control[1] = 6;
        memcpy(s->control + 2, identity + 2, sizeof(identity) - 2);
        memcpy(s->control + end, video_channel, sizeof(video_channel));
#ifdef I30_UI_CONFIG_DISCOVERY
        {
            unsigned video_end = end + append_discovery_uiconfig(s->control + end,
                                      sizeof(video_channel), sizeof(s->control) - end);
            if (video_end == end)
                return 0;
            end = video_end;
        }
#else
        end += sizeof(video_channel);
#endif
        if (input) {
            memcpy(s->control + end, input_channel, sizeof(input_channel));
            end += sizeof(input_channel);
        }
#ifdef I30_PROJECTION_NIGHT_SENSOR
        /* SensorSourceService with the head unit's clock-based night mode. */
        static const uint8_t sensor_channel[] = {0x0a, 8, 8, I30_PROJECTION_SENSOR_CHANNEL,
            0x12, 4, 0x0a, 2, 8, I30_PROJECTION_NIGHT_MODE};
        memcpy(s->control + end, sensor_channel, sizeof(sensor_channel));
        end += sizeof(sensor_channel);
#endif
#ifdef I30_CE_WAVE_NATIVE
        /* MediaSinkService, PCM media, 48 kHz / 16-bit / two channels. */
        static const uint8_t audio_channel[] = {0x0a, 18, 8, I30_PROJECTION_AUDIO_CHANNEL,
            0x1a, 14, 8, O50_MEDIA_CODEC, 16, 3, 0x1a, 8, 8, 0x80, 0xf7, 2, 16, 16, 24, 2};
#if defined(OASIS_EXTERNAL91) || defined(OASIS_PC_SPLIT190)
#ifdef OASIS_PC_SPLIT190
#if !defined(OASIS_PC_A010_SW) || !defined(I30_DEVICE_ROUTE_STATUS) || !defined(I30_DEVICE_BUILD) || !defined(OASIS_ENROLLED) || !defined(I30_SHARED_AUDIO) || !defined(OASIS_AUDIO50) || defined(OASIS_SW_BT90) || defined(OASIS_EXTERNAL91) || I30_LOCAL_MTLS_TEST || I30_CUSTOM_PEER_VALIDATION
#error Split trial needs the isolated A010 worker with standard enrollment
#endif
#elif !defined(OASIS_SW_BT90) || !defined(I30_DEVICE_BUILD) || !defined(OASIS_ENROLLED) || !defined(I30_SHARED_AUDIO) || I30_LOCAL_MTLS_TEST || I30_CUSTOM_PEER_VALIDATION
#error PC91 needs the enrolled dual-route PC build with a real guidance output
#endif
        playback = i30_playback_query(WAVE_MAPPER) == MMSYSERR_NOERROR;
        const int guidance91 = playback;
#elif defined(I30_BT_SCREEN_ONLY)
        /* Do not offer a media sink that cannot play. The phone still
         * controls routing and may reject a display-only receiver. */
        playback = usb_audio && i30_playback_query(WAVE_MAPPER) == MMSYSERR_NOERROR;
#else
        playback = !usb_audio || i30_playback_query(WAVE_MAPPER) == MMSYSERR_NOERROR;
#endif
#ifdef OASIS_AUDIO50
#if defined(OASIS_SW_BT90) || defined(OASIS_PC_SPLIT190)
#ifdef OASIS_SW_BT90
#if !defined(OASIS_FUSION58) || !defined(OASIS_ENROLLED) || defined(I30_BT_SCREEN_ONLY) || defined(OASIS_GUIDE60)
#error PC90 requires the enrolled full channel profile
#endif
#endif
        /* The PC AAC profile used to abort discovery here on a stock
         * route. Keep the usual 4/5 service contract. Only USB requires
         * a working CE output, owns WaveOut and can advertise guidance.
         * The BT path must not turn an unreadable marker into a selection. */
        if (!playback || (!usb_audio && (preference != UINT32_MAX || preference_error90 != 2U)))
            return 0;
#else
        if (!usb_audio || !playback) return 0;
#endif
#endif
#if defined(OASIS_EXTERNAL91) || defined(OASIS_PC_SPLIT190)
        /* On the BT path the handset sends music to its A2DP peer.
         * Advertise only PCM guidance; never accept a USB media session. */
        const int media_codec = usb_audio ? O50_MEDIA_CODEC : 0;
        if (!usb_audio)
            OutputDebugStringW(L"O91 external music, PCM guidance.\r\n");
#elif defined(OASIS_GUIDE60)
#if !defined(OASIS_ENROLLED) || !defined(OASIS_FUSION58)
#error PC-only service profile
#endif
        enum { media_codec = 0 };
#else
        enum { media_codec = O50_MEDIA_CODEC };
#endif
        if (playback && media_codec) {
            memcpy(s->control + end, audio_channel, sizeof(audio_channel));
            end += sizeof(audio_channel);
        } else if (usb_audio && !playback) {
            OutputDebugStringW(L"i30 CE PCM playback format is unavailable.\r\n");
        }
#ifdef I30_SHARED_AUDIO
        /* Guidance only. System audio is deliberately not offered. */
        {
            int added = i30_trial_guidance_service(s->control + end, sizeof(s->control) - end,
#if defined(OASIS_EXTERNAL91) || defined(OASIS_PC_SPLIT190)
                                                   playback, guidance91);
#else
                                                   playback, usb_audio);
#endif
            if (added < 0) return 0;
            end += (unsigned)added;
        }
#endif
#endif
#ifdef I30_CE_WAVE_CAPTURE
        /* MediaSourceService, PCM 16 kHz / 16-bit / mono, unavailable during a call. */
        static const uint8_t mic_channel[] = {0x0a, 17, 8, I30_PROJECTION_MIC_CHANNEL,
            0x2a, 13, 8, 1, 0x12, 7, 8, 0x80, 0x7d, 16, 16, 24, 1, 24, 0};
#ifdef I30_BT_SCREEN_ONLY
        const int offer_mic = usb_audio;
#else
        const int offer_mic = 1;
#endif
        microphone = offer_mic && i30_capture_query(WAVE_MAPPER) == MMSYSERR_NOERROR;
        if (microphone) {
            memcpy(s->control + end, mic_channel, sizeof(mic_channel));
            end += sizeof(mic_channel);
        } else if (offer_mic) {
            OutputDebugStringW(L"i30 CE PCM microphone format is unavailable.\r\n");
        }
#endif
        if (!secure_write(s, link, 0, 0, s->control, end)) {
#if I30_AA_DIAGNOSTICS
            OutputDebugStringW(L"I30_AA_DIAG event=service_discovery_response_failed\r\n");
#endif
            return 0;
        }
#if I30_AA_DIAGNOSTICS
        OutputDebugStringW(L"I30_AA_DIAG event=service_discovery_response_sent\r\n");
        debug_number(L"I30_AA_DIAG guest_tick=", GetTickCount());
        debug_number(L"I30_AA_DIAG response_plain_len=", end);
#endif
        OutputDebugStringW(L"i30 CE authenticated service discovery completed.\r\n");
#ifdef OASIS_AUDIO50
        o50(5, media_codec, playback, end);
#endif
        start_video(link->context);
#ifdef I30_FIELD_ACCEL_DETAIL
        s->diag = diag;
#endif
#ifdef I30_FIELD_DIAGNOSTICS
        i30_field_event(diag, usb_audio ? "route_aa_usb" : "route_stock_bt", playback, microphone);
#endif
        MediaLink media = {s, link, video_presented};
#ifdef OASIS_DEV48
        s->audio_slots[0] = s->audio;
        s->audio_slots[1] = s->guidance;
#endif
        I30SecureChannel transport = {&media, send_media, receive_media, present_media
#if defined(I30_WORKER_EXCHANGE) || defined(OASIS_DEV48)
                                      , exchange_media
#endif
#ifdef OASIS_DEV48
                                      , s->audio_slots
#endif
        };
        if (!i30_projection_video(&transport, surface, input, playback, microphone, usb_audio, stock_focus, diag))
            OutputDebugStringW(L"i30 CE projection released the display.\r\n");
#ifdef OASIS_DEV48
        s->audio_slots[0] = s->audio_slots[1] = 0;
#endif
        return 1;
    }
#endif
    (void)start_video;
    (void)video_presented;
    (void)diag;
    if (!secure_write(s, link, 0, 0, identity, sizeof(identity)))
        return 0;
    OutputDebugStringW(L"i30 CE authenticated service discovery completed.\r\n");
    if (secure_write(s, link, 0, 0, disconnect, sizeof(disconnect)))
        secure_read(s, link, &channel, &flags, 0, &message, 0, 0);
    return 1;
}

static const CE_WCHAR *handshake_error(Session *s)
{
    unsigned error = br_ssl_engine_last_error(&s->client.eng);
    debug_number(L"i30 CE TLS BearSSL error: ", error);
#if I30_DIAG_CERTS
    debug_number(L"I30_TLS_DIAG tls.bearssl_error=", error);
#endif
    if (error >= BR_ERR_RECV_FATAL_ALERT && error < BR_ERR_SEND_FATAL_ALERT) {
        const unsigned alert = error - BR_ERR_RECV_FATAL_ALERT;
        debug_number(L"i30 CE TLS peer fatal alert: ", alert);
#if I30_DIAG_CERTS
        I30_TLS_DIAG(L"I30_TLS_DIAG tls.alert_direction=receive\r\n");
        debug_number(L"I30_TLS_DIAG tls.alert_type=", alert);
#endif
        if (alert == 48) /* TLS unknown_ca */
            return L"i30 CE TLS phone rejected the head unit certificate chain (unknown CA).\r\n";
        return L"i30 CE TLS phone sent a fatal alert.\r\n";
    }
    if (error >= BR_ERR_SEND_FATAL_ALERT) {
        debug_number(L"i30 CE TLS local fatal alert: ", error - BR_ERR_SEND_FATAL_ALERT);
#if I30_DIAG_CERTS
        I30_TLS_DIAG(L"I30_TLS_DIAG tls.alert_direction=send\r\n");
        debug_number(L"I30_TLS_DIAG tls.alert_type=", error - BR_ERR_SEND_FATAL_ALERT);
#endif
    }
    if (error == BR_ERR_X509_EXPIRED || error == BR_ERR_X509_TIME_UNKNOWN)
        return L"i30 CE TLS phone certificate rejected at guest UTC.\r\n";
    if (error == BR_ERR_X509_BAD_SERVER_NAME)
        return L"i30 CE TLS phone certificate hostname does not match.\r\n";
    if (error == BR_ERR_X509_NOT_TRUSTED)
#ifdef OASIS_CARSERVICE
        return s->pinned.rejected ? L"i30 CE TLS phone service identity or usage rejected.\r\n" :
#else
        return s->pinned.rejected ? L"i30 CE TLS phone certificate fingerprint does not match.\r\n" :
#endif
            L"i30 CE TLS phone certificate chain has no trusted anchor.\r\n";
    if (error == BR_ERR_BAD_CIPHER_SUITE)
        return L"i30 CE TLS cipher suite rejected.\r\n";
    if (error == BR_ERR_UNEXPECTED)
        return L"i30 CE TLS unexpected handshake record or message.\r\n";
    if (error == BR_ERR_UNSUPPORTED_VERSION || error == BR_ERR_BAD_VERSION)
        return L"i30 CE TLS protocol version rejected.\r\n";
    return L"i30 CE TLS engine stopped during handshake.\r\n";
}

static const CE_WCHAR *handshake(Session *s, const I30Link *link)
{
    br_ssl_engine_context *engine = &s->client.eng;
    int received_tls = 0, negotiated = 0;
    for (unsigned step = 0; step < 256U; ++step) {
        unsigned state = br_ssl_engine_current_state(engine);
        size_t size;
        if (state & BR_SSL_CLOSED)
            return handshake_error(s);
        if (state & BR_SSL_SENDREC) {
            uint8_t *record = br_ssl_engine_sendrec_buf(engine, &size);
            if (!send_record(s, link, record, size))
                return L"i30 CE TLS USB write interrupted.\r\n";
            trace_records(s, &s->tx, record, (unsigned)size);
            br_ssl_engine_sendrec_ack(engine, size);
        } else if (state & BR_SSL_SENDAPP) {
            if (s->fragment_remaining || s->message_remaining)
                return L"i30 CE TLS invalid Android Auto handshake frame.\r\n";
            if (br_ssl_engine_last_error(engine))
                return handshake_error(s);
#ifdef I30_DEVICE_BUILD
            if (!device_time_ok(s))
                return L"i30 CE TLS device UTC changed or expired during handshake.\r\n";
#endif
#if I30_AA_DIAGNOSTICS
            OutputDebugStringW(L"I30_AA_DIAG event=tls_authenticated\r\n");
            debug_number(L"I30_AA_DIAG guest_tick=", GetTickCount());
            debug_number(L"I30_AA_DIAG tls_version=", br_ssl_engine_get_version(engine));
            debug_number(L"I30_AA_DIAG tls_cipher_suite=", engine->session.cipher_suite);
#endif
            debug_number(L"i30 CE TLS 1.2 authenticated; cipher suite (decimal): ", engine->session.cipher_suite);
            return 0;
        } else if (state & BR_SSL_RECVREC) {
            uint8_t *record = br_ssl_engine_recvrec_buf(engine, &size);
            int count = receive_record(s, link, record, size);
            if (count < 0)
                return L"i30 CE TLS invalid Android Auto handshake frame.\r\n";
            if (!count)
                return L"i30 CE TLS USB read interrupted while waiting for the phone.\r\n";
            if (!received_tls) {
                OutputDebugStringW(L"i30 CE TLS first phone record bytes received.\r\n");
                received_tls = 1;
            }
            trace_records(s, &s->rx, record, (unsigned)count);
            br_ssl_engine_recvrec_ack(engine, (size_t)count);
            if (!negotiated && engine->session.cipher_suite) {
                debug_number(L"i30 CE TLS negotiated version (decimal): ", br_ssl_engine_get_version(engine));
                debug_number(L"i30 CE TLS negotiated cipher suite (decimal): ", engine->session.cipher_suite);
                negotiated = 1;
            }
        } else {
            return handshake_error(s);
        }
    }
    return L"i30 CE TLS handshake exceeded the step limit.\r\n";
}

static void notify_aare_untrusted_phone(Session *s, const I30Link *link)
{
    if (s->tx.encrypted || s->rx.encrypted)
        return;
    /* BearSSL has already stopped. The connection is still in the plaintext TLS 1.2 state. */
    const uint8_t alert[] = {21, 3, 3, 0, 2, 2, s->pinned.rejected ? 49 : 48};
    if (send_record(s, link, alert, sizeof(alert)))
        OutputDebugStringW(L"i30 CE TLS notified AARE of the phone certificate rejection.\r\n");
}

enum I30AuthResult i30_ce_authenticate(const I30Link *link, void (*start_video)(void *),
                                      void (*video_presented)(void *), struct I30FieldDiag *diag)
{
#ifdef OASIS_CARSERVICE
    CE_HANDLE ca_file = 0;
#elif !I30_LOCAL_MTLS_TEST
    CE_HANDLE ca_file = open_credential(TLS_PATH L"i30-aare-ca.der", TLS_PATH L"i30-aare-ca.pem");
    if (ca_file == (CE_HANDLE)-1) {
        if (missing_file(GetLastError())) {
            OutputDebugStringW(L"i30 CE TLS waiting for enrolled trust material.\r\n");
        } else {
            debug_file_error(FILE_UNREADABLE);
            OutputDebugStringW(L"i30 CE TLS trust CA missing, unreadable or invalid.\r\n");
        }
        return I30_AUTH_CONFIG;
    }
#endif
    Session *session = LocalAlloc(0x40, sizeof(*session)); /* Fixed, zero initialized. */
    if (!session) {
#if !I30_LOCAL_MTLS_TEST && !defined(OASIS_CARSERVICE)
        CloseHandle(ca_file);
#endif
        OutputDebugStringW(L"i30 CE TLS session allocation failed.\r\n");
        return I30_AUTH_FAILED;
    }
#if I30_CUSTOM_PEER_VALIDATION
    const CE_WCHAR *status = configure_custom(session);
#elif I30_LOCAL_MTLS_TEST
    const CE_WCHAR *status = configure_local_test(session);
#else
    const CE_WCHAR *status = configure(session, ca_file);
#endif
#ifdef OASIS_ENROLLED
    /* Includes a possible encoded private key. Even a failed configuration
     * must never carry it into output or expose it beyond setup. */
    for (unsigned i = 0; i < sizeof(session->encoded); ++i)
        ((volatile uint8_t *)session->encoded)[i] = 0;
#endif
    enum I30AuthResult result = I30_AUTH_CONFIG;
    if (!status) {
        status = handshake(session, link);
        unsigned error = br_ssl_engine_last_error(&session->client.eng);
        result = I30_AUTH_FAILED;
        if (status && error == BR_ERR_X509_NOT_TRUSTED)
            notify_aare_untrusted_phone(session, link);
        if (error == BR_ERR_RECV_FATAL_ALERT + 42U || error == BR_ERR_RECV_FATAL_ALERT + 46U ||
            error == BR_ERR_RECV_FATAL_ALERT + 48U)
            result = I30_AUTH_PHONE_REFUSED;
        if (!status) {
            result = I30_AUTH_ENDED;
            if (!discover(session, link, start_video, video_presented, diag)) {
                status = L"i30 CE service discovery incomplete.\r\n";
                result = I30_AUTH_MEDIA_FAILED;
            }
#ifdef OASIS_COMPACT54
            i30_projection_end_discovery();
#endif
        }
    }
    if (status)
        OutputDebugStringW(status);
#if I30_DIAG_CERTS
    I30_TLS_DIAG(status ? L"I30_TLS_DIAG authentication=NOT_TRUSTED\r\n" :
                          L"I30_TLS_DIAG authentication=ACCEPTED_UNVERIFIED\r\n");
#endif
#ifdef I30_NATIVE_VIDEO
    if (session->video_buffer)
        LocalFree(session->video_buffer);
#endif
    for (unsigned i = 0; i < sizeof(*session); ++i)
        ((volatile uint8_t *)session)[i] = 0;
    LocalFree(session);
    return result;
}
