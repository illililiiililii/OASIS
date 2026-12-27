/* Test display of supplied paths only, without asking the media stack to open a folder. */
#include <stdint.h>
typedef uint16_t CE_WCHAR;
#include "../src/ce/gd13my_home_radio.h"
#include "../src/ce/experiments/folder88.h"

static int same(const CE_WCHAR *a, const CE_WCHAR *b) {
    if(!a || !b)return a==b;
    while(*a && *a==*b){a++;b++;}
    return *a==*b;
}
static int show(const CE_WCHAR *input, const CE_WCHAR *name, const CE_WCHAR *dir) {
    CE_WCHAR text[HOME_AV_TITLE_CAPACITY],*parent=text;
    for(unsigned i=0;i<HOME_AV_TITLE_CAPACITY;i++)
        if(!(text[i]=input[i]))break;
    return same(usb_caption88(text,&parent),name?name:input) && same(parent,dir);
}
int exercise(void) {
    if(!show(L"\\USB\\음악\\한강\\새벽.Mp3",L"새벽.Mp3",L"한강"))return 1;
    if(!show(L"\\USB\\Track.WAV",L"Track.WAV",0))return 2;
    if(!show(L"AC/DC",0,0)||!show(L"Artist\\Song.mp3",0,0))return 3;
    if(!show(L"\\a\\\\b.mp3",0,0)||!show(L"\\a\\..\\b.mp3",0,0))return 4;
    if(!show(L"\\a\\b\\",0,0)||!show(L"\\a\\b.MP3\\no",0,0))return 5;
    if(!show(L"\\a\\b\\c.WmA",L"c.WmA",L"b"))return 6;
    if(!show(L"\\a\\b\\c.mp3.unknown",0,0)||!show(L"",0,0))return 7;
    CE_WCHAR full[HOME_AV_TITLE_CAPACITY+1],*parent=full;
    for(unsigned i=0;i<HOME_AV_TITLE_CAPACITY;i++)full[i]='x';
    full[0]=full[2]='\\';full[59]='.';full[60]='m';full[61]='p';full[62]='3';
    full[63]=0;full[64]=0xdec0;
    if(usb_caption88(full,&parent)!=full || parent || full[64]!=0xdec0)return 8;
    return 0;
}