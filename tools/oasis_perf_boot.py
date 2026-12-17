"""Disposable stock WinCE boot probe; imports emulator from --repo, no USB.

Samples the existing LCD scanout at the viewer's normal publish cadence. It
stops at the stock enabled warning signature, blocked guest, or watchdog. No
firmware, input images, kernel or calibration files are changed.
"""
import argparse,cProfile,json,os,sys,time,hashlib,ctypes,copy
from pathlib import Path
from queue import SimpleQueue
from threading import Event, Thread
import psutil
from oasis_guest_guard import known_guest_candidate
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--profile',action='store_true');p.add_argument('--seconds',type=int,default=900);p.add_argument('--diagnostic-assist',action='store_true',help='Existing viewer R4-changing navigation routing; NOT unmodified stock boot');p.add_argument('--through-menu',action='store_true',help='Tap consent then request menu using the existing viewer input path');p.add_argument('--software-gl-app',type=Path,help='Optional local stock navigation executable for the existing GL model');p.add_argument('--fast-cpsr-experiment',action='store_true',help='Research-only direct Unicorn CPSR read in poll_irq');p.add_argument('--guest-rtc',action='store_true',help='Use current viewer Epson RTC model; no persisted RTC state');p.add_argument('--diagnostic-gnb',action='store_true',help='Use existing simulated GNB, including its fixed startup message; not real GPS');p.add_argument('--phase-profile',action='store_true',help='Measure nested selected emulator boundary wall/thread CPU times');p.add_argument('--cached-scanout-experiment',action='store_true',help='Research-only full Unicorn framebuffer reads with bounded immutable snapshot reuse');p.add_argument('--irq-active-count',action='store_true',help='Instrument due IRQ polls; adds Python overhead');p.add_argument('--calibration-observe',action='store_true',help='Observe calibration targets without injecting extra input');p.add_argument('--calibration-call-trace',action='store_true',help='Trace pinned stock TouchCalibrate call and return');p.add_argument('--calibration-driver-trace',action='store_true',help='Trace synthetic touch-driver replies during calibration');p.add_argument('--calibration-drop-second-test',action='store_true',help='FAULT TEST: discard one synthetic second-target burst');p.add_argument('--calibration-retry-fault-test',action='store_true',help='FAULT TEST: retry that injected loss once after idle');p.add_argument('--timer-pc-sampler',type=Path,help='Research-only native GPTIMER1 read PC sampler DLL');p.add_argument('--timer-stack-sampler',type=Path,help='Read-only, bounded stack samples for the synthetic fault test');p.add_argument('--irq-mask-sampler',type=Path,help='Sample CPSR at scheduled native-clock services');p.add_argument('--block-sampler',type=Path,help='Sample guest PCs at scheduled native-clock services');p.add_argument('--mmc-read-trace',action='store_true',help='Record bounded virtual MMC read LBA and timestamps');p.add_argument('--fat-extent-trace',action='store_true',help='Observe two pinned FAT extent instructions');p.add_argument('--fat-open-trace',action='store_true',help='Observe only stock target map file open context');p.add_argument('--fat-read-trace',action='store_true',help='Link stock target file context to FSD read and extent');p.add_argument('--mmc-host-io-trace',action='store_true',help='Measure backing-file seek/read calls, not physical MMC latency');p.add_argument('--fat-phase-profile',action='store_true',help='Snapshot phase counters for target FAT extent');p.add_argument('--fat-block-histogram',type=Path,help='Count block callbacks in target FAT scope using a research DLL');p.add_argument('--legacy-calibration',action='store_true',help='Probe only: use original per-pixel calibration confirmation');p.add_argument('--native-rgb565-validation',type=Path,help='One opt-in stock boot and virtual-rear audit');a=p.parse_args()
if a.out.exists() or (a.out.parent.exists() and any(a.out.parent.glob(a.out.name+'.*'))):p.error('output prefix already exists')
if a.seconds<1:p.error('seconds must be positive')
if a.native_rgb565_validation and (not a.through_menu or a.seconds>180 or not a.native_rgb565_validation.is_file()):p.error('native validation requires --through-menu, DLL, and at most 180 seconds')
if a.diagnostic_gnb and not a.guest_rtc:p.error('GNB comparison requires the RTC model')
if a.fast_cpsr_experiment and a.phase_profile:p.error('Select one timing experiment at a time')
if a.irq_active_count and a.fast_cpsr_experiment:p.error('Cannot combine IRQ counting with CPSR experiment')
if a.calibration_observe and not a.through_menu:p.error('Calibration observation requires --through-menu')
if a.calibration_call_trace and not a.through_menu:p.error('Calibration call tracing requires --through-menu')
if a.calibration_driver_trace and not (a.calibration_call_trace and a.calibration_observe):p.error('Driver tracing requires calibration call and target observation')
if a.calibration_drop_second_test and not a.calibration_driver_trace:p.error('Synthetic contact loss requires driver tracing')
if a.calibration_retry_fault_test and not a.calibration_drop_second_test:p.error('Synthetic retry requires deliberate contact loss')
if (a.timer_pc_sampler or a.timer_stack_sampler) and not a.calibration_retry_fault_test:p.error('Timer sampler requires the isolated synthetic retry test')
if sum(bool(x) for x in (a.timer_pc_sampler,a.timer_stack_sampler,a.irq_mask_sampler,a.block_sampler,a.fat_block_histogram))>1:p.error('Select only one native sampler')
if a.cached_scanout_experiment and a.phase_profile:p.error('Measure cached scanout without the instance-level phase wrapper')
if a.fat_open_trace and not a.fat_extent_trace:p.error('File open trace requires extent trace')
if a.fat_read_trace and not a.fat_open_trace:p.error('File read trace requires file open trace')
if a.fat_phase_profile and not (a.phase_profile and a.fat_extent_trace):p.error('FAT phase profile requires --phase-profile and --fat-extent-trace')
if a.fat_block_histogram and not a.fat_read_trace:p.error('FAT block histogram requires --fat-read-trace')
sys.path[:0]=[str(a.repo/'tools'),str(a.repo/'src')]
import view_gd13my as v
from gd13my_display import LcdDisplay
if a.legacy_calibration:
 from oasis_calibration_reference import install_legacy_calibration
 install_legacy_calibration(LcdDisplay)
