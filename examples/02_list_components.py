# Print every component in the active design.
import json

components = []
for occ in root.allOccurrences:
    bodies = list(occ.bRepBodies)
    main_v = max((b.volume for b in bodies), default=0)
    components.append({
        "name": occ.name,
        "bodies": len(bodies),
        "main_volume_cm3": round(main_v, 3),
    })

print(f"{len(components)} occurrences in {root.name}")
for c in components[:10]:
    print(f"  {c['name']:30s}  vol={c['main_volume_cm3']:>8.2f} cm^3")

if len(components) > 10:
    print(f"  ... and {len(components) - 10} more")

__result__ = {"count": len(components), "components": components}
