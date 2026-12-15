// @category OASIS
import ghidra.app.script.GhidraScript;
import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.symbol.SourceType;
public class OasisScheduleProbe extends GhidraScript {
 public void run() throws Exception {
  c6000.C6000PacketContext.prime(currentProgram,monitor);
  for(int i=0;i<8;i++)new DisassembleCommand(toAddr(0x83c00000L+4*i),null,false).applyTo(currentProgram,monitor);
  println("REPAIRS "+c6000.C6000DelaySlots.recover(currentProgram,monitor,new ghidra.app.util.importer.MessageLog()));
  var f=currentProgram.getFunctionManager().createFunction("oasis_reset",toAddr(0x83c00000L),new AddressSet(toAddr(0x83c00000L),toAddr(0x83c0001fL)),SourceType.USER_DEFINED);
  try {var r=new c6000.C6000PipelineCompiler(currentProgram,f,java.util.Set.of()).compile();println("COMPILE_OK operations="+r.code().length);}catch(Exception ex){println("COMPILE_REFUSED "+ex.getClass().getName()+": "+ex.getMessage());}
 }
}
