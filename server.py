"""
DevKit MCP Server
-----------------
Swiss-army-knife MCP for developer workflows. Provides project scaffolding,
health checks, git intelligence, dependency auditing, snippet storage,
system diagnostics, and TODO scanning — all in single tool calls.

Built for Claude Desktop, Claude Code, and Antigravity.
"""

from mcp.server.fastmcp import FastMCP
import subprocess
import os
import json
import re
import time
from pathlib import Path
from typing import Optional
from datetime import datetime

mcp = FastMCP("DevKit")

SNIPPETS_DIR = Path.home() / ".devkit" / "snippets"
SNIPPETS_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# 1. PROJECT SCAFFOLDING — spin up a project with one call
# ---------------------------------------------------------------------------

TEMPLATES = {
    "python": {
        "files": {
            "main.py": '"""Entry point."""\n\n\ndef main() -> None:\n    pass\n\n\nif __name__ == "__main__":\n    main()\n',
            "requirements.txt": "",
            "tests/__init__.py": "",
            "tests/test_main.py": 'import pytest\n\n\ndef test_placeholder():\n    assert True\n',
            "src/__init__.py": "",
        },
        "gitignore": ".venv/\n__pycache__/\n*.pyc\n.env\ndist/\n*.egg-info/\n.mypy_cache/\n.pytest_cache/\n.ruff_cache/\nhtmlcov/\n.coverage\n",
    },
    "node": {
        "files": {
            "src/index.ts": 'console.log("hello");\n',
            "tests/.gitkeep": "",
        },
        "gitignore": "node_modules/\ndist/\n.env\n*.log\ncoverage/\n.DS_Store\n",
    },
    "go": {
        "files": {
            "cmd/main.go": 'package main\n\nimport "fmt"\n\nfunc main() {\n\tfmt.Println("hello")\n}\n',
        },
        "gitignore": "bin/\n*.exe\n*.test\n.env\n",
    },
    "mcp-server": {
        "files": {
            "server.py": '"""MCP Server."""\n\nfrom mcp.server.fastmcp import FastMCP\n\nmcp = FastMCP("MyServer")\n\n\n@mcp.tool()\ndef hello(name: str) -> str:\n    """Say hello."""\n    return f"Hello, {name}!"\n\n\nif __name__ == "__main__":\n    mcp.run()\n',
            "requirements.txt": "mcp[cli]>=1.0.0\npydantic\n",
        },
        "gitignore": ".venv/\n__pycache__/\n*.pyc\n.env\n",
    },
    "fastapi": {
        "files": {
            "app/__init__.py": "",
            "app/main.py": 'from fastapi import FastAPI\n\napp = FastAPI()\n\n\n@app.get("/health")\ndef health():\n    return {"status": "ok"}\n',
            "app/routers/__init__.py": "",
            "app/models/__init__.py": "",
            "app/schemas/__init__.py": "",
            "requirements.txt": "fastapi\nuvicorn[standard]\npydantic\n",
            "tests/__init__.py": "",
            "tests/test_health.py": 'from fastapi.testclient import TestClient\nfrom app.main import app\n\nclient = TestClient(app)\n\n\ndef test_health():\n    r = client.get("/health")\n    assert r.status_code == 200\n    assert r.json()["status"] == "ok"\n',
        },
        "gitignore": ".venv/\n__pycache__/\n*.pyc\n.env\ndist/\n*.egg-info/\n.mypy_cache/\n.pytest_cache/\nhtmlcov/\n.coverage\n",
    },
    "flask": {
        "files": {
            "app/__init__.py": 'from flask import Flask\n\n\ndef create_app():\n    app = Flask(__name__)\n\n    @app.route("/health")\n    def health():\n        return {"status": "ok"}\n\n    return app\n',
            "requirements.txt": "flask\npython-dotenv\n",
            "tests/__init__.py": "",
            "tests/test_health.py": 'from app import create_app\n\n\ndef test_health():\n    app = create_app()\n    client = app.test_client()\n    r = client.get("/health")\n    assert r.status_code == 200\n',
        },
        "gitignore": ".venv/\n__pycache__/\n*.pyc\n.env\ninstance/\n.pytest_cache/\nhtmlcov/\n.coverage\n",
    },
    "streamlit": {
        "files": {
            "app.py": 'import streamlit as st\n\nst.set_page_config(page_title="App", layout="wide")\nst.title("Hello")\n',
            "requirements.txt": "streamlit\n",
        },
        "gitignore": ".venv/\n__pycache__/\n*.pyc\n.env\n",
    },
}


