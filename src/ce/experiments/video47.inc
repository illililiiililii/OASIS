/* Included in ce_aa_video.c only for the isolated 47 test DLL. */
extern CE_HANDLE LoadLibraryW(const CE_WCHAR *);
extern int FreeLibrary(CE_HANDLE);
extern void *GetProcAddressW(CE_HANDLE,const CE_WCHAR *);
extern int32_t InterlockedCompareExchange(volatile int32_t*,int32_t,int32_t);
extern int32_t InterlockedExchange(volatile int32_t*,int32_t);
static volatile int32_t owner47 __attribute__((section(".data")))=0;

static void unload47(Scalar47 *s){
    int clean=!s->close || s->close()==0;
    if(s->module && !FreeLibrary(s->module))clean=0;
    s->module=0;s->step=0;s->close=0;
    InterlockedExchange(&owner47,clean?0:-1);
    if(!clean)OutputDebugStringW(L"O47 scalar quarantined\r\n");
}

static int open47(Scalar47 *s){
    if(s->step)return 1;
    if(s->using_bsd || InterlockedCompareExchange(&owner47,1,0))return 0;
/* Keep the bounded worker and fallback policy. Only the provider changes. */
#if defined(OASIS_PC_A010_SW) && (!defined(OASIS_DEV49) || !defined(OASIS_LC50) || !defined(I30_DEVICE_ROUTE_STATUS))
#error A010 codec comparison requires the isolated mixed audio receiver
#endif
#if defined(OASIS_DEV48) && !defined(OASIS_PC_A010_SW)
    s->module=LoadLibraryW(L"\\DiskA\\Application\\NAVI\\i30sf48.dll");
#else
    s->module=LoadLibraryW(L"\\DiskA\\Application\\NAVI\\i30sf9.dll");
#endif
    if(s->module){
        int (*start)(void)=GetProcAddressW(s->module,L"decoder_open");
        s->step=GetProcAddressW(s->module,L"decoder_step");
        int (*stop)(void)=GetProcAddressW(s->module,L"decoder_close");
        if(start && s->step && stop){
            s->close=stop;
            if(!start()){
                OutputDebugStringW(L"O47 scalar ready\r\n");
                return 1;
            }
        }
    }
    unload47(s);
    return 0;
}

static int lost47(Scalar47 *s){
    s->config=0;
    if(!s->wait_idr)OutputDebugStringW(L"O47 waiting IDR\r\n");
    s->wait_idr=1;
    /* A broken stream must not leave a permanent frozen projection. */
    return ++s->errors>90?-1:0;
}

