package falcon;

import ghidra.app.services.AbstractAnalyzer;
import ghidra.app.services.AnalysisPriority;
import ghidra.app.services.AnalyzerType;
import ghidra.app.util.importer.MessageLog;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSetView;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.listing.Program;
import ghidra.util.Msg;
import ghidra.util.exception.CancelledException;
import ghidra.util.task.TaskMonitor;

/**
 * Post-disassembly annotator for NVIDIA Falcon firmware.
 *
 * Two concrete passes today:
 *
 *   1. Engine-MMIO call-out: any instruction whose mnemonic starts with
 *      {@code iord}, {@code iowr}, {@code iords}, or {@code iowrs} gets a
 *      pre-comment flagging it as a Falcon MMIO access. Falcon firmware is
 *      a thin orchestration layer over engine MMIO, so making these visible
 *      tends to be the single highest-value annotation for a reverse engineer.
 *
 *   2. Crypt coprocessor call-out: {@code crypt} instructions (fuc5 only) get
 *      a comment noting the AES coprocessor dispatch. The first immediate is
 *      the crypt subop and largely determines what algorithm/mode is invoked.
 *
 * As the SLEIGH spec grows real instruction tables, this analyzer should
 * grow to cover sleep/wake patterns, secure-mode entry/exit (Heavy Secure
 * / Light Secure transitions), and DMA descriptor reconstruction.
 */
public class FalconAnalyzer extends AbstractAnalyzer {

    private static final String NAME = "Falcon Analysis";
    private static final String DESCRIPTION =
        "NVIDIA Falcon analyzer. Annotates engine-MMIO accesses (iord/iowr/" +
        "iords/iowrs) and crypt-coprocessor dispatches in disassembled " +
        "firmware. Scaffold quality: covers the highest-value annotations " +
        "but does not yet reconstruct secure-mode transitions or DMA " +
        "descriptors.";

    public FalconAnalyzer() {
        super(NAME, DESCRIPTION, AnalyzerType.INSTRUCTION_ANALYZER);
        setDefaultEnablement(true);
        setPriority(AnalysisPriority.DISASSEMBLY.after());
        setSupportsOneTimeAnalysis();
    }

    @Override
    public boolean canAnalyze(Program program) {
        String processorName = program.getLanguage().getProcessor().toString();
        return processorName.equalsIgnoreCase("Falcon");
    }

    @Override
    public boolean added(Program program, AddressSetView set,
                        TaskMonitor monitor, MessageLog log) {
        String variant = program.getLanguage().getLanguageDescription().getVariant();
        log.appendMsg("Falcon analyzer: variant=" + variant);

        Listing listing = program.getListing();
        InstructionIterator it = listing.getInstructions(set, true);

        int ioCount = 0;
        int cryptCount = 0;

        try {
            while (it.hasNext()) {
                if (monitor.isCancelled()) {
                    throw new CancelledException();
                }
                Instruction insn = it.next();
                String m = insn.getMnemonicString();
                if (m == null) {
                    continue;
                }
                String ml = m.toLowerCase();
                Address a = insn.getAddress();
                if (ml.startsWith("iord") || ml.startsWith("iowr")) {
                    listing.setComment(a, ghidra.program.model.listing.CodeUnit.PRE_COMMENT,
                        "Falcon MMIO " + m + " - engine register access");
                    ioCount++;
                } else if (ml.equals("crypt")) {
                    listing.setComment(a, ghidra.program.model.listing.CodeUnit.PRE_COMMENT,
                        "Falcon crypt coprocessor dispatch (AES engine)");
                    cryptCount++;
                }
            }
        } catch (CancelledException ce) {
            log.appendMsg("Falcon analyzer cancelled.");
            return false;
        }

        String msg = "Falcon analyzer: tagged " + ioCount + " MMIO ops, " +
                     cryptCount + " crypt ops.";
        log.appendMsg(msg);
        Msg.info(this, msg);
        return true;
    }
}
