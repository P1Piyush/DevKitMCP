#!/bin/bash
# DevKit MCP — one-shot setup
# Run: bash ~/Desktop/DevKitMCP/setup.sh

set -e

DIR="$(cd "$(dirname "$0")" && pwd)"
echo "DevKit MCP setup from: $DIR"

# 1. Create venv and install deps
if [ ! -d "$DIR/.venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv "$DIR/.venv"
fi

echo "Installing dependencies..."
"$DIR/.venv/bin/pip" install -q -r "$DIR/requirements.txt"

PYTHON_PATH="$DIR/.venv/bin/python"
SERVER_PATH="$DIR/server.py"

# 2. Verify server can import
echo "Verifying server..."
"$PYTHON_PATH" -c "import mcp; print('MCP SDK OK')"

# 3. Add to Claude Desktop config
CLAUDE_CONFIG="$HOME/Library/Application Support/Claude/claude_desktop_config.json"
if [ -f "$CLAUDE_CONFIG" ]; then
    echo "Adding to Claude Desktop config..."
    "$PYTHON_PATH" -c "
import json
config_path = '$CLAUDE_CONFIG'
with open(config_path) as f:
    config = json.load(f)
config.setdefault('mcpServers', {})
config['mcpServers']['devkit'] = {
    'command': '$PYTHON_PATH',
    'args': ['$SERVER_PATH']
}
with open(config_path, 'w') as f:
    json.dump(config, f, indent=2)
print('  Added to claude_desktop_config.json')
"
else
    echo "  Claude Desktop config not found, skipping"
fi

# 4. Add to Claude Code settings
CLAUDE_CODE_SETTINGS="$HOME/.claude/settings.json"
if [ -f "$CLAUDE_CODE_SETTINGS" ]; then
    echo "Adding to Claude Code settings..."
    "$PYTHON_PATH" -c "
import json
config_path = '$CLAUDE_CODE_SETTINGS'
with open(config_path) as f:
    config = json.load(f)
config.setdefault('mcpServers', {})
config['mcpServers']['devkit'] = {
    'command': '$PYTHON_PATH',
    'args': ['$SERVER_PATH']
}
with open(config_path, 'w') as f:
    json.dump(config, f, indent=2)
print('  Added to Claude Code settings.json')
"
else
    echo "  Claude Code settings not found, skipping"
fi

echo ""
echo "Done! DevKit MCP is configured."
echo ""
echo "Available tools:"
echo "  project_init   — scaffold projects from templates"
echo "  health_check   — one-call project diagnostics"
echo "  git_summary    — comprehensive git intelligence"
echo "  dep_audit      — dependency vulnerability check"
echo "  snippet_save/get/delete — persistent code snippets"
echo "  sys_info       — system diagnostics + port checks"
echo "  todo_scan      — find all TODO/FIXME/HACK markers"
echo "  gh_quick       — quick GitHub operations"
echo "  env_check      — validate required env vars"
echo ""
echo "Restart Claude Desktop or Claude Code to pick it up."
