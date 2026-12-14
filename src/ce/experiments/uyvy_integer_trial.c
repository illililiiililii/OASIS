/* Isolated benchmark kernels. Even dimensions and valid independent buffers
 * are preconditions; do not use as a CE display provider without validation. */
#include <stdint.h>

typedef struct { const uint8_t *y,*u,*v; uint8_t *out; unsigned w,h,ys,cs,pitch; } Args;

void uyvy_reference(const Args *a)
{
    for (unsigned r=0;r<a->h;r++) {
        const uint8_t *y=a->y+r*a->ys,*u=a->u+(r/2)*a->cs,*v=a->v+(r/2)*a->cs;
        uint8_t *d=a->out+r*a->pitch;
        for (unsigned x=0;x<a->w;x+=2) {
            d[2*x]=u[x/2]; d[2*x+1]=y[x]; d[2*x+2]=v[x/2]; d[2*x+3]=y[x+1];
        }
    }
}

void uyvy_paired(const Args *a)
{
    for (unsigned r=0;r<a->h;r+=2) {
        const uint8_t *y=a->y+r*a->ys,*u=a->u+(r/2)*a->cs,*v=a->v+(r/2)*a->cs;
        uint8_t *d=a->out+r*a->pitch;
        for (unsigned x=0;x<a->w;x+=2) {
            uint8_t cu=u[x/2],cv=v[x/2];
            d[2*x]=cu; d[2*x+1]=y[x]; d[2*x+2]=cv; d[2*x+3]=y[x+1];
            d[a->pitch+2*x]=cu; d[a->pitch+2*x+1]=y[a->ys+x];
            d[a->pitch+2*x+2]=cv; d[a->pitch+2*x+3]=y[a->ys+x+1];
        }
    }
}
