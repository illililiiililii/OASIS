/* .061 volatile registry does not survive cold boot. Keep one versioned
 * preference in DiskA3. No existing file is truncated, no writes at startup.
 * Unknown, conflicting or interrupted records are never selected or repaired. */

static const W *const paths94[]={
    L"\\DiskA3\\OA94LAB.TMP",L"\\DiskA3\\OA94LAB1.OPT",L"\\DiskA3\\OA94LAB2.OPT",
    0,L"\\DiskA3\\OA94LAB4.OPT",L"\\DiskA3\\OA94LAB5.OPT",L"\\DiskA3\\OA94LAB6.OPT"
};
static const U tag94[]={0x3439414f,0x0142414c};
static int marker94(int i){
    H file=CreateFileW(paths94[i],0x80000000u,1,0,3,0x80,0);
    if(file==(H)-1)return GetLastError()==2 ? 0 : -1;
    if(!file)return -1;
    U words[3],n=0;
    int ok=ReadFile(file,words,sizeof(words),&n,0) && n==sizeof(tag94) &&
        words[0]==tag94[0] && words[1]==tag94[1];
    return CloseHandle(file) && ok ? 1 : -1;
}
static int read94(void){
    int found=0;
    for(int i=1;i<=6;++i){
        if(i==3)continue;
        int valid=marker94(i);
        if(valid<0 || (valid && found))return -1;
        if(valid)found=i;
    }
    return found;
}
#ifndef OASIS_READ_ONLY94
extern int MoveFileW(const W*,const W*);
static int change94(int old,int next){
    if(read94()!=old || marker94(0)!=0 || !owns55() || !save_guard62())return 0;
    if(!old){
        H file=CreateFileW(paths94[0],0x40000000u,0,0,1,0x80,0);
        if(!file || file==(H)-1)return 0;
        U done=0;
        int ok=WriteFile(file,tag94,sizeof(tag94),&done,0) &&
            done==sizeof(tag94) && FlushFileBuffers(file);
        if(!CloseHandle(file) || !ok)return 0;
    }
    if(marker94(old)!=1 || read94()!=old || !owns55() || !save_guard62())return 0;
    /* Rename within the same directory. WinCE MoveFile does not replace
     * an existing target. Returning to the default removes our marker. */
    return next ? MoveFileW(paths94[old],paths94[next]) : DeleteFileW(paths94[old]);
}
#endif
