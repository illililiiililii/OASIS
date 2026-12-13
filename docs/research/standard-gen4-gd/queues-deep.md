# 4세대의 수신·송신 순서, 영상 버퍼 수명과 ACK

ST.GD.KOR.E553.251022 국내형 비교. [영상 분석](video.md)의 ODEX·JNI SHA-256과 같은 추출물이다. 아래 주소는 별도 표시가 없으면 Thumb 비트를 지운 ELF VA, DEX는 code_item + 첫 opcode 기준 바이트 오프셋이다. 직접 호출은 ARM objdump와 Capstone, 동적 심볼 및 가상 함수 표로 대조했다. 스케줄러와 프레임 반환 경로는 원본 Thumb 일부를 Unicorn으로 실행했다. Android 전체 시스템, 실제 USB 및 OMX는 실행하지 않았다.

## 핵심 판정

- 순정 수신은 USB 읽기부터 TLS 복호화, 채널별 조립 및 라우팅까지 직렬 호출이다. VideoSink까지의 경로는 데이터 복사 후 별도 소비자에게 넘긴다. 같은 영상 채널의 조각이 모두 올 때까지 다른 채널의 조립을 막는 전역 메시지 버퍼는 이 경로에서 관측되지 않았다.
- 송신자는 모든 메시지를 하나의 전역 FIFO로 보내지 않는다. 준비된 채널 사이에서 **프레임 한 조각씩 라운드 로빈**으로 선택한다. 컨트롤 채널도 이 경로에서 무조건 선점하지 않는다.
- 서로 다른 세 가지 수치가 있다. SETUP 응답에서 요청하는 최대 미확인 프레임은 30, 표면이 없을 때 큐에 반영되는 비교값은 24, 반환 후 재사용할 프레임 객체의 보관 한도는 30이다. 모두 2세대로 옮길 근거가 부족하다.
- 프레임 반환 후 ACK 표식이 0으로 초기화된다. 표면이 없을 때 먼저 ACK한 한 프레임에 대해 표면 복귀 직후 같은 세션의 ACK 함수가 한 번 더 호출되는 조합을 분리 실행으로 재현했다. 실행 범위는 함수 진입까지다. 실제 중복 송신이나 폰의 크레딧 증가 여부는 미확인이다.

## 1. 실제 스레드 경계

### DEX에서 직접 관측한 범위

`tools/inspect_standard_gen4_odex.py`의 Index에서 직접 호출과 quickened 가상 호출을 구분했다.

|위치|관측|한계|
|---|---|---|
|GalReceiverManager 생성자 b058c+46/+6a, LooperThread.run b02d8+a/+10/+26|LooperThread와 ThreadHandler 생성. run은 prepare, myLooper, loop를 호출한다.|Manager의 Java 작업 루프다. 이 루프가 USB 디코더 역할을 맡는 증거는 없다.|
|GalReceiverService 생성자 b96d8+b6/+124 및 onCreate be810+2a/+38/+62|ConnectionHandler, SubHandler, 세마포어 2개, VideoFocusHandler를 생성한다. 각 Handler 생성자 b5918+4, b9430+4, b9550+4는 Handler 초기화를 호출한다.|Handler 수가 스레드 수를 의미하지 않는다. sendUSBResetMessage bc680+5a/+62에서는 명시적으로 main Looper를 선택한다.|
|GalReceiverService$11.onMediaMetadata b15e0+108, MicrophoneRecorder.microphoneRequestCallback c928c+82/+9c|앨범 아트 전용 작업, 마이크 AudioSourceThread와 세마포어 생성 경로가 있다.|PCM 수신 큐와 영상 큐를 공유한다는 증거가 없다.|
|VideoSink.init afd18+e, VideoSink 생성자 afce8+6|quick slot 12와 LinkedList 할당이 보인다.|이 목록을 네이티브 영상 큐로 세지 않았다.|

### JNI의 스레드 시작 주소 복원

pthread_create의 세 번째 인수 r2를 LDR 리터럴과 ADD PC로 계산하고 ELF 분기 및 가상 호출을 대조했다. 아래 행들은 조건부 경로다. 네 개가 항상 동시 실행된다는 의미가 아니다.

