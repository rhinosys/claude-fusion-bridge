#!/usr/bin/env bash
# ClaudeBridge installer for macOS
# Copies the AddIn into Fusion 360's AddIns folder and installs the CLI tool.

set -e

HERE="$(cd "$(dirname "$0")" && pwd)"

# --- Fusion AddIn install ---
FUSION_ADDINS="$HOME/Library/Application Support/Autodesk/Autodesk Fusion 360/API/AddIns"
ADDIN_NAME="ClaudeBridge"
ADDIN_DIR="$FUSION_ADDINS/$ADDIN_NAME"

mkdir -p "$FUSION_ADDINS"
mkdir -p "$ADDIN_DIR"
cp "$HERE/ClaudeBridge.py"       "$ADDIN_DIR/$ADDIN_NAME.py"
cp "$HERE/ClaudeBridge.manifest" "$ADDIN_DIR/$ADDIN_NAME.manifest"

echo "✓ AddIn installed:"
echo "  $ADDIN_DIR"

# --- Bridge dirs ---
mkdir -p "$HERE/queue" "$HERE/done" "$HERE/logs"
echo "✓ Bridge dirs ready under $HERE/{queue,done,logs}"

# --- CLI install ---
LOCAL_BIN="$HOME/.local/bin"
mkdir -p "$LOCAL_BIN"
cp "$HERE/claude-fusion" "$LOCAL_BIN/claude-fusion"
chmod +x "$LOCAL_BIN/claude-fusion"
echo "✓ CLI installed at $LOCAL_BIN/claude-fusion"

# Optional: also symlink into /usr/local/bin if writable, so it's on the default PATH
if [ -w /usr/local/bin ]; then
  ln -sf "$LOCAL_BIN/claude-fusion" /usr/local/bin/claude-fusion
  echo "✓ Also symlinked at /usr/local/bin/claude-fusion"
fi

cat <<EOF

──────────────────────────────────────────────────────────────
Setup complete. Next steps in Fusion 360:

  1. Open Fusion 360
  2. Utilities → Add-Ins → Scripts and Add-Ins  (Shift+S)
  3. Click the "Add-Ins" tab
  4. Find "ClaudeBridge" in the list
  5. Tick "Run on Startup"
  6. Click "Run"

A confirmation popup tells you it's watching the queue folder.

Test it (after the AddIn says it started):
  echo 'print("hello from inside Fusion")' | claude-fusion -

If ~/.local/bin is not on your shell PATH yet, add this to your ~/.zshrc:
  export PATH="\$HOME/.local/bin:\$PATH"
──────────────────────────────────────────────────────────────
EOF
