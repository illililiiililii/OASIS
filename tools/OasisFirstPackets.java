// @category OASIS
import ghidra.app.emulator.EmulatorHelper;
import ghidra.app.script.GhidraScript;
import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.program.model.listing.Instruction;
public class OasisFirstPackets extends GhidraScript {
 public void run() throws Exception {
  long start=0x83c00000L;
  for(int i=0;i<8;i++) { var a=toAddr(start+4*i); new DisassembleCommand(a,null,false).applyTo(currentProgram,monitor); Instruction ins=currentProgram.getListing().getInstructionAt(a); println("DIS "+a+" "+ins); }
  EmulatorHelper e=new EmulatorHelper(currentProgram);
  try {e.writeRegister("B0",0xdeadbeefL);e.getEmulator().setExecuteAddress(start);
   for(int i=0;i<2;i++){long pc=e.getExecutionAddress().getOffset(); long b=e.readRegister("B0").longValue()&0xffffffffL; boolean ok=e.step(monitor); long aft=e.readRegister("B0").longValue()&0xffffffffL; long next=e.getExecutionAddress().getOffset();println(String.format("STEP ok=%s pc=%08x b0_before=%08x b0_after=%08x next=%08x error=%s",ok,pc,b,aft,next,e.getLastError())); if(!ok)break;}
  } finally {e.dispose();}
 }
}
