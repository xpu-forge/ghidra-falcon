// Force disassembly of every address in executable blocks at 1-byte boundaries.
// Falcon instructions are variable-length (16/24/32/40 bits), so we step
// conservatively and let Ghidra's disassembler determine actual lengths.
//
// Unlike DisassembleEntry which follows control flow, this script brute-forces
// disassembly to handle code missed by the linear disassembler.
//
// @category Falcon
// @keybinding
// @menupath Analysis.Falcon.Disassemble All

import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.*;
import ghidra.program.model.mem.*;
import ghidra.program.model.address.*;

public class DisassembleAll extends GhidraScript {

    @Override
    protected void run() throws Exception {
        Memory memory = currentProgram.getMemory();
        int disCount = 0;

        for (MemoryBlock block : memory.getBlocks()) {
            if (monitor.isCancelled()) break;
            if (!block.isExecute() || !block.isInitialized()) continue;

            Address start = block.getStart();
            Address end = block.getEnd();
            long size = block.getSize();

            println("Force-disassembling: " + block.getName() +
                    " [" + start + " - " + end + "] (" + size + " bytes)");

            Address addr = start;
            while (addr.compareTo(end) <= 0) {
                if (monitor.isCancelled()) break;

                Instruction existing = getInstructionAt(addr);
                if (existing == null) {
                    try {
                        disassemble(addr);
                        Instruction created = getInstructionAt(addr);
                        if (created != null) {
                            disCount++;
                            try {
                                addr = addr.add(created.getLength());
                                continue;
                            } catch (Exception e) {
                                break;
                            }
                        }
                    } catch (Exception e) {
                        // fall through and step by 1
                    }
                } else {
                    try {
                        addr = addr.add(existing.getLength());
                        continue;
                    } catch (Exception e) {
                        break;
                    }
                }
                try {
                    addr = addr.add(1);
                } catch (Exception e) {
                    break;
                }
            }
        }

        InstructionIterator iter = currentProgram.getListing().getInstructions(true);
        int total = 0, unknown = 0;
        while (iter.hasNext()) {
            if (monitor.isCancelled()) break;
            Instruction instr = iter.next();
            total++;
            if ("UNKNOWN".equals(instr.getMnemonicString())) unknown++;
        }

        println("Force disassembly touched " + disCount + " new address(es)");
        println("Total: " + total + " instructions, " + unknown + " UNKNOWN");
    }
}