|생성 지점|시작 PC와 연결 지점|역할|
|---|---|---|
|9e6e4|9e6d2에서 9e6d6 − 0x9d = 9e639, 진입 9e638 → 9e678 → 9e330|AOA 초기화·장치 검색 분기. 9e46e에서 9e284로 연결된다. nativeInit 9e856에서 9e284로 직접 들어가는 분기도 있다.|
|9e2d2|9e2c2에서 9e2c6 − 0x451 = 9de75, 진입 9de74 → 9deb2 → 9dbe4|장치 초기화, 연결 통지(9dc30) 및 송신 스레드 생성 후 같은 스레드가 9dcf2 → 9d9d8 수신 루프를 돈다.|
|9dcc4|9dcb8에서 9dcbc + 0x3dd = 9e099, 진입 9e098 → 9e0ca → 9decc|송신 루프. 9df82에서 인코딩된 프레임을 얻고 9dfa0에서 LibUSBTransportMedium 표 +0x1c의 write(9b640)를 부른다. 종료 경로에 9dd4c join이 있다.|
|9d87e|9d87a에서 9d87e + 0x867 = 9e0e5, 진입 9e0e4|safe_shutdown의 별도 정리 경로다. 9e140의 Cond::wait를 송수신 큐 대기로 세지 않았다.|
|985c2|VideoDecoder::start → decoderThread 98230 → 가상 표 +52 → 985fc|영상 전용 소비자. H264Player::initQueue가 따로 요청하는 fsl_osal_thread_create(14820c)는 OMX 측 메시지 처리 계층이다.|

9de82, 9e0c4, 9e646은 각각 setpriority(0,0,−16)를 요청한다. 생성 직후 9e2f8, 9dce8, 9e70a에서도 정책 0 대상 pthread_setschedparam을 요청한다. 실제 커널 승인, 실행 순번, CPU 점유율이나 공정성은 이 코드로 측정하지 못한다.

## 2. USB → TLS → 라우터

1. LibUSBTransportMedium의 vtable 1897c8의 헤더 8바이트 다음 +0x18이 read 9b734다. 9da22에서 헤더 4바이트를 요청한다. 첫 타임아웃 인자는 9d9e4/9d9fa의 0이고 9db70을 지난 뒤에는 2,000이다. read의 9b75a–9b76a에서 이 값을 libusb_bulk_transfer의 여섯 번째 인수로 준다. 131,080바이트 스테이징의 위치와 끝은 [기존 분석](session.md)을 따른다.
2. 헤더 성공 시 9dab4 → a24fc는 헤더[2:4]의 big-endian 16비트 길이에 하위 플래그 1인 경우 4를 더한다. 9dadc에서 이 길이+4를 할당하고 9dafe에서 헤더를 복사한 뒤 9db1c에서 나머지를 읽는다. 여기서는 2,000을 직접 준다.
3. 헤더의 결과 1은 컨트롤러가 있으면 9da44 sendPingRequest로 이어진다. 본문의 결과 1은 9db20–9db50 로그 후 9db70으로 돌아가 **다시 헤더를 읽는다**. 이 분기에서 직전 본문을 같은 위치부터 계속 읽거나 해당 버퍼를 queueIncoming에 넘기지 않는다. 결과 2는 양쪽 모두 오류 정리 분기로 간다. 실제 타임아웃에서 경계가 유지되는지는 부분 전송량과 다음 read에 의존하므로 2세대에 그대로 적용하지 않는다.
4. 성공 시 9db6c → a1b88 → a1b8e → a3084 ChannelManager::queueIncoming이다. a30c4에서 decodeFrame을 먼저 수행한다. +0x818에 TLS 객체가 있고 flags & 8이면 a263c, a2666, a2680에서 복호화 입력·출력·잔량을 처리한다. SslWrapper::init은 메모리 BIO 두 개(+0xc, +0x10)와 SSL BIO(+0x14)를 준비해 a4670에서 SSL_set_bio를 호출한다. 수신은 +0xc에 BIO_write(a42ae), +0x14에서 BIO_read(a420a)하며 송신은 +0x14에 BIO_write(a42f2), +0x10에서 BIO_read(a41b8)한다. 이 함수들의 이름에 Pipeline이 들어가지만 별도 TLS 작업자 생성은 보이지 않는다. 양쪽이 같은 +0x818을 조회한다는 것만으로 2세대 TLS 객체의 동시 접근이 안전하다는 결론을 내릴 수 없다.
5. a30de에서 bit 2가 설정된 제어 프레임은 a30ea로 분리된다. 나머지는 a3110 checkFragment가 채널 번호 ×8 위치의 채널을 조회한다. 비어 있으면 FIRST(1) 또는 단일(3), 이전이 FIRST 또는 중간(0)이면 중간 또는 LAST(2)를 허용하는 경로다. a2f38–a2f4a에는 채널 0 이외의 비암호화 프레임을 거부하는 분기가 있다. a3126에서 수신 deque에 넣고 완성된 경우에만 a3140 framesToMessage, a316a routeMessage를 호출한다.
6. Channel의 송신 deque는 +0x10, 수신은 +0x38이다. enqueue는 각각 +0x64와 +0x60의 락으로 보호한다(a49e4, a4a08). ChannelManager가 채널 표를 조회할 때 쓰는 +0x808과 다르다. a3f44에서 타입 추출 후 a3f56의 가상 표 +0x14가 VideoSink에서는 a173c다. 데이터는 a18da(+0x28) → a4eac에서 10바이트 접두부를 건너뛰고 a4eda(+0xc) → 977c0 → 977d6(+8) → 99940 → 99966(+8) → 98440으로 전달된다. CODEC의 a18e8(+0x24) → a4ee0 분기와 구별한다. 수신 스레드에서 9846a의 복사와 목록 등록까지 수행하고 소비자만 별도 실행한다.

