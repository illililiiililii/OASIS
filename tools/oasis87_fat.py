"""Read-only BPB consistency check for a pre-identified diagnostic volume.

Never accepts a drive letter or opens PhysicalDriveN. Do not run against the preserved Gate USB.
"""
import ctypes as C
from ctypes import wintypes as W
from hashlib import sha256
import os
import re
from struct import unpack_from


def report(identity, sectors):
    if len(sectors)!=4096:
        raise ValueError('불완전한 FAT32 헤더')
    boot=sectors[:512]
    if boot[510:512]!=b'\x55\xaa' or boot!=sectors[3072:3584]:
        raise ValueError('주 부트 레코드와 예비본 불일치')
    bps,unit,reserved,fats,roots,total16,_,fat16=unpack_from('<HBHBHHBH',boot,11)
    hidden,total,span,flags,version,root,info,backup=unpack_from('<IIIHHIHH',boot,28)
    if (bps!=512 or unit!=64 or reserved<8 or fats!=2 or roots or total16 or fat16
            or version or flags&128 or not span or (info,backup)!=(1,6)
            or not hidden or hidden*bps!=identity['offset']
            or not total or total*bps!=identity['length']
            or (total+hidden)*bps>identity['size']):
        raise ValueError('FAT32 형식 또는 숨김 섹터 불일치')
    clusters=(total-reserved-fats*span)//unit
    if not 65525<=clusters<0xffffff5 or not 2<=root<clusters+2 or (clusters+2)*4>span*bps:
        raise ValueError('FAT32 클러스터 범위 오류')
    for off in (512,3584):
        if (sectors[off:off+4]!=b'RRaA' or sectors[off+484:off+488]!=b'rrAa'
                or sectors[off+508:off+512]!=b'\0\0\x55\xaa'):
            raise ValueError('FAT32 FSInfo 서명 오류')
    # FSInfo free/next are mutable hints, not identity or space guarantees.
    return dict(hidden=hidden,total=total,clusters=clusters,header_sha256=sha256(boot).hexdigest())


def inspect_volume(identity):
    path=identity['volume']
    if os.name!='nt' or not re.fullmatch(
            r'\\\\\?\\Volume\{[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}\}\\',path):
        raise ValueError('Windows 전용 볼륨 경로 확인 필요')
    k=C.WinDLL('kernel32',use_last_error=True)
    k.CreateFileW.argtypes=W.LPCWSTR,W.DWORD,W.DWORD,W.LPVOID,W.DWORD,W.DWORD,W.HANDLE
    k.CreateFileW.restype=W.HANDLE
    k.ReadFile.argtypes=W.HANDLE,W.LPVOID,W.DWORD,C.POINTER(W.DWORD),W.LPVOID
    k.ReadFile.restype=W.BOOL
    k.CloseHandle.argtypes=[W.HANDLE]
    k.CloseHandle.restype=W.BOOL
    # GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, OPEN_EXISTING.
    buf=C.create_string_buffer(8192)
    start=(C.addressof(buf)+4095)&~4095
    actual=W.DWORD()
    h=k.CreateFileW(path[:-1],0x80000000,3,None,3,0,None)
    if h==W.HANDLE(-1).value:
        raise ValueError('진단 USB 헤더 읽기 권한과 장치 확인 필요')
    try:
        if not k.ReadFile(h,start,4096,C.byref(actual),None) or actual.value!=4096:
            raise ValueError('진단 USB 부트 섹터 읽기 실패')
    finally:
        if not k.CloseHandle(h):
            raise ValueError('진단 USB 읽기 종료 확인 필요')
    return report(identity,C.string_at(start,4096))
