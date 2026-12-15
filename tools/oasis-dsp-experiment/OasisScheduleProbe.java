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
  try {var r=new c6000.C6000PipelineCompiler(currentProgram,f,java.util.Set.of()).compile();println("COMPILE_OK operations="+r.code().length); var lang=(ghidra.app.plugin.processors.sleigh.SleighLanguage)currentProgram.getLanguage(); var ar=ghidra.pcode.exec.BytesPcodeArithmetic.forLanguage(lang); var st=new ghidra.pcode.exec.BytesPcodeExecutorState(lang,ghidra.pcode.exec.PcodeStateCallbacks.NONE); st.setVar(currentProgram.getAddressFactory().getRegisterSpace().getAddress(0),0x2100,false,new byte[0x2100]); st.setVar(currentProgram.getRegister("B0"),ar.fromConst(0xdeadbeefL,4)); st.setVar(currentProgram.getRegister("IER"),ar.fromConst(0xffff,4)); var reason=ghidra.pcode.exec.PcodeExecutorStatePiece.Reason.INSPECT; var executor=new ghidra.pcode.exec.PcodeExecutor<byte[]>(lang,ar,st,ghidra.pcode.exec.PcodeExecutorStatePiece.Reason.EXECUTE_READ); var lib=ghidra.pcode.exec.PcodeUseropLibrary.<byte[]>nil(); var frame=executor.begin(new ghidra.pcode.exec.PcodeProgram(lang,java.util.Arrays.asList(r.code()),lib.getSymbols(lang)){}); int count=0; while(!frame.isFinished() && count++<10000){ if(r.cycleStarts().containsKey(frame.index())) {long pc=r.cycleStarts().get(frame.index()); long b=ar.toLong(st.getVar(currentProgram.getRegister("B0"),reason),ghidra.pcode.exec.PcodeArithmetic.Purpose.INSPECT); long ier=ar.toLong(st.getVar(currentProgram.getRegister("IER"),reason),ghidra.pcode.exec.PcodeArithmetic.Purpose.INSPECT); println(String.format("CYCLE pc=%08x b0=%08x ier=%08x",pc,b,ier));} executor.step(frame,lib); } long b=ar.toLong(st.getVar(currentProgram.getRegister("B0"),reason),ghidra.pcode.exec.PcodeArithmetic.Purpose.INSPECT); long ier=ar.toLong(st.getVar(currentProgram.getRegister("IER"),reason),ghidra.pcode.exec.PcodeArithmetic.Purpose.INSPECT); long ret=ar.toLong(st.getVar(currentProgram.getRegister("C6000_PIPE_RET"),reason),ghidra.pcode.exec.PcodeArithmetic.Purpose.INSPECT); println(String.format("EXEC done=%s steps=%d b0=%08x ier=%08x target=%08x",frame.isFinished(),count,b,ier,ret));}catch(Exception ex){println("COMPILE_REFUSED "+ex.getClass().getName()+": "+ex.getMessage());}
 }
}