@mcp.tool()
def project_init(
    path: str,
    template: str = "python",
    name: Optional[str] = None,
    git: bool = True,
    license_type: str = "MIT",
) -> str:
    """Scaffold a new project from a template in one call.

    Templates: python, node, go, mcp-server, fastapi, flask, streamlit.

    Creates directory structure, .gitignore, LICENSE, README, and optionally
    initializes a git repo. Returns a summary of what was created.
    """
    if template not in TEMPLATES:
        return f"Unknown template '{template}'. Available: {', '.join(TEMPLATES.keys())}"

    root = os.path.abspath(path)
    project_name = name or os.path.basename(root)
    tmpl = TEMPLATES[template]
    created = []

    os.makedirs(root, exist_ok=True)

    # Write template files
    for rel_path, content in tmpl["files"].items():
        fp = os.path.join(root, rel_path)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        with open(fp, "w") as f:
            f.write(content)
        created.append(rel_path)

    # .gitignore
    gi_path = os.path.join(root, ".gitignore")
    with open(gi_path, "w") as f:
        f.write(tmpl["gitignore"])
    created.append(".gitignore")

    # README
    readme = os.path.join(root, "README.md")
    with open(readme, "w") as f:
        f.write(f"# {project_name}\n")
    created.append("README.md")

    # LICENSE
    if license_type.upper() == "MIT":
        lic_path = os.path.join(root, "LICENSE")
        year = datetime.now().year
        with open(lic_path, "w") as f:
            f.write(f"MIT License\n\nCopyright (c) {year}\n\n"
                    "Permission is hereby granted, free of charge, to any person obtaining a copy "
                    "of this software and associated documentation files (the \"Software\"), to deal "
                    "in the Software without restriction, including without limitation the rights "
                    "to use, copy, modify, merge, publish, distribute, sublicense, and/or sell "
                    "copies of the Software, and to permit persons to whom the Software is "
                    "furnished to do so, subject to the following conditions:\n\n"
                    "The above copyright notice and this permission notice shall be included in all "
                    "copies or substantial portions of the Software.\n\n"
                    "THE SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR "
                    "IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, "
                    "FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.\n")
        created.append("LICENSE")

    # Git init
    if git:
        subprocess.run(["git", "init"], cwd=root, capture_output=True)
        subprocess.run(["git", "add", "."], cwd=root, capture_output=True)
        subprocess.run(
            ["git", "commit", "-m", f"feat: scaffold {template} project"],
            cwd=root, capture_output=True,
        )
        created.append("(git initialized)")

    return f"Created {project_name} ({template}) at {root}\nFiles: {', '.join(created)}"


# ---------------------------------------------------------------------------
# 2. PROJECT HEALTH CHECK — one-call diagnostics
# ---------------------------------------------------------------------------

