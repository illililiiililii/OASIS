/* This executable cannot open a driver, allocate DMA, or submit a request.
 * A separate future artifact would need independent permission and a
 * kernel-owned pool that survives loss of the client. */
#include "inventory.h"
#include "ce_vid061.h"
#include "experiments/ce_dsp_lease.h"
#include "picture.h"

static U crc(const volatile uint8_t *p,U n){
    U v=~0U;
    while(n--){
        v^=*p++;
        for(int j=0;j<8;j++)v=(v>>1)^(0xedb88320U & (0U-(v&1)));
    }
    return ~v;
}

static void stock(void){
    sync_log("DRY STOCK registry_and_file_metadata_only");
    drivers();
    const W *paths[]={L"\\Windows\\videodev.dll",L"\\Windows\\dsp_bridge.dll"};
    for(U i=0;i<2;i++){
        wide(paths[i],60);key("attributes",GetFileAttributesW(paths[i]));end();
    }
    str("VID061");key("request_bytes",sizeof(OASISVid061));
    str(" external_open=unknown dmb_init=unknown lock_result=untrusted retirement=unknown");end();
}

enum { GUARD=4096, MAX_OUT=800*480*2 };
static volatile uint8_t space[MAX_OUT+3*GUARD];
static int intact(const volatile uint8_t *p,U n){
    for(U i=0;i<GUARD;i++)
        if(p[i]!=0x5a || p[GUARD+n+i]!=0xa5)return 0;
    return 1;
}

static void layout(const uint8_t *au,U bytes,U input,U ref,U w,U h){
    U n=w*h*2;
    volatile uint8_t *p=(volatile uint8_t*)(((uintptr_t)space+4095)&~4095U);
    volatile uint8_t *out=p+GUARD;
    if(n>MAX_OUT || bytes>65536 || (uintptr_t)out%4096 ||
       p+n+2*GUARD>space+sizeof(space) || crc(au,bytes)!=input) fail("LAYOUT");
    for(U i=0;i<GUARD;i++){p[i]=0x5a;out[n+i]=0xa5;}
    for(U i=0;i<n;i++)out[i]=0x3c;
    U before=crc(out,n);
    if(before==ref || !intact(p,n))fail("PATTERN");
    /* Fault injection in ordinary process RAM only. */
    out[n]^=1;
    if(intact(p,n))fail("RIGHT_GUARD");
    out[n]^=1;p[GUARD-1]^=1;
    if(intact(p,n))fail("LEFT_GUARD");
    p[GUARD-1]^=1;
    if(!intact(p,n) || crc(out,n)!=before)fail("SCRATCH");
    str("DRY_LAYOUT");key("width",w);key("height",h);key("au",bytes);
    key("span",n);str(" au_crc=");hex32(input);str(" ref_uyvy=");hex32(ref);
    str(" untouched_crc=");hex32(before);str(" guards=ok pixels=not_tested");end();
}

static void policy(void){
    /* No real handle, PFN, bus address, reply or retirement token. */
    I30Lease trial={0};
    I30DspPages unavailable={0};
    lease_block(&trial,I30_REAR|I30_DMB,1);
    if(lease_reserve(&trial,1,1))fail("CONFLICT");
    lease_block(&trial,I30_REAR|I30_DMB,0);
    if(!lease_reserve(&trial,1,1) ||
       lease_bind(&trial,trial.key,&unavailable,sizeof(large),&unavailable,0) ||
       trial.state!=I30_QUARANTINE)fail("UNVERIFIED_MAPPING");
    I30Lease interrupted={.state=I30_DMA};
    lease_block(&interrupted,I30_REAR,1);
    if(interrupted.state!=I30_DMA)fail("EARLY_RETIRE");
    lease_fault(&interrupted);
    lease_block(&interrupted,I30_REAR,0);
    if(interrupted.state!=I30_QUARANTINE || lease_reserve(&interrupted,1,1))fail("REUSE");
    str("POLICY_SELFTEST conflict=blocked pfn_missing=blocked ambiguous=quarantine");end();
}

int inspect_gate(void){
    stock();
    sync_log("DRY OASIS private_ram_only");
    if(memory().free<(16U<<20))fail("LOW_MEMORY");
    policy();
    layout(small,sizeof(small),small_input,small_ref,352,240);
    layout(large,sizeof(large),large_input,large_ref,800,480);
    str("DRY_ONLY opened=0 submitted=0 dma=none physical_pages=unknown cache=unknown live=blocked");end();
    return 0;
}