## 3. 송신 차례와 크레딧

- 97b6c–97b70은 VideoSink +0x1c에 30을 쓴다. a5114에서 codec 3 경로는 a512e sendConfig(2)를 호출한다. a1684–a168c에서 객체 +0x1c를 Config +0xc에 넣는다. 직렬화 함수 124c54–124c5a가 이 값을 필드 2로 쓰며 173c94의 Config::kMaxUnackedFieldNumber 값 역시 2다. 97b64의 영상 설정 30, 99af8의 FrameList 30, 99b04의 임계치 24와 구분된다.
- a1584 ackFrames는 세션과 수량을 0x8004로 직렬화한다. +4 활성 바이트가 참일 때 a15cc에서만 라우터에 넣는다. 라우터 a3df2 → a2fec → a2ff6 → a2f68은 채널 참조를 얻고 표 락을 푼 뒤 a2fc8에서 messageToFrames를 호출한다. a29b0에서 원본 메시지를 복사하고 0x3f01 미만은 한 조각, 그 이상은 최대 0x3f00(16,128)바이트 단위로 나눈다. 각 조각은 a2a7e에서 enqueueOutgoing, a2a84에서 Semaphore::up을 수행한다. 이 길이는 USB bulk 요청 크기와 다르다.
- 9df82 송신 호출은 a2d62의 Semaphore::down에서 대기할 수 있다. a2d72에서 extractEncodedFrame으로 진입해 +0x81c에 저장한 직전 채널의 다음 위치부터 256개 슬롯을 순환한다. a2d04에서 선택 채널을 저장하고 a2d0a에서 표 락을 푼 뒤 a2d18 dequeueOutgoing → a2d22 encodeFrame 순서다. ACK 함수를 호출하거나 송신 큐에 등록한 시각은 USB 전송 완료 시각과 다르다.

### ARM 분리 실행 결과

입력은 합성 값이다. 동적 재현 절차를 아래에 첨부했다. 실제 장치의 부하나 시간과 동일하다고 가정하지 않는다.

|초기 마지막 채널|입력 대기 수 0×2, 3×4, 4×2, 5×1, 255×2의 선택 순서|
|---|---|
|255|0, 3, 4, 5, 255, 0, 3, 4, 255, 3, 3|
|3|4, 5, 255, 0, 3, 4, 255, 0, 3, 3, 3|
|0|3, 4, 5, 255, 0, 3, 4, 255, 0, 3, 3|

세 경우 모두 마지막 추가 호출에서 비어 있는 256개 슬롯을 조사한 후 0을 반환했다. 표 선택은 실코드다. 큐 수량과 락, 인코딩은 대역이다. 실제 FIFO 경쟁과 타이밍은 측정하지 않았다.

### 프레임 반납과 ACK의 순서

