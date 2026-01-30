package falcon;

import java.util.ArrayList;
import java.util.Collection;
import java.util.List;

import ghidra.app.util.bin.ByteProvider;
import ghidra.app.util.opinion.LoadSpec;
import ghidra.app.util.opinion.RawBinaryLoader;

/**
 * Placeholder loader for NVIDIA Falcon firmware images.
 *
 * Falcon firmware is shipped inside NVIDIA's signed firmware containers
 * (.bin blobs embedded in the GPU VBIOS or extracted from /lib/firmware/nvidia
 * on Linux installs). There is no published container format - envytools's
 * nvbios and nvfx tools do most of the unpacking work today. Until a stable
 * container parser lands here, users should import as a raw binary with the
 * appropriate {@code Falcon:LE:32:fuc4} or {@code Falcon:LE:32:fuc5} language
 * selected manually.
 *
 * This subclass exists so the extension registers a Falcon-aware loader
 * entry point; today it offers no opinions beyond the base raw-binary loader.
 */
public class FalconLoader extends RawBinaryLoader {

    @Override
    public String getName() {
        return "NVIDIA Falcon (raw)";
    }

    @Override
    public Collection<LoadSpec> findSupportedLoadSpecs(ByteProvider provider) {
        List<LoadSpec> specs = new ArrayList<>();
        return specs;
    }
}
