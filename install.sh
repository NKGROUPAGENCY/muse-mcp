#!/usr/bin/env bash
# muse-mcp installer (macOS / Linux). Run it from inside a clone of this repository:
#   git clone https://github.com/joshi-Shubh/Muse-MCP.git muse-mcp && cd muse-mcp && ./install.sh
# It creates .venv in the checkout, installs the package, writes a launcher and copies the agent skill.
# On Windows follow the manual steps in README.md.
set -u

DEST="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${MUSE_MCP_BIN:-$HOME/bin}"
BIN_NAME="muse-mcp"
SKILL_DIR="${MUSE_MCP_SKILLS:-$HOME/.agents/skills}"

fail() { echo "install failed: $1" >&2; exit 1; }

[ -f "$DEST/pyproject.toml" ] || fail "run this script from inside the muse-mcp checkout"

if ! command -v uv >/dev/null; then
  command -v curl >/dev/null || fail "curl not found (needed to install uv)"
  echo "installing uv"
  curl -fsSL https://astral.sh/uv/install.sh | sh || fail "uv install failed"
  export PATH="$HOME/.local/bin:$PATH"
fi
command -v uv >/dev/null || fail "uv not found after install"

echo "creating virtualenv and installing dependencies with uv"
if [ ! -x "$DEST/.venv/bin/python" ]; then
  uv venv "$DEST/.venv" || fail "uv venv failed"
fi
uv pip install --python "$DEST/.venv/bin/python" -r "$DEST/requirements.txt" \
  || fail "dependency install failed"
uv pip install --python "$DEST/.venv/bin/python" -e "$DEST" \
  || fail "muse-mcp package install failed"

mkdir -p "$BIN_DIR"
rm -f "$BIN_DIR/$BIN_NAME"
cat > "$BIN_DIR/$BIN_NAME" <<LAUNCHER
#!/usr/bin/env bash
exec "$DEST/.venv/bin/python" -m muse_mcp.cli "\$@"
LAUNCHER
chmod +x "$BIN_DIR/$BIN_NAME"
echo "launcher installed at $BIN_DIR/$BIN_NAME"

if [ -d "$DEST/skills/muse-mcp" ]; then
  mkdir -p "$SKILL_DIR/muse-mcp"
  cp -r "$DEST/skills/muse-mcp/." "$SKILL_DIR/muse-mcp/"
  echo "skill installed at $SKILL_DIR/muse-mcp"
fi

echo
echo "Next steps:"
echo "  1. Log in to https://muse.ai/ in Chrome and keep a Muse tab open"
echo "  2. npm i -g agent-browser    (once; needed only for the cookie export)"
echo "  3. $BIN_NAME auth export"
echo "  4. $BIN_NAME doctor"
case ":$PATH:" in
  *":$BIN_DIR:"*) ;;
  *) echo "NOTE: $BIN_DIR is not on your PATH; add it or run $BIN_DIR/$BIN_NAME" ;;
esac