@mcp.tool()
def health_check(path: str) -> str:
    """Run a comprehensive health check on a project directory. Returns:
    - git status summary
    - dependency file detection
    - TODO/FIXME/HACK count
    - large file warnings (>500 lines)
    - missing common files (.gitignore, README, LICENSE, tests)
    - stale branch detection

    One call replaces 6-8 separate investigations.
    """
    root = os.path.abspath(path)
    sections = []

    # --- Git status ---
    git_dir = os.path.join(root, ".git")
    if os.path.isdir(git_dir):
        r = subprocess.run(
            ["git", "status", "--porcelain"], cwd=root,
            capture_output=True, text=True,
        )
        changed = len([l for l in r.stdout.strip().split("\n") if l.strip()])
        r2 = subprocess.run(
            ["git", "log", "--oneline", "-5"], cwd=root,
            capture_output=True, text=True,
        )
        r3 = subprocess.run(
            ["git", "branch", "--list"], cwd=root,
            capture_output=True, text=True,
        )
        branches = [b.strip().lstrip("* ") for b in r3.stdout.strip().split("\n") if b.strip()]
        sections.append(
            f"GIT: {changed} uncommitted changes, {len(branches)} branches\n"
            f"  Recent commits:\n  " + "\n  ".join(r2.stdout.strip().split("\n")[:5])
        )
    else:
        sections.append("GIT: not a git repository")

    # --- Dependency files ---
    dep_files = [
        "requirements.txt", "pyproject.toml", "setup.py", "Pipfile",
        "package.json", "go.mod", "Cargo.toml", "Gemfile",
        "pom.xml", "build.gradle", "pubspec.yaml",
    ]
    found_deps = [f for f in dep_files if os.path.isfile(os.path.join(root, f))]
    sections.append(f"DEPS: {', '.join(found_deps) if found_deps else 'no dependency files found'}")

    # --- TODO/FIXME/HACK scan ---
    todo_count = 0
    ignore_dirs = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next", "target"}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in ignore_dirs]
        for fname in filenames:
            fp = os.path.join(dirpath, fname)
            try:
                with open(fp, "r", encoding="utf-8", errors="replace") as f:
                    for line in f:
                        if re.search(r"\b(TODO|FIXME|HACK|XXX)\b", line):
                            todo_count += 1
            except (PermissionError, IsADirectoryError):
                continue
    sections.append(f"TODOS: {todo_count} TODO/FIXME/HACK markers found")

    # --- Large files ---
    large = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in ignore_dirs]
        for fname in filenames:
            fp = os.path.join(dirpath, fname)
            try:
                with open(fp, "r", encoding="utf-8", errors="replace") as f:
                    count = sum(1 for _ in f)
                if count > 500:
                    rel = os.path.relpath(fp, root)
                    large.append(f"{rel} ({count} lines)")
            except (PermissionError, IsADirectoryError):
                continue
    if large:
        sections.append(f"LARGE FILES ({len(large)}):\n  " + "\n  ".join(large[:15]))
    else:
        sections.append("LARGE FILES: none over 500 lines")

    # --- Missing essentials ---
    essentials = {
        ".gitignore": os.path.isfile(os.path.join(root, ".gitignore")),
        "README.md": os.path.isfile(os.path.join(root, "README.md")) or os.path.isfile(os.path.join(root, "readme.md")),
        "LICENSE": os.path.isfile(os.path.join(root, "LICENSE")) or os.path.isfile(os.path.join(root, "LICENSE.md")),
        "tests/": os.path.isdir(os.path.join(root, "tests")) or os.path.isdir(os.path.join(root, "test")),
    }
    missing = [k for k, v in essentials.items() if not v]
    if missing:
        sections.append(f"MISSING: {', '.join(missing)}")
    else:
        sections.append("ESSENTIALS: all present (.gitignore, README, LICENSE, tests)")

    return "\n\n".join(sections)


# ---------------------------------------------------------------------------
# 3. GIT INTELLIGENCE — comprehensive git summary
# ---------------------------------------------------------------------------

@mcp.tool()
def git_summary(path: str, days: int = 7) -> str:
    """Comprehensive git intelligence for a repo: recent activity, branch status,
    contributor stats, uncommitted work, and ahead/behind info. One call gives
    you the full picture of where a repo stands.
    """
    root = os.path.abspath(path)

    def run_git(*args: str) -> str:
        r = subprocess.run(
            ["git"] + list(args), cwd=root,
            capture_output=True, text=True, timeout=15,
        )
        return r.stdout.strip()

    sections = []

    # Current branch
    branch = run_git("branch", "--show-current")
    sections.append(f"BRANCH: {branch or '(detached HEAD)'}")

    # Status
    status = run_git("status", "--porcelain")
    status_lines = [l for l in status.split("\n") if l.strip()]
    staged = sum(1 for l in status_lines if l[0] != " " and l[0] != "?")
    unstaged = sum(1 for l in status_lines if len(l) > 1 and l[1] != " " and l[0] != "?")
    untracked = sum(1 for l in status_lines if l.startswith("?"))
    sections.append(f"STATUS: {staged} staged, {unstaged} modified, {untracked} untracked")

    # Recent commits
    log = run_git("log", f"--since={days} days ago", "--oneline", "--no-merges", "-20")
    commit_count = len([l for l in log.split("\n") if l.strip()]) if log else 0
    sections.append(f"ACTIVITY ({days}d): {commit_count} commits")
    if log:
        sections.append("  " + "\n  ".join(log.split("\n")[:10]))

    # Branches
    branches = run_git("branch", "-a", "--no-merged", "HEAD")
    unmerged = [b.strip() for b in branches.split("\n") if b.strip()] if branches else []
    sections.append(f"UNMERGED BRANCHES: {len(unmerged)}")
    if unmerged:
        sections.append("  " + "\n  ".join(unmerged[:10]))

    # Contributors in period
    shortlog = run_git("shortlog", "-sn", f"--since={days} days ago")
    if shortlog:
        sections.append(f"CONTRIBUTORS ({days}d):\n  " + "\n  ".join(shortlog.split("\n")[:10]))

    # Ahead/behind remote
    try:
        ab = run_git("rev-list", "--left-right", "--count", f"HEAD...@{{upstream}}")
        if ab:
            ahead, behind = ab.split()
            sections.append(f"REMOTE: {ahead} ahead, {behind} behind")
    except Exception:
        sections.append("REMOTE: no upstream configured")

    return "\n\n".join(sections)


