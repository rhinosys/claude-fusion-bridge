# Smallest possible bridge script. Print the active document name.
print("hello from Fusion 360")
print(f"document: {design.parentDocument.name if design else 'no design open'}")
print(f"root:     {root.name if root else 'no root'}")

__result__ = {"alive": True}