KERNEL=Path('D:/gd13my-h264-neon/firmware/extracted/GD13MY/BSP/0002dfc7_kernel')
DISK=Path('D:/gd13my-h264-neon/build/recovery/media/gd13my-media-v2.img')
APP=Path('C:/Users/Admin/astra27/geometry/stock-guarded.img')
CLOCK=Path('D:/gd13my-h264-neon/build/gd13my-block-clock.dll')
if a.timer_pc_sampler:CLOCK=a.timer_pc_sampler.resolve()
if a.timer_stack_sampler:CLOCK=a.timer_stack_sampler.resolve()
if a.irq_mask_sampler:CLOCK=a.irq_mask_sampler.resolve()
if a.block_sampler:CLOCK=a.block_sampler.resolve()
if a.fat_block_histogram:CLOCK=a.fat_block_histogram.resolve()
if not all(x.is_file() for x in (KERNEL,DISK,APP,CLOCK)):p.error('stock image or clock DLL missing')
if psutil.disk_usage('D:/').free<8*1024**3:p.error('D: requires 8 GiB free')
if psutil.virtual_memory().available<512*1024**2:p.error('available RAM below 512 MiB')
own_pids={os.getpid(),*(parent.pid for parent in psutil.Process().parents())}
for proc in psutil.process_iter(['pid','name','cmdline']):
 try:
  if proc.pid in own_pids:continue
  if known_guest_candidate(proc.info['name'],proc.info['cmdline']):p.error(f'another guest candidate is active: pid {proc.pid}')
 except (psutil.NoSuchProcess,psutil.AccessDenied):continue
os.environ['GD13MY_CLOCK_DLL']=str(CLOCK)
a.out.parent.mkdir(parents=True,exist_ok=True)
host_available_before=psutil.virtual_memory().available
closing=Event();events=[];wall=time.monotonic();cpu=time.process_time();process=psutil.Process()
memory_watch_stop=Event();host_available_min=[host_available_before];memory_abort=[False]
def memory_watch():
 while not memory_watch_stop.wait(1):
  available=psutil.virtual_memory().available
  host_available_min[0]=min(host_available_min[0],available)
  if available < 256*1024**2:
   memory_abort[0]=True;closing.set();break
