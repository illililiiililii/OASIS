// @category OASIS
import ghidra.app.emulator.EmulatorHelper;
import ghidra.app.script.GhidraScript;
import ghidra.app.cmd.disassemble.DisassembleCommand;
import java.io.FileInputStream;
public class OasisBranchRun extends GhidraScript {
 public void run() throws Exception {
  try(var f=new FileInputStream(getScriptArgs()[0])){currentProgram.getMemory().createInitializedBlock("stock_target",toAddr(0x83f21860L),f,0x440,monitor,false);}
  c6000.C6000PacketContext.prime(currentProgram,monitor); for (int i=0;i<8;i++) new DisassembleCommand(toAddr(0x83c00000L+4*i),null,false).applyTo(currentProgram,monitor); println("REPAIRS "+c6000.C6000DelaySlots.recover(currentProgram,monitor,new ghidra.app.util.importer.MessageLog())); EmulatorHelper e=new EmulatorHelper(currentProgram);
  try {e.writeRegister("B0",0xdeadbeefL); e.getEmulator().setExecuteAddress(0x83c00000L);
   for(int i=0;i<24;i++){
    var pc=e.getExecutionAddress(); if(pc.getOffset()==0x83f21af0L){println("STOP before uninitialized CSR at "+pc);break;} new DisassembleCommand(pc,null,false).applyTo(currentProgram,monitor);
    var ins=currentProgram.getListing().getInstructionAt(pc);
    if(ins==null){println("STOP no disassembly pc="+pc);break;}
    long b=e.readRegister("B0").longValue()&0xffffffffL;
    try{boolean ok=e.step(monitor); long aft=e.readRegister("B0").longValue()&0xffffffffL;println(String.format("STEP %d pc=%s ins=%s b0=%08x->%08x next=%s ok=%s error=%s",i,pc,ins,b,aft,e.getExecutionAddress(),ok,e.getLastError()));if(!ok)break;}catch(Exception ex){println("STOP pc="+pc+" ins="+ins+" exception="+ex);break;}
   }
  }finally{e.dispose();}
 }
}

