package ghidra.program.emulation;

import ghidra.pcode.emulate.Emulate;
import ghidra.pcode.emulate.EmulateInstructionStateModifier;
import ghidra.pcode.emulate.callother.OpBehaviorOther;
import ghidra.program.model.pcode.Varnode;

/**
 * Emulation support for the NVIDIA Falcon microcontroller.
 *
 * <p>Ghidra resolves a CALLOTHER (a SLEIGH {@code define pcodeop}) through the
 * language's instruction state modifier. A language that declares none has no
 * {@code pcodeOpMap} at all, so <em>every</em> pcodeop faults the emulator and
 * there is no supported place to install a behaviour. Declaring this class in
 * falcon.pspec is what gives Falcon that hook.
 *
 * <p>The division of labour is deliberate. Everything that is CPU semantics --
 * the ALU, the flags, interrupt entry and return, traps -- is modelled in
 * SLEIGH, where it is shared by every consumer of the module. What remains here
 * is <em>device</em> behaviour: the DMA queues that move code and data between
 * IMEM/DMEM and external memory, the crypt coprocessor, and the TLB. Those are
 * not properties of the instruction set; they depend on what the surrounding
 * engine is wired to, so a rehosting host is expected to replace them.
 *
 * <p>The defaults below are therefore chosen to be honestly inert rather than
 * plausible: an op that only orders or waits completes immediately, because
 * with no DMA engine modelled there is nothing to wait for; an op that produces
 * a value writes zero, so the result is defined rather than stale. Neither
 * pretends to do the transfer. A host that needs real DMA overrides the entry
 * in {@link #getPcodeOpMap()}.
 */
public class FalconEmulateInstructionStateModifier extends EmulateInstructionStateModifier {

    public FalconEmulateInstructionStateModifier(Emulate emu) {
        super(emu);

        // Ordering and completion barriers. With no DMA engine behind them,
        // the queue is always already drained.
        OpBehaviorOther complete = new Complete();
        registerPcodeOpBehavior("FalconXdWait", complete);
        registerPcodeOpBehavior("FalconXdFence", complete);
        registerPcodeOpBehavior("FalconXcWait", complete);

        // TLB maintenance. There is no MMU model, so invalidation is a no-op;
        // the lookup ops still return a defined value via Zero below.
        registerPcodeOpBehavior("FalconItlb", complete);

        // Ops that yield a value. Zero rather than leaving the destination
        // holding whatever was there before.
        OpBehaviorOther zero = new Zero();
        registerPcodeOpBehavior("FalconPtlb", zero);
        registerPcodeOpBehavior("FalconVtlb", zero);
        registerPcodeOpBehavior("FalconXdLd", zero);
        registerPcodeOpBehavior("FalconXdSt", zero);
        registerPcodeOpBehavior("FalconXcLd", zero);
        registerPcodeOpBehavior("FalconCrypt", zero);
        registerPcodeOpBehavior("FalconCryptImm", zero);

        // `mov` to or from a special-register index with no assignment in
        // envydis's sreg table. Kept distinct so a host can make it loud.
        registerPcodeOpBehavior("FalconSregUnknown", complete);
        registerPcodeOpBehavior("FalconSregReadUnknown", zero);

        // `exit` halts the core. Emulate exposes no way to stop from here, so
        // the default completes and a host that cares installs its own.
        registerPcodeOpBehavior("FalconHalt", complete);
    }

    /** Completes with no effect. */
    private static class Complete implements OpBehaviorOther {
        @Override
        public void evaluate(Emulate emu, Varnode out, Varnode[] inputs) {
            // nothing to do
        }
    }

    /** Completes, writing zero to the destination if there is one. */
    private static class Zero implements OpBehaviorOther {
        @Override
        public void evaluate(Emulate emu, Varnode out, Varnode[] inputs) {
            if (out != null) {
                emu.getMemoryState().setValue(out, 0);
            }
        }
    }
}
