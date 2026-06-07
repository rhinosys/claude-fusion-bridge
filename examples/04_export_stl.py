# Export every visible body in the root component as an individual STL.
import os
from pathlib import Path

out_dir = Path.home() / "FusionExports"
out_dir.mkdir(parents=True, exist_ok=True)

exp = design.exportManager
exported = []

for occ in root.allOccurrences:
    for b in occ.bRepBodies:
        if b.volume < 0.1:
            continue
        # Strip Fusion's ":N" suffix on names
        clean = occ.name.split(":")[0]
        out = out_dir / f"{clean}.stl"
        opts = exp.createSTLExportOptions(b, str(out))
        opts.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementMedium
        opts.isBinaryFormat = True
        exp.execute(opts)
        size = out.stat().st_size if out.exists() else 0
        exported.append({"name": clean, "bytes": size})
        print(f"  {clean}.stl  ({size} bytes)")
        break  # only the largest body per occurrence

print(f"\n{len(exported)} STLs in {out_dir}")
__result__ = {"out_dir": str(out_dir), "count": len(exported), "files": exported}