memory_watcher=Thread(target=memory_watch,daemon=True);memory_watcher.start()
# Stock .061 normal enabled button sampled from existing tested UI contract.
samples=((367,420,b'\0\0\0'),(395,430,b'\0\0\0'),(431,440,b'\0\0\0'),(400,409,b'\xce\xd7\xde'),(400,379,b'\x08\x18\x31'))
navi_markers={b'CNaviMngr::InitNavi_Step1() ': 'navi-step1-start',b'CNaviMngr::InitNavi_Step1() : End': 'navi-step1-end',b'CNaviMngr::InitMap() : Begin': 'navi-init-map-start',b'CNaviMngr::SetRegPointInfoToMd() end':'navi-init-map-section-end',b'CNaviMngr::InitNavi_Step2()':'navi-step2-start',b'CHcsBackup::SetCfgInfoToCore()':'navi-backup-restore',b'CNaviMngr::CreateCore_DSIM()':'navi-create-dsim'}
class Sink:
 def put(self,message):pass
class Probe(v.WindowedRun):
 marker=False;matched=False;start_sent=False
 agreed=False;ready_recorded=False;menu_sent_by_probe=False;menu_observed=False;ready_frame_recorded=False;menu_frame_recorded=False
 def __init__(self,*args,**kwargs):
  super().__init__(*args,**kwargs);self.probe_start=time.monotonic();self.probe_cpu=time.process_time()
  self.navi_scan_offset=0;self.navi_seen=set()
  self.observed_calibration_target=None
  self.rgb_reverse_sent=False;self.rgb_rear_done=False;self.rgb_checkpoints=[]
  self.calibration_fault_retried=False
  if a.timer_pc_sampler:
   from oasis_timer_pc_sampler import TimerPcSampler
   if self._native_clock is None:raise ValueError('Timer PC sampler requires native clock')
   self.timer_pc_sampler=TimerPcSampler(self._native_clock.library)
  if a.timer_stack_sampler:
   from oasis_timer_stack_sampler import TimerStackSampler
   if self._native_clock is None:raise ValueError('Timer stack sampler requires native clock')
   self.timer_stack_sampler=TimerStackSampler(self._native_clock.library,self.cpu,self.contains_ram)
  if a.irq_mask_sampler:
   from oasis_irq_mask_sampler import IrqMaskSampler
   if self._native_clock is None:raise ValueError('IRQ mask sampler requires native clock')
   self.irq_mask_sampler=IrqMaskSampler(self._native_clock.library);self.irq_mask_sampler.enable()
  if a.block_sampler:
   from oasis_block_sampler import BlockSampler
   if self._native_clock is None:raise ValueError('Block sampler requires native clock')
   self.block_sampler=BlockSampler(self._native_clock.library,self.cpu,self.locate);self.block_sampler.enable()
  if a.mmc_read_trace:
   from collections import deque
   from oasis_mmc_read_trace import ReadTrace,partition_table
   if self.card is None:raise ValueError('MMC trace requires a virtual card')
   self.mmc_trace=ReadTrace(self.clock_ticks)
   for prior in self.card.read_requests:deque.append(self.mmc_trace,prior)
   self.card.read_requests=self.mmc_trace;self.mmc_partitions=partition_table(DISK)
  if a.mmc_host_io_trace:
   from oasis_mmc_host_io_trace import HostIoTrace
   if self.card is None:raise ValueError('MMC host I/O trace requires a virtual card')
   self.host_io_trace=HostIoTrace(self.card.image);self.card.image=self.host_io_trace
  if a.fat_extent_trace:
   from oasis_fat_extent_trace import ExtentTrace
   self.fat_extent_trace=ExtentTrace(self.cpu,self.clock_ticks);self.fat_extent_trace.attach()
  if a.fat_open_trace:
   from oasis_fat_open_trace import OpenTrace
   self.fat_open_trace=OpenTrace(self.cpu,self.clock_ticks,self.fat_extent_trace.owner_ids)
   self.fat_extent_trace.open_context=self.fat_open_trace.target_active;self.fat_open_trace.attach()
  if a.fat_read_trace:
   from oasis_fat_read_trace import FileReadTrace
   self.fat_read_trace=FileReadTrace(self.cpu,self.clock_ticks,self.fat_open_trace)
   self.fat_extent_trace.read_context=self.fat_read_trace.context_info;self.fat_read_trace.attach()
  if a.fat_block_histogram:
   from oasis_fat_block_histogram import FatBlockHistogram,TargetScope
   if self._native_clock is None:raise ValueError('FAT histogram requires native clock')
   self.fat_histogram=FatBlockHistogram(self._native_clock.library)
   self.fat_histogram_scope=TargetScope(self.cpu,self.fat_histogram,self.fat_read_trace);self.fat_histogram_scope.attach()
  if a.calibration_call_trace:
   from unicorn import UC_HOOK_CODE
   from unicorn.arm_const import UC_ARM_REG_R0
   from gd13my_arm import translate
   self.calibration_trace_ignored=0
   self.calibration_call_active=False
   expected={0x11628:bytes.fromhex('aa0000eb'),0x1162c:bytes.fromhex('e0119fe5')}
   def trace_calibration(cpu,address,size,_):
    if address not in expected or size!=4:return
    mapping=translate(cpu,address)
    physical=0x80d60000+(address-0x11000)
    if not mapping or mapping.physical!=physical or not self.contains_ram(physical,4) or bytes(cpu.mem_read(physical,4))!=expected[address]:
     self.calibration_trace_ignored+=1;return
    record=dict(event='touchcalibrate-call' if address==0x11628 else 'touchcalibrate-return',
                wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),physical=hex(physical))
    if address==0x1162c:record['return_value']=cpu.reg_read(UC_ARM_REG_R0)
    self.calibration_call_active=address==0x11628
    events.append(record)
   self.cpu.hook_add(UC_HOOK_CODE,trace_calibration,begin=0x11628,end=0x1162c)
   if a.calibration_driver_trace:
    from oasis_touch_decode import decode_driver_reply
    self.calibration_driver_seen=0
    self.calibration_driver_ignored=0
    def trace_driver(cpu,address,size,_):
     if not self.calibration_call_active:return
     mapping=translate(cpu,address)
     if size!=4 or not mapping or mapping.physical is None or not self.contains_ram(mapping.physical,4) or bytes(cpu.mem_read(mapping.physical,4))!=bytes.fromhex('20e4a0e1'):
      self.calibration_driver_ignored+=1;return
     self.calibration_driver_seen+=1
     if self.calibration_driver_seen>512:return
     raw=cpu.reg_read(UC_ARM_REG_R0)
     status,x,y=decode_driver_reply(raw)
     events.append(dict(event='touch-driver-reply',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),
                        raw=hex(raw),status=status,x=x,y=y,physical=hex(mapping.physical),
                        touch_samples=self.touch.consumed))
    self.cpu.hook_add(UC_HOOK_CODE,trace_driver,begin=0xc084136c,end=0xc084136c)
  self.phase_metrics={}
  if a.irq_active_count:
   self.irq_active_counts={'due_active':0,'due_idle':0,'early':0}
   old_poll=self.poll_irq
   def counted_poll(cpu,address):
    intc=self.irq_controller
    key='early' if intc is None or self.clock_units < self.irq_poll_at else ('due_active' if intc.active is not None else 'due_idle')
    self.irq_active_counts[key]+=1
    return old_poll(cpu,address)
   self.poll_irq=counted_poll
  if a.phase_profile:
   def instrument(obj,method,key):
    old=getattr(obj,method);entry=self.phase_metrics[key]={'calls':0,'wall_ns':0,'thread_cpu_ns':0}
    def wrapped(*args,**kwargs):
     start=time.perf_counter_ns();cpu_start=time.thread_time_ns()
     try:return old(*args,**kwargs)
     finally:
      entry['calls']+=1;entry['wall_ns']+=time.perf_counter_ns()-start;entry['thread_cpu_ns']+=time.thread_time_ns()-cpu_start
    setattr(obj,method,wrapped)
   instrument(self,'poll_irq','irq_poll');instrument(self,'poll_devices','devices_poll')
   instrument(self.card,'command','mmc_command');instrument(self.card.image,'read','backing_read')
   instrument(self.display,'capture_rgb','lcd_capture');instrument(self.uart,'write','uart_write');instrument(self,'flush_serial','serial_flush')
   if a.fat_phase_profile:
    self.fat_extent_trace.profile_cluster=322478
    self.fat_extent_trace.profile_snapshot=lambda:copy.deepcopy(self.phase_metrics)
  if a.cached_scanout_experiment:
   from oasis_perf_snapshot import install_snapshot_reader
   self.snapshot_reader=install_snapshot_reader(self)
  if a.through_menu:
   original_transfer=self.touch.transfer;seen_contacts=set();contact=((400 & 0x300)<<12)|((420 & 0x300)<<8)|((400 & 0xff)<<8)|(420 & 0xff)
   if a.calibration_drop_second_test:
    from oasis_calibration_fault import DropOneContactBurst
    self.calibration_fault=DropOneContactBurst()
   def touch_transfer(word):
    reply=original_transfer(word)
    if self.matched and reply in (0xc1000000|contact,0xc0000000|contact) and reply not in seen_contacts:
     seen_contacts.add(reply)
     events.append(dict(event='consent-spi-down' if reply & 0x01000000 else 'consent-spi-up',wall_s=time.monotonic()-wall,cpu_s=time.process_time()-cpu,ticks=self.clock_ticks(),phase_metrics=copy.deepcopy(self.phase_metrics) if a.phase_profile else None))
    if a.calibration_drop_second_test and self.calibration_call_active:
     dropped_before=self.calibration_fault.dropped
     reply=self.calibration_fault.apply(reply)
     if not dropped_before and self.calibration_fault.dropped:
      events.append(dict(event='synthetic-contact-loss-start',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),touch_samples=self.touch.consumed))
    return reply
   self.touch.transfer=touch_transfer
  if a.diagnostic_gnb:
   gpio=self.irq_controller.sources[29];previous_output=gpio.output_changed;self.gnb_edges={'asserted':0,'released':0,'release_to_assert_ticks':[]};last_release=[None]
   def observe_reset(changed,value):
    if changed & 2:
     now_ticks=self.clock_ticks()
     self.gnb_edges['asserted' if value & 2 else 'released']+=1
     if value & 2 and last_release[0] is not None:
      self.gnb_edges['release_to_assert_ticks'].append(now_ticks-last_release[0]);last_release[0]=None
     elif not value & 2:last_release[0]=now_ticks
    previous_output(changed,value)
   gpio.output_changed=observe_reset
  if a.fast_cpsr_experiment:
   from unicorn import UcError
   from unicorn.arm_const import UC_ARM_REG_CPSR
   from unicorn.unicorn_py3.unicorn import uclib
   from gd13my_arm import exception_entry
   cpsr_value=self.cpu._select_reg_class(UC_ARM_REG_CPSR)();cpsr_ptr=ctypes.byref(cpsr_value);read=uclib.uc_reg_read
   def poll_irq(cpu,address):
    intc=self.irq_controller
    if intc is None or self.clock_units < self.irq_poll_at:return
    self.irq_poll_at=self.clock_units+1024
    status=read(cpu._uch,UC_ARM_REG_CPSR,cpsr_ptr)
    if status:raise UcError(status,UC_ARM_REG_CPSR)
    cpsr=cpsr_value.value
    pending=intc.pending() if not cpsr & 0x80 and intc.active is None else []
    if pending:
     intc.active=pending[0];self.irq_counts[intc.active]+=1
     exception_entry(cpu,cpsr,address,vector_offset=0x18,mode=0x12,return_offset=4,mask_async=True)
   self.poll_irq=poll_irq
  events.append(dict(event='guest-initialized',wall_s=self.probe_start-wall,cpu_s=self.probe_cpu-cpu,native_clock=self._native_clock is not None))
 def poll_devices(self,engine):
  super().poll_devices(engine)
  if not a.diagnostic_assist and not self.start_sent and all(m in self.uart.output for m in (b'Complete register process -- PATH_Av',b'Calib file write BuffLen')):
   self.start_sent=True;self.micom.reply(v.NAVIGATION_START_PACKET)
   events.append(dict(event='virtual-micom-navigation-input',wall_s=time.monotonic()-wall,cpu_s=time.process_time()-cpu,ticks=self.clock_ticks()))
 def run(self,*args,**kwargs):
  result=super().run(*args,**kwargs)
  if a.calibration_call_trace:events.append(dict(event='calibration-trace-count',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),ignored=self.calibration_trace_ignored))
  if a.calibration_driver_trace:events.append(dict(event='calibration-driver-count',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),seen=self.calibration_driver_seen,ignored=self.calibration_driver_ignored,dropped=max(0,self.calibration_driver_seen-512)))
  if a.calibration_drop_second_test:events.append(dict(event='synthetic-contact-loss-count',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),dropped=self.calibration_fault.dropped))
  if a.timer_pc_sampler and self.calibration_fault_retried:events.append(dict(event='timer-pc-sampler',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),data=self.timer_pc_sampler.report()))
  if a.timer_stack_sampler and self.calibration_fault_retried:events.append(dict(event='timer-stack-sampler',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),data=self.timer_stack_sampler.report()))
  if a.irq_mask_sampler:events.append(dict(event='irq-mask-sampler',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),data=self.irq_mask_sampler.report()))
  if a.block_sampler:events.append(dict(event='block-sampler',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),data=self.block_sampler.report()))
  if a.mmc_read_trace:events.append(dict(event='mmc-read-trace',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),data=self.mmc_trace.report(self.card.first_lba,self.mmc_partitions)))
  if a.mmc_host_io_trace:events.append(dict(event='mmc-host-io-trace',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),data=self.host_io_trace.report()))
  if a.fat_extent_trace:events.append(dict(event='fat-extent-trace',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),data=self.fat_extent_trace.report()))
  if a.fat_open_trace:events.append(dict(event='fat-open-trace',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),data=self.fat_open_trace.report()))
  if a.fat_read_trace:events.append(dict(event='fat-read-trace',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),data=self.fat_read_trace.report()))
  if a.native_rgb565_validation:events.append(dict(event='native-rgb565-checkpoints',data=self.rgb_checkpoints))
  if a.fat_block_histogram:events.append(dict(event='fat-block-histogram',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),data=self.fat_histogram_scope.report()))
  if a.irq_active_count:events.append(dict(event='irq-active-counts',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),counts=self.irq_active_counts))
  if a.cached_scanout_experiment:events.append(dict(event='cached-scanout-stats',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),hits=self.snapshot_reader.hits,misses=self.snapshot_reader.misses,changes=self.snapshot_reader.changes,fallbacks=self.snapshot_reader.fallbacks,size_counts=dict(self.snapshot_reader.size_counts)))
  if a.phase_profile:events.append(dict(event='phase-profile-snapshot',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),phase_metrics=copy.deepcopy(self.phase_metrics)))
  if a.diagnostic_gnb:events.append(dict(event='gnb-reset-edge-counts',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),edges=dict(self.gnb_edges),state=self.gnss.state,transmitted=self.gnss.transmitted))
  if result.get('stop')=='guest_idle' and not self.matched:
   events.append(dict(event='guest-idle-without-consent',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),
                      nav_input=self.start_sent,calibration_queued=sorted(self.calibration_points),
                      touch_samples=self.touch.consumed,touch_pending=self.touch.pending is not None,
                      visible_unfiltered=self.display.calibration_contact(set()) if a.through_menu else None))
   if a.calibration_retry_fault_test:
    from oasis_calibration_fault import isolated_retry_allowed
    target=self.display.calibration_contact(set())
    if isolated_retry_allowed(dropped=self.calibration_fault.dropped,pending=self.touch.pending is not None,
                              queue_empty=self.pointer.empty(),held=self.held_contact,visible=target,
                              visited=self.calibration_points,already_retried=self.calibration_fault_retried):
     self.calibration_fault_retried=True
     if a.timer_pc_sampler:self.timer_pc_sampler.enable()
     if a.timer_stack_sampler:self.timer_stack_sampler.enable()
     for _ in range(34):self.pointer.put((*target,True))
     self.pointer.put((*target,False))
     events.append(dict(event='synthetic-fault-retry-queued',wall_s=time.monotonic()-wall,ticks=self.clock_ticks(),target=target,touch_samples=self.touch.consumed))
   # The windowed runner may have queued touch-calibration input and is
   # responsible for resuming idle guests. In assisted through-menu trials,
   # let it service that input until the normal deadline. The unassisted
   # baseline continues to stop at idle as before.
   if not (a.diagnostic_assist and a.through_menu):closing.set()
  return result
 def rgb_check(self,label):
  if not a.native_rgb565_validation:return
  from gd13my_display import scanout_png
  before=getattr(self.display,'_last_capture',None)
  if not before or not before[1]:raise ValueError('missing composited frame')
  ref=copy.copy(self.display);ref._rgb565_blender=None;ref._last_scanout=ref._last_capture=None
  check=ref._capture_rgb(self.cpu.mem_read,self.contains_ram)
  if check!=before:raise ValueError('native RGB565 fixed-frame mismatch: '+label)
  frame=before[1];Path(str(a.out)+'.'+label+'.png').write_bytes(scanout_png(before[0]['width'],before[0]['height'],frame))
  helper=getattr(self.display,'_rgb565_blender',None)
  self.rgb_checkpoints.append(dict(label=label,ticks=self.clock_ticks(),wall_s=time.monotonic()-wall,native_calls=helper.calls if helper else None,lcd_stats=copy.deepcopy(self.lcd_stats),frame_sha256=hashlib.sha256(frame).hexdigest(),camera_frames=self.rear_camera.frames if self.rear_camera else None,uyvy_planes=before[0].get('uyvy_planes',0)))
 def publish_frame(self):
  prior_frame=self.last_frame;prior_ready=self.ready_recorded;prior_menu=self.menu_observed
  prior_calibration=self.calibration_points.copy() if a.through_menu else None
  super().publish_frame();now=time.monotonic();ticks=self.clock_ticks();serial=self.uart.output
  if prior_calibration is not None:
   for x,y in sorted(self.calibration_points-prior_calibration):
    events.append(dict(event='calibration-contact-queued',wall_s=now-wall,ticks=ticks,
                       x=x,y=y,touch_samples=self.touch.consumed))
  if a.calibration_observe and b'Run Touch_Calib.EXE' in serial and b'Calib file write BuffLen' not in serial:
   target=self.display.calibration_contact(set())
   if target != self.observed_calibration_target:
    events.append(dict(event='calibration-target-observed',wall_s=now-wall,ticks=ticks,
                       target=target,touch_samples=self.touch.consumed,
                       queued=sorted(self.calibration_points)))
    self.observed_calibration_target=target
  if a.through_menu:
   tail=serial[max(0,self.navi_scan_offset-128):]
   for marker,name in navi_markers.items():
    if name not in self.navi_seen and marker in tail:
     self.navi_seen.add(name);events.append(dict(event=name,wall_s=now-wall,cpu_s=time.process_time()-cpu,ticks=ticks,phase_metrics=copy.deepcopy(self.phase_metrics) if a.phase_profile else None,irq_samples=self.irq_mask_sampler.report() if a.irq_mask_sampler else None))
   self.navi_scan_offset=len(serial)
  changed=self.last_frame is not None and self.last_frame is not prior_frame
  if not self.marker and b'Showing NAVI AGREE BUTTON' in serial:
   self.marker=True;events.append(dict(event='consent-log',wall_s=now-wall,cpu_s=time.process_time()-cpu,ticks=ticks))
  if not self.matched and self.display.scanout_matches(800,480,samples):
   self.matched=True;events.append(dict(event='consent-pixels',wall_s=now-wall,cpu_s=time.process_time()-cpu,ticks=ticks,serial_marker=self.marker,lcd_stats=copy.deepcopy(self.lcd_stats)))
   if a.through_menu:
    self.rgb_check('consent')
    for _ in range(12):self.pointer.put((400,420,True))
    self.pointer.put((400,420,False))
    events.append(dict(event='consent-touch-queued',wall_s=now-wall,ticks=ticks))
   else:
    closing.set();self.cpu.emu_stop()
  if a.through_menu and self.matched:
   if not self.agreed and b'CMAP::APP_AGREE_NAVI2CUBIS()' in serial:
    self.agreed=True;events.append(dict(event='consent-ack',wall_s=now-wall,cpu_s=time.process_time()-cpu,ticks=ticks,phase_metrics=copy.deepcopy(self.phase_metrics) if a.phase_profile else None))
   if self.navigation_ready and not self.ready_recorded:
    self.ready_recorded=True;events.append(dict(event='navigation-ready-log',wall_s=now-wall,cpu_s=time.process_time()-cpu,ticks=ticks))
    self.menu_button.set();self.menu_sent_by_probe=True
    events.append(dict(event='menu-request-queued',wall_s=now-wall,ticks=ticks))
   if self.menu_sent_by_probe and not self.menu_observed and v.NAVIGATION_MENU_ACK in serial:
    self.menu_observed=True;events.append(dict(event='menu-ack-log',wall_s=now-wall,cpu_s=time.process_time()-cpu,ticks=ticks))
   if changed and prior_ready and not self.ready_frame_recorded:
    self.ready_frame_recorded=True;events.append(dict(event='frame-changed-after-navigation-ready',wall_s=now-wall,cpu_s=time.process_time()-cpu,ticks=ticks))
   if changed and prior_menu and not self.menu_frame_recorded:
    self.menu_frame_recorded=True;events.append(dict(event='frame-changed-after-menu-ack',wall_s=now-wall,cpu_s=time.process_time()-cpu,ticks=ticks))
    if a.native_rgb565_validation:
     self.rgb_check('map');self.controls.put(('reverse',True));self.rgb_reverse_sent=True
     events.append(dict(event='virtual-reverse-queued',wall_s=now-wall,ticks=ticks))
    else:
     closing.set();self.cpu.emu_stop()
   if a.native_rgb565_validation and self.rgb_reverse_sent and not self.rgb_rear_done and changed and self.rear_camera and self.rear_camera.frames:
    self.rgb_check('rear');self.rgb_rear_done=True
    events.append(dict(event='virtual-rear-frame-captured',wall_s=now-wall,ticks=ticks,camera_frames=self.rear_camera.frames))
    closing.set();self.cpu.emu_stop()
