// Orchestrator script: runs all Falcon analysis passes in sequence.
// Intended as a one-shot "make sense of this firmware" entry point after
// disassembly completes.
//
// @category Falcon
// @keybinding
// @menupath Analysis.Falcon.Analyze All

import ghidra.app.script.GhidraScript;

public class AnalyzeFalcon extends GhidraScript {

    @Override
    protected void run() throws Exception {
        println("=== Falcon analysis orchestrator ===");
        println("Program: " + currentProgram.getName());
        println("Language: " + currentProgram.getLanguageID());
        println("");

        // The FalconAnalyzer (instruction-level) runs automatically after
        // disassembly via Ghidra's analysis pipeline. This script chains
        // the helper scripts a reverse engineer typically wants to run
        // after the first import.

        println("[1/3] Force-disassembling executable blocks...");
        runScript("DisassembleAll.java");
        println("");

        println("[2/3] Cataloguing UNKNOWN opcode patterns...");
        runScript("DumpUnknown.java");
        println("");

        println("[3/3] Writing decompiler output...");
        runScript("DecompToFile.java");
        println("");

        println("=== AnalyzeFalcon complete ===");
    }
}
