"""Inspect a copied DiskB/OASIS/settings.bin. No device access or automatic restore."""
import argparse
from pathlib import Path
import zlib


def preview(data: bytes):
    if (len(data) != 24 or data[:9] != b'OASISGD13' or data[10] != 24 or data[19] or
            (data[9],data[18]) not in ((1,0),(2,1),(2,2))):
        raise ValueError('지원하지 않는 버전, 길이 또는 예약 필드')
    if zlib.crc32(data[:20]) != int.from_bytes(data[20:], 'little'):
        raise ValueError('파일이 손상되었거나 저장이 끝나지 않았습니다')
    home, attach, boot, usb, reverse, amount, privacy = data[11:18]
    if max(home, attach, boot, usb, privacy) > 1 or reverse > 2:
        raise ValueError('옵션 범위 오류')
    audio = bool(reverse or amount or privacy)
    if audio and amount not in (20, 40, 60, 80):
        raise ValueError('알 수 없는 소리 설정')
    result = ['시작 화면  ' + ('홈' if home else '지도'),
              '연결 시 자동 실행  ' + ('켜짐' if attach else '꺼짐'),
              '시동 시 AA  ' + ('자동' if boot else '수동'),
              'AA 소리 출력  ' + ('USB' if usb else 'Bluetooth')]
    if audio:
        result.extend(['후진 음악  ' + ('유지', '감쇠', '음소거')[reverse],
                       f'감쇠 선택 시  {amount}%',
                       '운전석 통화 선호  ' + ('켜짐' if privacy else '꺼짐')])
    if data[9] == 2:
        if not audio:
            raise ValueError('소리 설정이 없는 v2 백업')
        result.append('홈 하단 바로가기  ' + ('마이 메뉴','지도 음량')[data[18]-1])
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('copy', type=Path)
    try:
        with parser.parse_args().copy.open('rb') as stream:
            rows = preview(stream.read(25))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print('GD13MY v%d · 복원 전 확인용' % (2 if len(rows)==8 else 1))
    print(*rows, sep='\n')
    if len(rows) == 4:
        print('소리 선호 미포함 · 기존 소리 설정 유지')
    if len(rows)<8:
        print('홈 하단 바로가기 미포함 · 기존 선택 유지')
    print('후석 취침, 음악 자동 재생은 이 파일에 없습니다.')
