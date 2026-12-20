/* Compare type-1 output AND state against unmodified h264bsd. */
#include "h264bsd_pic_order_cnt.h"

i32 previous_poc(pocStorage_t *, seqParamSet_t *, sliceHeader_t *, nalUnit_t *);

int exercise(void)
{
    static i32 deltas[255];
    for (unsigned i=0;i<255;++i) deltas[i]=(i%5)-1;
    static const unsigned cycles[]={0,1,2,7,16,255};
    static seqParamSet_t sps;
    static sliceHeader_t slice;
    sps.picOrderCntType=1;
    sps.offsetForRefFrame=deltas;
    sps.maxFrameNum=16;
    sps.offsetForNonRefPic=-2;
    sps.offsetForTopToBottomField=1;
    for (unsigned k=0;k<6;++k) {
        sps.numRefFramesInPicOrderCntCycle=cycles[k];
        pocStorage_t x={0}, y={0};
        for (unsigned j=0;j<512;++j) {
            nalUnit_t nal={j%128==0 ? 5 : 1, j%3 || !(j%128) ? 1 : 0};
            slice.frameNum=j%16;
            slice.deltaPicOrderCnt[0]=(i32)(j%5)-3;
            slice.deltaPicOrderCnt[1]=(i32)(j%7)-4;
            slice.decRefPicMarking.adaptiveRefPicMarkingModeFlag = j%97==96;
            slice.decRefPicMarking.operation[0].memoryManagementControlOperation=5;
            i32 before=previous_poc(&x,&sps,&slice,&nal);
            i32 after=h264bsdDecodePicOrderCnt(&y,&sps,&slice,&nal);
            if (before!=after || x.prevFrameNum!=y.prevFrameNum ||
                x.prevFrameNumOffset!=y.prevFrameNumOffset ||
                x.prevPicOrderCntMsb!=y.prevPicOrderCntMsb ||
                x.prevPicOrderCntLsb!=y.prevPicOrderCntLsb) return k*512+j+1;
        }
    }
    return 0;
}