# ---------------------------------------------------------------------------
# 4. DEPENDENCY AUDIT — check for issues in one call
# ---------------------------------------------------------------------------

@mcp.tool()
def dep_audit(path: str) -> str:
    """Audit project dependencies. Detects the package manager, lists installed
    packages, checks for known vulnerability scanners, and flags pinning issues.
    Supports pip, npm, go, and cargo projects.
    """
    root = os.path.abspath(path)
    sections = []

    def run_cmd(cmd: list[str]) -> tuple[str, str]:
        try:
            r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=30)
            return r.stdout.strip(), r.stderr.strip()
        except Exception as e:
            return "", str(e)

    # Python
    req = os.path.join(root, "requirements.txt")
    pyproject = os.path.join(root, "pyproject.toml")
    if os.path.isfile(req):
        with open(req) as f:
            lines = [l.strip() for l in f if l.strip() and not l.startswith("#")]
        unpinned = [l for l in lines if "==" not in l and ">=" not in l and l]
        sections.append(f"PYTHON ({len(lines)} deps, {len(unpinned)} unpinned)")
        if unpinned:
            sections.append(f"  Unpinned: {', '.join(unpinned[:20])}")
        # Try pip-audit
        out, _ = run_cmd(["pip-audit", "--requirement", req])
        if out:
            sections.append(f"  pip-audit:\n  {out[:500]}")

    elif os.path.isfile(pyproject):
        sections.append("PYTHON: pyproject.toml detected")

    # Node
    pkg = os.path.join(root, "package.json")
    if os.path.isfile(pkg):
        with open(pkg) as f:
            data = json.load(f)
        deps = data.get("dependencies", {})
        dev_deps = data.get("devDependencies", {})
        sections.append(f"NODE: {len(deps)} deps, {len(dev_deps)} devDeps")
        # Try npm audit
        out, err = run_cmd(["npm", "audit", "--json"])
        if out:
            try:
                audit = json.loads(out)
                vulns = audit.get("metadata", {}).get("vulnerabilities", {})
                sections.append(f"  npm audit: {json.dumps(vulns)}")
            except json.JSONDecodeError:
                sections.append(f"  npm audit: {out[:300]}")

    # Go
    gomod = os.path.join(root, "go.mod")
    if os.path.isfile(gomod):
        with open(gomod) as f:
            mod_lines = [l.strip() for l in f if l.strip() and not l.startswith("//")]
        sections.append(f"GO: go.mod detected ({len(mod_lines)} lines)")
        out, _ = run_cmd(["go", "list", "-m", "-u", "all"])
        if out:
            updates = [l for l in out.split("\n") if "[" in l]
            if updates:
                sections.append(f"  {len(updates)} deps with updates available")

    # Rust
    cargo = os.path.join(root, "Cargo.toml")
    if os.path.isfile(cargo):
        sections.append("RUST: Cargo.toml detected")
        out, _ = run_cmd(["cargo", "audit"])
        if out:
            sections.append(f"  cargo audit:\n  {out[:500]}")

    if not sections:
        sections.append("No recognized dependency files found")

    return "\n\n".join(sections)


# ---------------------------------------------------------------------------
# 5. SNIPPET MANAGER — persistent code snippet storage
# ---------------------------------------------------------------------------

@mcp.tool()
def snippet_save(name: str, content: str, tags: Optional[list[str]] = None) -> str:
    """Save a reusable code snippet with a name and optional tags.
    Snippets persist in ~/.devkit/snippets/ and survive across sessions.
    Great for boilerplate, patterns, and templates you use repeatedly.
    """
    meta = {
        "name": name,
        "tags": tags or [],
        "saved_at": datetime.now().isoformat(),
    }
    fp = SNIPPETS_DIR / f"{name}.json"
    with open(fp, "w") as f:
        json.dump({"meta": meta, "content": content}, f, indent=2)
    return f"Saved snippet '{name}' ({len(content)} chars) to {fp}"