빈 프레임 객체 한 개를 재사용 목록에서 빌려 세션 42로 공급했다. 98440과 98744의 순서를 바꾸고 985fc부터 98702 직전까지 실코드를 실행했다. FrameList 슬롯 0x189598+8/+12의 allocFrame과 returnFrame, DecoderH264::decodeFrame의 분기 자체는 순정이다. 압축 데이터 복사, 실제 표면 및 OMX 입력, 로깅, 시간, 락, ACK 내부는 대역이다.

|조건|실제 관찰한 순서|
|---|---|
|표면을 먼저 연결|PushData 진입(표식 0) → ACK 호출 986f2|
|표면 없이 받은 뒤 연결|ACK 호출 984ec → PushData 진입(표식 1) → ACK 호출 986f2|

9f7fc에서 반납하며 9fd96이 +33을 0으로 초기화한다. 그 뒤 986e6에서 같은 위치를 다시 검사한다. 두 경우 모두 객체가 재사용 목록에 돌아왔으며 마지막 표식은 0이었다. 이 실험은 단일 프레임과 명시한 조건에서 ACK 함수의 이중 호출이 가능함을 보여 준다. 실제 peer가 같은 프레임으로 처리하는지, 채널이 중간에 닫혔는지, 실제 송신 패킷 수는 별도 확인해야 한다. objdump가 a19cc를 ackFrames 근처로 표시해도 실제 분기 대상은 a15f4다. ACK 횟수에 포함하지 않았다.

## 4. GD13MY 적용 판단

|구조|2세대 적용 판단|
|---|---|
|수신·디코더 분리|[단일 슬롯 실험](../../testing/GD13MY_RC3_STAGE_COST.md)에서 수신 버퍼를 재사용해도 픽셀이 같고 PONG과 포커스 응답이 먼저 처리됐다. ACK 결정에 필요한 세션, 수량, 결과는 프레임을 돌려주기 전에 독립적으로 유지한다. 별도 TLS 작성자를 만들지 않는다.|
|다중 채널 송신|정상 GD13MY의 큰 미디어 메시지는 주로 수신 방향이다. 송신 라운드 로빈은 큰 송신 데이터가 작은 제어 응답을 막는다는 측정이 선행돼야 한다. 큐·세션 수명과 메모리 복사 부담을 감수할 근거가 현재 없다.|
|30개 수신 창|저사양 CE에서 2 MiB 상한 압축 패킷 30개만으로 최대 60 MiB다. 지연과 메모리 압박을 늘릴 수 있다. 기존 1개 크레딧을 보존한다.|
|선 ACK와 시간 초과|표면이 없는 동안 임의 승인하거나 본문 타임아웃 뒤 무조건 다음 헤더로 이동하지 않는다. 후방 화면 복귀와 USB 재연결은 실제 유효 화면·세션 상태를 다시 확인해야 한다.|


<details>
<summary>로컬 원본을 이용한 재현 코드</summary>

Python과 Unicorn의 ARM Thumb 모드를 사용한다. 이 해시의 매핑에서 파일 오프셋과 VA가 같은 영역만 읽는다. 다른 펌웨어에는 적용하지 않는다. 첫 부분의 대역은 채널 번호로 대기 수를 알려 주고 한 개씩 차감한다. 두 번째는 프레임 객체 한 개와 가상 함수 포인터를 배치한다. 첫 번째의 큐 대역과 두 번째의 ACK 대역은 서로 독립이다.

