# DevKit MCP

A Swiss-army-knife MCP server for developer workflows. Replaces dozens of individual tool calls with single, high-value operations — project scaffolding, health checks, git intelligence, dependency auditing, snippet storage, system diagnostics, and TODO scanning.

Built for Claude Desktop, Claude Code, and Antigravity.

## Tools

### Project Scaffolding
| Tool | What it does |
|------|-------------|
| `project_init` | Scaffold a new project from templates (python, node, go, fastapi, flask, streamlit, mcp-server) with git, README, LICENSE, and .gitignore |

### Code Intelligence
| Tool | What it does |
|------|-------------|
| `health_check` | One-call project diagnostics: git status, deps, TODOs, large files, missing essentials |
| `todo_scan` | Find all TODO/FIXME/HACK/XXX markers across a project, grouped by severity |
| `dep_audit` | Audit dependencies for unpinned versions and known vulnerabilities (pip, npm, go, cargo) |

### Git & GitHub
| Tool | What it does |
|------|-------------|
| `git_summary` | Comprehensive git status: recent activity, branches, contributors, ahead/behind |
| `gh_quick` | Quick GitHub operations: create repos, check CI, list PRs, view checks |

### Snippets
| Tool | What it does |
|------|-------------|
| `snippet_save` | Save reusable code snippets with tags, persisted across sessions |
| `snippet_get` | Retrieve snippets by name or filter by tag |
| `snippet_delete` | Remove a saved snippet |

### System
| Tool | What it does |
|------|-------------|
| `sys_info` | OS, disk usage, running dev servers, and port availability checks |
| `env_check` | Validate that required environment variables are set (never leaks values) |

## Setup

```bash
git clone https://github.com/P1Piyush/DevKitMCP.git
cd DevKitMCP
bash setup.sh
```

The setup script creates a virtual environment, installs dependencies, and registers the server with Claude Desktop and Claude Code. Restart the app to pick it up — no manual startup needed.

## Manual Installation

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Add to Claude Desktop (`~/Library/Application Support/Claude/claude_desktop_config.json`) or Claude Code (`~/.claude/settings.json`):

```json
{
  "mcpServers": {
    "devkit": {
      "command": "/path/to/DevKitMCP/.venv/bin/python",
      "args": ["/path/to/DevKitMCP/server.py"]
    }
  }
}
```

## Project Templates

`project_init` supports these templates out of the box:

| Template | What you get |
|----------|-------------|
| `python` | main.py, tests/, src/, requirements.txt |
| `node` | src/index.ts, tests/ |
| `go` | cmd/main.go |
| `fastapi` | app/ with routers, models, schemas, tests |
| `flask` | app factory pattern with tests |
| `streamlit` | app.py with page config |
| `mcp-server` | FastMCP server with example tool |

## Snippets

Snippets persist in `~/.devkit/snippets/` as JSON files. Save boilerplate, patterns, and templates you reach for repeatedly:

```
snippet_save("fastapi-crud", "<your code>", tags=["python", "api"])
snippet_get("fastapi-crud")
snippet_get(tag="python")     # list all python-tagged snippets
```

## Requirements

- Python 3.10+
- `mcp[cli]` SDK
- `gh` CLI (optional, for GitHub operations)

## License

MIT
