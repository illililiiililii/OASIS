/* In the isolated SW receiver only. Keep a single private UYVY snapshot.
 * No display ownership or window API on the decoder thread. */
#if !defined(OASIS_PLANE89) || !defined(OASIS_PC_SW88) || defined(I30_DEVICE_BUILD)
#error Requires the closed SW worker
#endif
extern int ff10_uy92(I30Video *,uint8_t *);

/* Only the authenticated session owner, after consuming done, may call this.
 * The private 4:2:0 packer duplicates chroma vertically. Restore its input
 * exactly when the packed path declines a picture. Never guess chroma. */
static int restore106(VideoWorker *job)
{
    if (!job || job->pending || job->format!=1 || !job->snapshot ||
        WaitForSingleObject(job->revoked,0)!=258U) return 0;
    I30VideoGeometry *g=job->snapshot;
    if (g->coded_w!=800 || g->coded_h!=480 || g->width!=800 || g->height!=480 ||
        g->left || g->top) return 0;
    uint8_t *tmp=LocalAlloc(0,576000U);
    if (!tmp) return 0;
    const uint8_t *in=(const uint8_t *)(g+1);
    for (unsigned y=0;y<480;y+=2) {
        uint8_t *luma=tmp+y*800;
        uint8_t *u=tmp+384000+y*200;
        for (unsigned x=0;x<400;x++,in+=4) {
            if (in[0]!=in[1600] || in[2]!=in[1602]) {
                LocalFree(tmp);
                return 0;
            }
            u[x]=in[0];
            u[96000+x]=in[2];
            luma[2*x]=in[1];
            luma[2*x+1]=in[3];
            luma[800+2*x]=in[1601];
            luma[801+2*x]=in[1603];
        }
        in+=1600;
    }
    __builtin_memcpy(g+1,tmp,576000U);
    if (LocalFree(tmp) || WaitForSingleObject(job->revoked,0)!=258U) return 0;
    job->format=2;
    return 1;
}