```python
from pathlib import Path
import struct, hashlib, collections
g=Path('D:/GD13MY-Dev-Interim/Workspace/gen4-gd/selected')
jni=(g/'lib/libautoreceiver_jni.so').read_bytes()

from unicorn import *
from unicorn.arm_const import *
assert hashlib.sha256(jni).hexdigest()=='4fe9e99f9f343776ce6f8bc7335d40f6da1ae4c8827a2a14c5b28d5eb2d8ff3e'
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
u.mem_map(0x80000,0x30000);u.mem_write(0x80000,jni[0x80000:0xb0000])
u.mem_map(0x1000000,0x30000)
cm=0x1000000; end=0x1020000
def put(a,n):u.mem_write(a,struct.pack('<I',n&0xffffffff))
def get(a):return struct.unpack('<I',u.mem_read(a,4))[0]
out=[];checks=[]
def stub(u,a,s,d):
 r0,r1=u.reg_read(UC_ARM_REG_R0),u.reg_read(UC_ARM_REG_R1)
 if a==0x97764:assert r1==cm+0x808
 if a==0xa4778:
  checks.append(r0&255)
  u.reg_write(UC_ARM_REG_R0,int(q[r0&255]>0))
 if a==0xa2c7c:
  u.mem_write(r0,bytes(u.mem_read(r1,8)))
 if a==0xa4838:
  ch=r1&255
  assert q[ch]>0
  out.append(ch);q[ch]-=1;put(r0,0)
 u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
for a in [0x97764,0xa4778,0xa2c7c,0x9773c,0xa4838,0xa26e0,0xa2514,0xa2c9c]:u.hook_add(UC_HOOK_CODE,stub,begin=a,end=a)
for i in range(256): put(cm+i*8+4,cm+0x4000+i)
for initial in (255,3,0):
 q=collections.Counter({0:2,3:4,4:2,5:1,255:2});out=[]
 put(cm+0x81c,initial)
 for i in range(12):
  checks=[]
  u.reg_write(UC_ARM_REG_R0,cm);u.reg_write(UC_ARM_REG_R1,cm+0x2000);u.reg_write(UC_ARM_REG_SP,cm+0x1f000);u.reg_write(UC_ARM_REG_LR,end|1)
  u.emu_start(0xa2cad,end,count=20000)
  assert u.reg_read(UC_ARM_REG_PC)==end and u.reg_read(UC_ARM_REG_R0)==int(i<11)
 print(initial,out,len(checks),get(cm+0x81c))

# Reinitialize the CPU to remove all scheduler hooks.

from unicorn import *
from unicorn.arm_const import *
assert hashlib.sha256(jni).hexdigest()=='4fe9e99f9f343776ce6f8bc7335d40f6da1ae4c8827a2a14c5b28d5eb2d8ff3e'
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
u.mem_map(0x80000,0x30000);u.mem_write(0x80000,jni[0x80000:0xb0000])
u.mem_map(0x1000000,0x30000)
cm=0x1000000; end=0x1020000
def put(a,n):u.mem_write(a,struct.pack('<I',n&0xffffffff))
def get(a):return struct.unpack('<I',u.mem_read(a,4))[0]

u.reg_write(UC_ARM_REG_C1_C0_2,0xf00000)
u.reg_write(UC_ARM_REG_FPEXC,0x40000000)
u.mem_map(0x140000,0x60000);u.mem_write(0x140000,jni[0x140000:0x1a0000])
vd=cm;dec=cm+0x2000;frm=cm+0x4000;st=cm+0x1f000
def stub(u,a,s,d):
 r0,r1,r2=[u.reg_read(UC_ARM_REG_R0+i) for i in range(3)]
 if a==0xa1584:
  assert (r1,r2)==(42,1)
  trace.append(('ack',hex((u.reg_read(UC_ARM_REG_LR)&~1)-4)))
 if a==0x1478d8:
  trace.append(('push',get(frm+32)>>8&255));u.reg_write(UC_ARM_REG_R0,0)
 u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
for a in [0x97764,0x9773c,0x97734,0x98c30,0x9c034,0x9fe68,0x8c778,0x9fa0c,0x1478d8,0xa1584]:u.hook_add(UC_HOOK_CODE,stub,begin=a,end=a)
def run(fn,r1,until=end):
 u.reg_write(UC_ARM_REG_R0,vd);u.reg_write(UC_ARM_REG_R1,r1);u.reg_write(UC_ARM_REG_SP,st);u.reg_write(UC_ARM_REG_LR,end|1)
 u.emu_start(fn|1,until,count=3000)
 assert u.reg_read(UC_ARM_REG_PC)==until
for surface in (1,0):
 trace=[]
 u.mem_write(cm,bytes(0x5000))
 put(vd,0x189550);put(vd+4,0x189598);put(vd+8,1);put(vd+12,30);put(vd+16,frm);put(vd+36,dec);put(vd+48,1);put(vd+72,24);put(vd+76,cm+0x6000)
 put(frm+36,vd+4);put(dec,0x189968);put(dec+16,1);put(dec+44,1)
 if surface:run(0x98744,1)
 run(0x98440,42)
 assert get(vd+56)==frm
 if not surface:run(0x98744,1)
 run(0x985fc,0,0x98702)
 print(surface,trace,get(frm+32)>>8&255,get(vd+16)==frm)
```
</details>
