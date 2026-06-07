# Make a 20 x 10 x 5 mm box at the origin. Demonstrates parametric edits via the bridge.
import adsk.fusion

sk = root.sketches.add(root.xYConstructionPlane)
sk.sketchCurves.sketchLines.addTwoPointRectangle(
    adsk.core.Point3D.create(0, 0, 0),
    adsk.core.Point3D.create(2.0, 1.0, 0),  # 20 mm × 10 mm in cm
)
prof = sk.profiles.item(0)
ext_in = root.features.extrudeFeatures.createInput(
    prof,
    adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
)
ext_in.setDistanceExtent(False, adsk.core.ValueInput.createByReal(0.5))  # 5 mm
ext_feat = root.features.extrudeFeatures.add(ext_in)

body = ext_feat.bodies.item(0)
body.name = "BridgeBox_20x10x5"
print(f"created body {body.name}, vol = {body.volume:.3f} cm^3")

__result__ = {"created": body.name, "volume_cm3": body.volume}
