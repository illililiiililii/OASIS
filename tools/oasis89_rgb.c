/* Optional x64 PC scanout helper. No guest pointers, time, devices, or color-key edits. */
#ifdef _WIN32
#define API __declspec(dllexport)
#else
#define API __attribute__((visibility("default")))
#endif
typedef unsigned char Byte;
static int plane(unsigned len, unsigned pitch, unsigned w, unsigned h) {
    return w && h && w<=2048 && h<=2048 && pitch>=2*w && pitch<=20480 &&
           len==pitch*(h-1)+2*w && len<=16777216;
}
static unsigned pixel(const Byte *p) {return p[0] | ((unsigned)p[1]<<8);}

API int primary89(Byte *out,unsigned size,unsigned w,unsigned h,const Byte *src,unsigned len,
                  unsigned pitch,const Byte *video,unsigned vlen,unsigned vpitch,int key) {
    if (!out || !src || !plane(len,pitch,w,h) || size!=3*w*h || key< -1 || key>65535 ||
        (video && (key<0 || !plane(vlen,vpitch,w,h)))) return -1;
    for (unsigned y=0;y<h;++y) {
        const Byte *s=src+y*pitch;
        const Byte *b=video ? video+y*vpitch : 0;
        for (unsigned x=0;x<w;++x) {
            unsigned v=pixel(s+2*x);
            if (b && v==(unsigned)key) v=pixel(b+2*x);
            unsigned r=v>>11, g=(v>>5)&63, bl=v&31;
            *out++=(Byte)((r<<3)|(r>>2));
            *out++=(Byte)((g<<2)|(g>>4));
            *out++=(Byte)((bl<<3)|(bl>>2));
        }
    }
    return 0;
}

API int layer89(Byte *out,unsigned size,unsigned w,unsigned h,const Byte *src,unsigned len,
                unsigned pitch,const Byte *layer,unsigned bytes,unsigned left,unsigned top,
                unsigned cols,unsigned rows,int key,int alpha,int opacity) {
    if (!out || !src || !layer || !plane(len,pitch,w,h) || size!=3*w*h ||
        left>=w || top>=h || !cols || !rows || cols>w-left || rows>h-top || bytes!=3*cols*rows ||
        key< -1 || key>65535 || alpha< -1 || alpha>255 || opacity<0 || opacity>255) return -1;
    int uniform=(alpha<0 ? (key<0 ? 255 : 0) : 255-alpha);
    int strength=uniform*opacity/255;
    for (unsigned y=0;y<rows;++y) {
        const Byte *s=src+(top+y)*pitch+left*2;
        Byte *dst=out+3*((top+y)*w+left);
        for (unsigned x=0;x<cols;++x,layer+=3,dst+=3) {
            int a=(key>=0 && pixel(s+2*x)==(unsigned)key) ? opacity : strength;
            if (a==255) {
                dst[0]=layer[0]; dst[1]=layer[1]; dst[2]=layer[2];
            } else if (a) {
                for (unsigned j=0;j<3;++j) dst[j]=(Byte)((dst[j]*(255-a)+layer[j]*a+127)/255);
            }
        }
    }
    return 0;
}
