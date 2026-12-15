// @category OASIS
import ghidra.app.script.GhidraScript;
import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.symbol.SourceType;
import ghidra.pcode.exec.*;
import ghidra.program.model.pcode.PcodeOp;
import java.io.FileInputStream;
import java.util.Arrays;
public class OasisCsrProbe extends GhidraScript {
 long read(BytesPcodeExecutorState s,BytesPcodeArithmetic a,String name){return a.toLong(s.getVar(currentProgram.getRegister(name),PcodeExecutorStatePiece.Reason.INSPECT),PcodeArithmetic.Purpose.INSPECT)&0xffffffffL;}
 public void run() throws Exception {
  try(var f=new FileInputStream(getScriptArgs()[0])){currentProgram.getMemory().createInitializedBlock("stock_target",toAddr(0x83f21860L),f,0x440,monitor,false);}
  c6000.C6000PacketContext.prime(currentProgram,monitor);
  for(int i=0;i<8;i++)new DisassembleCommand(toAddr(0x83c00000L+4*i),null,false).applyTo(currentProgram,monitor);
  c6000.C6000DelaySlots.recover(currentProgram,monitor,new ghidra.app.util.importer.MessageLog());
  var f=currentProgram.getFunctionManager().createFunction("oasis_reset",toAddr(0x83c00000L),new AddressSet(toAddr(0x83c00000L),toAddr(0x83c0001fL)),SourceType.USER_DEFINED);
  var r=new c6000.C6000PipelineCompiler(currentProgram,f,java.util.Set.of()).compile();
  var lang=(ghidra.app.plugin.processors.sleigh.SleighLanguage)currentProgram.getLanguage();var ar=BytesPcodeArithmetic.forLanguage(lang);
  var st=new BytesPcodeExecutorState(lang,PcodeStateCallbacks.NONE);st.setVar(currentProgram.getAddressFactory().getRegisterSpace().getAddress(0),0x2100,false,new byte[0x2100]);
  st.setVar(currentProgram.getRegister("CSR"),ar.fromConst(0x10000100L,4)); st.setVar(currentProgram.getRegister("B0"),ar.fromConst(0xdeadbeefL,4));st.setVar(currentProgram.getRegister("IER"),ar.fromConst(0xffff,4));
  var ex=new PcodeExecutor<byte[]>(lang,ar,st,PcodeExecutorStatePiece.Reason.EXECUTE_READ);var lib=PcodeUseropLibrary.<byte[]>nil();
  var frame=ex.begin(new PcodeProgram(lang,Arrays.asList(r.code()),lib.getSymbols(lang)){});int count=0;while(!frame.isFinished()&&count++<10000)ex.step(frame,lib);
  if(!frame.isFinished())throw new IllegalStateException("schedule bound");
  long target=read(st,ar,"C6000_PIPE_RET");println(String.format("HANDOFF captured_pc=%08x B0=%08x IER=%08x",target,read(st,ar,"B0"),read(st,ar,"IER")));
  var pc=toAddr(target);if(!currentProgram.getMemory().contains(pc))throw new IllegalStateException("captured target unmapped");
  String[] expected={"MVK.L2 0x0,B0","MVC.S2 B0,IER","MVK.S2 0x6930,B15","MVKH.S2 0x83d3,B15","MVK.S2 0xfffc,B0","MVKH.S2 0x3,B0","ADD.D2 B0,B15,B15","AND.D2 -0x8,B15,B15","MVK.S2 0xf840,B14","MVKH.S2 0x83ef,B14","MVK.L2 0x0,B3","MVC.S2 B3,AMR","MVC.S2 B3,CSR","MVK.S2 0x8dd4,B4","MVKH.S2 0x83ef,B4"};
  for(String text:expected){
   if(!new DisassembleCommand(pc,null,false).applyTo(currentProgram,monitor))throw new IllegalStateException("disassembly failed "+pc);
   var ins=currentProgram.getListing().getInstructionAt(pc);if(ins==null||!ins.toString().equals(text))throw new IllegalStateException("unexpected instruction "+pc+" "+ins);
   var ops=ins.getPcode();for(var op:ops)if(op.getOpcode()==PcodeOp.LOAD||op.getOpcode()==PcodeOp.STORE||op.getOpcode()==PcodeOp.CALLOTHER||op.getOpcode()==PcodeOp.BRANCH||op.getOpcode()==PcodeOp.BRANCHIND||(op.getOpcode()==PcodeOp.CBRANCH && !op.getInput(0).isConstant()))throw new IllegalStateException("unsupported pcode "+pc+" "+op);
   var step=ex.begin(new PcodeProgram(lang,Arrays.asList(ops),lib.getSymbols(lang)){});int n=0;while(!step.isFinished()&&n++<1000)ex.step(step,lib);if(!step.isFinished())throw new IllegalStateException("instruction bound");
   println(String.format("BLOCK pc=%s ins=%s B0=%08x B15=%08x B14=%08x B3=%08x IER=%08x AMR=%08x CSR=%08x B4=%08x",pc,ins,read(st,ar,"B0"),read(st,ar,"B15"),read(st,ar,"B14"),read(st,ar,"B3"),read(st,ar,"IER"),read(st,ar,"AMR"),read(st,ar,"CSR"),read(st,ar,"B4")));pc=pc.add(ins.getLength());
  }
  new DisassembleCommand(pc,null,false).applyTo(currentProgram,monitor);println("STOP before unmodeled B4 indirect branch pc="+pc+" ins="+currentProgram.getListing().getInstructionAt(pc));
 }
}