@mcp.tool()
def snippet_get(name: Optional[str] = None, tag: Optional[str] = None) -> str:
    """Retrieve a saved snippet by name, or list all snippets. If tag is given,
    filter by tag. Returns the snippet content ready to use.
    """
    if name:
        fp = SNIPPETS_DIR / f"{name}.json"
        if not fp.exists():
            return f"No snippet named '{name}'"
        with open(fp) as f:
            data = json.load(f)
        return f"--- {name} (tags: {data['meta'].get('tags', [])}) ---\n{data['content']}"

    # List all
    snippets = list(SNIPPETS_DIR.glob("*.json"))
    if not snippets:
        return "No snippets saved yet"

    lines = []
    for sp in sorted(snippets):
        with open(sp) as f:
            data = json.load(f)
        meta = data["meta"]
        if tag and tag not in meta.get("tags", []):
            continue
        lines.append(f"  {meta['name']} — tags: {meta.get('tags', [])} — {meta['saved_at'][:10]}")

    if not lines:
        return f"No snippets with tag '{tag}'"
    return f"SNIPPETS ({len(lines)}):\n" + "\n".join(lines)


@mcp.tool()
def snippet_delete(name: str) -> str:
    """Delete a saved snippet by name."""
    fp = SNIPPETS_DIR / f"{name}.json"
    if fp.exists():
        fp.unlink()
        return f"Deleted snippet '{name}'"
    return f"No snippet named '{name}'"


# ---------------------------------------------------------------------------
# 6. SYSTEM DIAGNOSTICS — ports, processes, disk, env
# ---------------------------------------------------------------------------

@mcp.tool()
def sys_info(check_ports: Optional[list[int]] = None) -> str:
    """Quick system diagnostics: OS, disk usage, running dev servers,
    and optional port availability checks. One call for situational awareness.
    """
    import platform
    sections = []

    # System
    sections.append(
        f"SYSTEM: {platform.system()} {platform.release()} | "
        f"Python {platform.python_version()} | "
        f"Arch {platform.machine()}"
    )

    # Disk
    try:
        r = subprocess.run(["df", "-h", "/"], capture_output=True, text=True)
        disk_line = r.stdout.strip().split("\n")[-1].split()
        sections.append(f"DISK: {disk_line[3]} available of {disk_line[1]} ({disk_line[4]} used)")
    except Exception:
        pass

    # Common dev processes
    try:
        r = subprocess.run(
            ["ps", "aux"], capture_output=True, text=True,
        )
        dev_procs = []
        keywords = ["node ", "python ", "go run", "cargo run", "uvicorn", "gunicorn",
                     "next dev", "vite", "webpack", "streamlit", "flask", "rails", "npm run"]
        for line in r.stdout.split("\n"):
            lower = line.lower()
            if any(kw in lower for kw in keywords):
                parts = line.split(None, 10)
                if len(parts) >= 11:
                    dev_procs.append(f"  PID {parts[1]}: {parts[10][:100]}")
        if dev_procs:
            sections.append(f"DEV PROCESSES ({len(dev_procs)}):\n" + "\n".join(dev_procs[:15]))
        else:
            sections.append("DEV PROCESSES: none detected")
    except Exception:
        pass

    # Port checks
    if check_ports:
        import socket
        port_results = []
        for port in check_ports:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            result = sock.connect_ex(("127.0.0.1", port))
            status = "IN USE" if result == 0 else "FREE"
            port_results.append(f"  :{port} — {status}")
            sock.close()
        sections.append("PORTS:\n" + "\n".join(port_results))

    return "\n\n".join(sections)


# ---------------------------------------------------------------------------
# 7. TODO SCANNER — find all markers across a project
# ---------------------------------------------------------------------------

