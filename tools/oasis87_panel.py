"""Observe stock .061 AV shutdown, virtual system UART and DISPC. No phone or physical media."""
import argparse
import json
from unittest.mock import patch
import oasis86_stock as stock
from gd13my_rtc import EpsonRtc

SEED='stock86gate'
PIN='66ebdf11d7ed8444f580a79ecb0469bb2af82a7650994b6f70cf4b3fc316bb87'
AFTER=('stock86v87a','2bea6c338fbb6698cfdb8683726245e5d86249a865091054b1c24fee16a1c87c')


class Observe(stock.Panel):
    with_clock=False
    acc_trial=False
    acc_step=0
    positioned=False
    last_plane=None

    def __init__(self,*args,**kwargs):
        self.eps=EpsonRtc() if self.with_clock else None
        super().__init__(*args,rtc=self.eps,**kwargs)
        receive=self.micom.uart.peer
        reply=self.micom.reply

        def report(path,data):
            if data[0]==0xe0:
                self.log87(path,data.hex())

        def incoming(value):
            before=self.micom.last_request
            receive(value)
            after=self.micom.last_request
            if after and after!=before:
                report('CE',after[1])

        def outgoing(payload):
            report('MICOM',payload)
            reply(payload)

        self.micom.uart.peer=incoming
        self.micom.reply=outgoing

    def log87(self,key,value):
        with (self.output.parent/'system.jsonl').open('a',encoding='ascii') as f:
            print(json.dumps([self.clock_ticks(),key,value]),file=f)

    def operator_input(self):
        active=self.display.active
        if active!=self.last_plane:
            self.log87('plane',active)
            self.last_plane=active
        if self.consent and not self.positioned and self.clock_ticks()>16800000:
            self.save('pre-position')
            self.positioned=True
            self.controls.put('position')
            self.log87('panel','position')
        super().operator_input()
        if self.acc_trial:
            self.acc_input()
        if self.closing.is_set():
            if self.eps:
                self.log87('rtc',[self.eps.read_count,self.eps.write_count,self.eps.offset])
            (self.output.parent/'monitor.bin').write_bytes(bytes(self.uart.output))

    def acc_input(self):
        # RX-only experiment on the virtual UART. No power transition, reset or real I/O.
        if not self.shell and not (self.boot_only and self.navigation_ready and self.positioned):
            return
        t=self.clock_ticks()
        if not self.acc_step:
            self.next87=t+1500000
            self.acc_step=1
        if t<self.next87 or self.micom.uart.input:
            return
        step=self.acc_step
        self.save('acc%d'%step)
        self.log87('stage',[step,len(self.uart.output)])
        if step==1:
            self.micom.reply(bytes.fromhex('e0 02 11 00'))
        elif step==2:
            self.micom.reply(bytes.fromhex('e0 02 12 00'))
        elif step==3:
            self.controls.put('position')
        elif step==4:
            self.closing.set()
        self.acc_step+=1
        self.next87=t+1200000


def run(tag,clock=False,gate=False,return_only=False,acc=False,after_shell=False):
    seed,pin=AFTER if after_shell else (SEED,PIN)
    if (not tag.startswith('stock86v87') or not tag.isalnum() or not tag.isascii()
            or (after_shell and (not return_only or acc))
            or (gate and (return_only or acc)) or stock.lab.file_hash(stock.lab.WORK/'astra62'/seed/'cow.bin')!=pin):
        raise ValueError('invalid stock PC trial')
    with (patch.object(stock,'Panel',Observe),patch.object(Observe,'with_clock',clock),
          patch.object(Observe,'acc_trial',acc)):
        stock.run(tag,'Gate0' if gate else 'none',False,cold=seed,av_boot=True,fm=True,
                  load96=gate,return_only=return_only)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('tag')
    p.add_argument('--clock',action='store_true')
    p.add_argument('--gate',action='store_true')
    p.add_argument('--return-only',action='store_true')
    p.add_argument('--after-shell',action='store_true',help='new CE process from the File/Close journal')
    p.add_argument('--acc',action='store_true',help='virtual ACC report pair, unchanged power rails')
    run(**vars(p.parse_args()))