static int decode47(I30Video *v,const I30VideoTarget *target,uint8_t *p,unsigned n,int padded){
    if(!v || !p || !n || n>I30_VIDEO_INPUT_LIMIT)return -1;
    Scalar47 *s=&v->sw;
    if(n>PACKET47)return lost47(s);
    unsigned flags=units47(p,n);
    if(!flags)return lost47(s);
    if(!(flags&(IDR47|PRED47))){
#ifdef OASIS_DEV48
        /* Parameter-only traffic cannot keep a damaged stream alive forever. */
        if(s->wait_idr && ++s->errors>90)return -1;
#endif
        if(flags&(SPS47|PPS47)){
            if(flags&SPS47)s->config=0;
            if(n>PARAM47-s->config)return lost47(s);
            __builtin_memcpy(s->params+s->config,p,n);
            s->config+=n;
        }
        return 0;
    }
    if(s->wait_idr && !(flags&IDR47)){
        if(++s->errors>90)return -1;
        return 0;
    }
    if((flags&(SPS47|PPS47))==(SPS47|PPS47))s->config=0;
    if(n>PACKET47-s->config)return lost47(s);
    /* The worker owns PAD47 writable tail bytes. Synchronous fallback
     * receives borrowed wire data without a tail and uses separate storage. */
    unsigned size=n+s->config;
    if(s->config || !padded){
        if(size>s->capacity){
            unsigned cap=(size+65535U)&~65535U;
            uint8_t *tmp=malloc(cap+PAD47);
            if(!tmp)return -1;
            free(s->scratch);s->scratch=tmp;s->capacity=cap;
        }
        if(s->config)__builtin_memcpy(s->scratch,s->params,s->config);
        __builtin_memcpy(s->scratch+s->config,p,n);
        p=s->scratch;
    }
    s->config=0;
    __builtin_memset(p+size,0,PAD47);
    unsigned planes[8]={0};
#ifdef OASIS_DEV48
    int scalar=open47(s);
    int step=scalar?s->step(p,size,planes):0;
    /* The codec preserves AVERROR(ENOMEM) on a failed step that saw an
     * allocation refusal. The encoded packet still belongs to the worker. */
    if(step==-12){
        s->frame=(Frame47){0};
        unload47(s);
        scalar=0;
        s->need_sync=1;
        OutputDebugStringW(L"O48 scalar memory fallback\r\n");
    }
    if(!scalar){
#else
    if(!open47(s)){
#endif
        if(!s->using_bsd)OutputDebugStringW(L"O47 h264bsd fallback\r\n");
        s->using_bsd=1;
#ifdef OASIS_DEV48
        if(s->need_sync){
            /* The standby decoder has no references. Require an independent
             * picture with parameter sets, including separately sent ones. */
            const unsigned sync=SPS47|PPS47|IDR47;
            if((units47(p,size)&sync)!=sync)return lost47(s);
        }
        unsigned before=v->picture;
#endif
        int rc=decode_software(v,target,p,size,0);
        if(rc<0)return lost47(s);
#ifdef OASIS_DEV48
        if(s->wait_idr && v->picture==before)return lost47(s);
        if(s->wait_idr)OutputDebugStringW(L"O47 IDR restored\r\n");
        s->need_sync=0;
#endif
        s->wait_idr=0;s->errors=0;
        return rc;
    }
#ifndef OASIS_DEV48
    int step=s->step(p,size,planes);
#endif
    if(step || !planes47(&s->frame,planes))return lost47(s);
    if(s->wait_idr)OutputDebugStringW(L"O47 IDR restored\r\n");
    s->wait_idr=0;s->errors=0;
    v->picture++;
    if(!target || (target->valid && !target->valid(target->context))){
        s->skipped++;s->frame=(Frame47){0};
        return 0;
    }
    const I30VideoGeometry g={800,480,0,0,800,480};
    /* No cross-process surface or codec buffer is retained. */
    int rc=v->rgb565_rejected?RGB565_BLIT_REJECTED:blit47(v,target,&g,&s->frame);
    if(rc==RGB565_BLIT_REJECTED || rc==RGB565_ALLOC_FAILED){
        if(!v->rgb565_rejected){
            v->rgb565_rejected=1;free(v->frame565);v->frame565=0;
            OutputDebugStringW(L"O47 GDI32 fallback\r\n");
        }
#ifdef OASIS_DEV48
        /* Borrow only until this synchronous GDI conversion returns. */
        rc=paint_from_yuv_bgra(v,target,&g,0);
#else
        if(!s->packed)s->packed=malloc(576000);
        if(!s->packed)rc=-1;
        else{
            uint8_t *dst=s->packed;
            for(unsigned i=0;i<3;i++){
                unsigned w=i?400:800,h=i?240:480;
                for(unsigned y=0;y<h;y++,dst+=w)
                    __builtin_memcpy(dst,s->frame.plane[i]+y*s->frame.stride[i],w);
            }
            rc=paint_from_yuv_bgra(v,target,&g,s->packed);
        }
#endif
    }
    s->frame=(Frame47){0};
    return rc;
}

int i30_video_owned47(I30Video *v,const I30VideoTarget *t,uint8_t *p,unsigned n){
    return decode47(v,t,p,n,1);
}
