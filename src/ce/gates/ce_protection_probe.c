/* No key material, no device identifiers. Create one canary next to this
 * stand-alone diagnostic, never touch DiskA or overwrite an existing file. */
#include "ce_minimal.h"

typedef struct { uint32_t n; uint8_t *p; } Blob;
int CryptProtectData(Blob *, const CE_WCHAR *, Blob *, void *, void *, uint32_t, Blob *);
int CryptUnprotectData(Blob *, CE_WCHAR **, Blob *, void *, void *, uint32_t, Blob *);
CE_HANDLE LocalFree(CE_HANDLE);
int MessageBoxW(CE_HANDLE, const CE_WCHAR *, const CE_WCHAR *, uint32_t);
int WriteFile(CE_HANDLE, const void *, uint32_t, uint32_t *, void *);
int FlushFileBuffers(CE_HANDLE);

static const uint8_t sample[] = "OASIS CE storage test v1. Public test data only.";
static const CE_WCHAR file[] = L"\\OASIS-Storage-Test.bin";

static int check(Blob *sealed, Blob *context)
{
    Blob out = {0,0};
    if (!CryptUnprotectData(sealed,0,context,0,0,1,&out)) return 0;
    int ok = out.p && out.n == sizeof(sample);
    if (out.p) {
        for (unsigned i=0; i<out.n; ++i) {
            if (ok && out.p[i] != sample[i]) ok = 0;
            ((volatile uint8_t *)out.p)[i] = 0;
        }
        if (LocalFree(out.p)) ok = 0;
    }
    return ok;
}

static int probe(void)
{
    CE_WCHAR path[260];
    unsigned n = GetModuleFileNameW(0,path,260);
    if (!n || n>=260 || path[0]!='\\') return 0;
    while (n && path[n-1]!='\\') --n;
    const CE_WCHAR mount[] = L"\\DiskB\\OasisStorage\\";
    if (n!=sizeof(mount)/2-1 || n+sizeof(file)/2>=260) return 0;
    for (unsigned i=0;i<sizeof(mount)/2-1;i++)
        if (path[i]!=mount[i]) return 0;
    for (unsigned i=0;i<sizeof(file)/2;i++) path[n-1+i]=file[i];
    uint8_t tag[32]={0};
    tag[0]=96;
    Blob context={sizeof(tag),tag};
    CE_HANDLE h=CreateFileW(path,0x80000000U,0,0,3,0x80,0);
    uint32_t size=0;
    if (h!=(CE_HANDLE)-1) {
        uint8_t bytes[2048];
        int ok=ReadFile(h,bytes,sizeof(bytes),&size,0);
        if (!CloseHandle(h) || !ok || !size || size>=sizeof(bytes)) return 0;
        Blob saved={size,bytes};
        if (!check(&saved,&context)) return 3;
        tag[0]^=1;
        return check(&saved,&context) ? 0 : 2;
    }
    if (GetLastError()!=2U) return 0;
    Blob clear={sizeof(sample),(uint8_t *)sample}, sealed={0,0};
    if (!CryptProtectData(&clear,0,&context,0,0,1,&sealed)) return 0;
    int ok=sealed.p && sealed.n && sealed.n<2048 && check(&sealed,&context);
    tag[0]^=1;
    if (ok && check(&sealed,&context)) ok=0;
    if (ok) {
        h=CreateFileW(path,0x40000000U,0,0,1,0x80,0);
        if (h==(CE_HANDLE)-1) ok=0;
        else {
            ok=WriteFile(h,sealed.p,sealed.n,&size,0) && size==sealed.n && FlushFileBuffers(h);
            if (!CloseHandle(h)) ok=0;
        }
    }
    if (sealed.p && LocalFree(sealed.p)) ok=0;
    return ok;
}

void i30_ce_entry(void)
{
    int result=probe();
    MessageBoxW(0,result==1 ? L"CREATED. Retest after a normal cold boot." :
                  result==2 ? L"READ OK. Not proof of device isolation." :
                  result==3 ? L"READ FAILED. Check original unit and test file." :
                  L"STOP. Check provider and diagnostic media.", L"OASIS CE storage probe", 0);
    ExitThread((uint32_t)result);
}