v.WindowedRun=Probe
profile=cProfile.Profile() if a.profile else None
if profile:profile.enable()
try:
 v.boot(KERNEL,DISK,a.seconds,Sink(),SimpleQueue(),Event(),closing,a.out,None,2,a.software_gl_app,a.diagnostic_assist,False,APP,None,None,SimpleQueue(),auto_calibrate=True,boot_clock_units=4500000,native_rgb565_key=a.native_rgb565_validation,virtual_camera=bool(a.native_rgb565_validation),**({'guest_rtc':True} if a.guest_rtc else {}),**({'virtual_gps':True,'gps_protocol':'gnb'} if a.diagnostic_gnb else {}))
finally:
 memory_watch_stop.set();memory_watcher.join()
 if profile:
  profile.disable();profile.dump_stats(str(a.out)+'.pstats')
mem=process.memory_info()
result={'events':events,'wall_s':time.monotonic()-wall,'cpu_s':time.process_time()-cpu,'rss_bytes':mem.rss,'peak_rss_bytes':getattr(mem,'peak_wset',None),'process_page_faults':getattr(mem,'num_page_faults',None),'host_available_before_bytes':host_available_before,'host_available_min_bytes':host_available_min[0],'host_memory_abort':memory_abort[0],'host_available_after_bytes':psutil.virtual_memory().available,'profile_enabled':bool(profile),'input':{'app_sha256':hashlib.file_digest(APP.open('rb'),'sha256').hexdigest(),'kernel_sha256':hashlib.file_digest(KERNEL.open('rb'),'sha256').hexdigest(),'disk_size':DISK.stat().st_size,'app_path':str(APP),'disk_path':str(DISK),'software_gl_sha256':hashlib.file_digest(a.software_gl_app.open('rb'),'sha256').hexdigest() if a.software_gl_app else None},'conditions':{'clock_units_per_s':4500000,'display_mode':2,'auto_calibrate':True,'assist_start':a.diagnostic_assist,'through_menu':a.through_menu,'fast_cpsr_experiment':a.fast_cpsr_experiment,'phase_profile':a.phase_profile,'cached_scanout_experiment':a.cached_scanout_experiment,'legacy_calibration':a.legacy_calibration,'calibration_observe':a.calibration_observe,'calibration_call_trace':a.calibration_call_trace,'calibration_driver_trace':a.calibration_driver_trace,'calibration_drop_second_test':a.calibration_drop_second_test,'calibration_retry_fault_test':a.calibration_retry_fault_test,'timer_pc_sampler_sha256':hashlib.file_digest(CLOCK.open('rb'),'sha256').hexdigest() if a.timer_pc_sampler else None,'timer_stack_sampler_sha256':hashlib.file_digest(CLOCK.open('rb'),'sha256').hexdigest() if a.timer_stack_sampler else None,'irq_mask_sampler_sha256':hashlib.file_digest(CLOCK.open('rb'),'sha256').hexdigest() if a.irq_mask_sampler else None,'block_sampler_sha256':hashlib.file_digest(CLOCK.open('rb'),'sha256').hexdigest() if a.block_sampler else None,'mmc_read_trace':a.mmc_read_trace,'mmc_host_io_trace':a.mmc_host_io_trace,'fat_phase_profile':a.fat_phase_profile,'fat_block_histogram_sha256':hashlib.file_digest(CLOCK.open('rb'),'sha256').hexdigest() if a.fat_block_histogram else None,'fat_extent_trace':a.fat_extent_trace,'fat_open_trace':a.fat_open_trace,'fat_read_trace':a.fat_read_trace,'guest_rtc':a.guest_rtc,'simulated_gnb':a.diagnostic_gnb,'micom_start_input_after_av_registration':True,'usb':False,'saved_state':False,'screen_poll':'viewer default','no_tk_window':True,'host_memory_watch_s':1}}
if a.native_rgb565_validation:
 result['native_rgb565_validation']={'dll_sha256':hashlib.file_digest(a.native_rgb565_validation.open('rb'),'sha256').hexdigest(),'virtual_camera':True,'fixed_frame_audit':'native versus original on stopped owner thread'}
Path(str(a.out)+'.probe.json').write_text(json.dumps(result,indent=2),encoding='utf8');print(json.dumps(result,indent=2))
if memory_abort[0] or not any(x['event']==('virtual-rear-frame-captured' if a.native_rgb565_validation else 'frame-changed-after-menu-ack' if a.through_menu else 'consent-pixels') for x in events):sys.exit(2)