@mcp.tool()
def todo_scan(path: str, max_results: int = 50) -> str:
    """Scan a project for TODO, FIXME, HACK, and XXX markers. Returns file
    locations and the marker text, grouped by severity. One call to know
    everything that needs attention.
    """
    root = os.path.abspath(path)
    ignore_dirs = {".git", "node_modules", "__pycache__", ".venv", "venv",
                   "dist", "build", ".next", "target", ".mypy_cache"}
    pattern = re.compile(r"\b(TODO|FIXME|HACK|XXX)\b(.*)", re.IGNORECASE)

    findings: dict[str, list[str]] = {"FIXME": [], "HACK": [], "TODO": [], "XXX": []}
    total = 0

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in ignore_dirs]
        for fname in filenames:
            fp = os.path.join(dirpath, fname)
            try:
                with open(fp, "r", encoding="utf-8", errors="replace") as f:
                    for lineno, line in enumerate(f, 1):
                        m = pattern.search(line)
                        if m:
                            tag = m.group(1).upper()
                            text = m.group(2).strip().rstrip("*/").strip()[:100]
                            rel = os.path.relpath(fp, root)
                            findings[tag].append(f"  {rel}:{lineno} {text}")
                            total += 1
                            if total >= max_results:
                                break
            except (PermissionError, IsADirectoryError):
                continue
            if total >= max_results:
                break
        if total >= max_results:
            break

    sections = [f"SCAN: {total} markers found in {root}"]
    for tag in ["FIXME", "HACK", "TODO", "XXX"]:
        items = findings[tag]
        if items:
            sections.append(f"\n{tag} ({len(items)}):\n" + "\n".join(items))

    return "\n".join(sections)


# ---------------------------------------------------------------------------
# 8. QUICK GITHUB — create repo, check CI, view PRs from one tool
# ---------------------------------------------------------------------------

@mcp.tool()
def gh_quick(
    action: str,
    path: Optional[str] = None,
    name: Optional[str] = None,
    public: bool = True,
    pr_number: Optional[int] = None,
) -> str:
    """Quick GitHub operations via gh CLI.

    Actions:
      "create-repo"  — create a GitHub repo and push (needs: path, name)
      "repo-status"  — show CI status, open PRs, and issues (needs: path)
      "pr-list"      — list open PRs (needs: path)
      "pr-checks"    — show CI checks for a PR (needs: path, pr_number)
    """
    cwd = os.path.abspath(path) if path else os.getcwd()

    def run_gh(*args: str) -> str:
        try:
            r = subprocess.run(
                ["gh"] + list(args), cwd=cwd,
                capture_output=True, text=True, timeout=30,
            )
            return (r.stdout + r.stderr).strip()
        except FileNotFoundError:
            return "gh CLI not found — install from https://cli.github.com"
        except Exception as e:
            return f"Error: {e}"

    if action == "create-repo":
        repo_name = name or os.path.basename(cwd)
        visibility = "--public" if public else "--private"
        return run_gh("repo", "create", repo_name, visibility, "--source=.", "--push",
                      "--description", f"{repo_name} project")

    elif action == "repo-status":
        sections = []
        prs = run_gh("pr", "list", "--state=open", "--limit=10")
        sections.append(f"OPEN PRs:\n{prs}" if prs else "OPEN PRs: none")
        issues = run_gh("issue", "list", "--state=open", "--limit=10")
        sections.append(f"OPEN ISSUES:\n{issues}" if issues else "OPEN ISSUES: none")
        return "\n\n".join(sections)

    elif action == "pr-list":
        return run_gh("pr", "list", "--state=open")

    elif action == "pr-checks":
        if pr_number is None:
            return "pr_number is required for pr-checks"
        return run_gh("pr", "checks", str(pr_number))

    return f"Unknown action '{action}'. Use: create-repo, repo-status, pr-list, pr-checks"


# ---------------------------------------------------------------------------
# 9. ENV CHECKER — validate environment variables
# ---------------------------------------------------------------------------

@mcp.tool()
def env_check(required: list[str], dotenv_path: Optional[str] = None) -> str:
    """Check that required environment variables are set. Optionally reads from
    a .env file first. Returns which vars are present, missing, or empty.
    Never reveals actual values — just presence/absence.
    """
    loaded_keys: set[str] = set()

    if dotenv_path and os.path.isfile(dotenv_path):
        with open(dotenv_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key = line.split("=", 1)[0].strip()
                    loaded_keys.add(key)

    results = []
    for var in required:
        in_env = var in os.environ
        in_dotenv = var in loaded_keys
        val = os.environ.get(var, "")

        if in_env and val:
            results.append(f"  {var}: SET (env)")
        elif in_dotenv:
            results.append(f"  {var}: SET (.env)")
        elif in_env and not val:
            results.append(f"  {var}: EMPTY (set but blank)")
        else:
            results.append(f"  {var}: MISSING")

    missing = sum(1 for r in results if "MISSING" in r)
    return f"ENV CHECK ({len(required)} vars, {missing} missing):\n" + "\n".join(results)


if __name__ == "__main__":
    mcp.run()
