#!/usr/bin/env python3
"""Check a repository's AGENTS.md setup across tools (stdlib only).

Reports every instruction file (AGENTS.md, AGENTS.override.md, CLAUDE.md, CLAUDE.local.md,
GEMINI.md, .github/copilot-instructions.md, .cursor/rules/*.mdc), then checks:

  empty            empty files (Codex skips them)
  size-chain       combined AGENTS size from the root to a directory above Codex's default
                   32 KiB project_doc_max_bytes (later files get truncated)
  long             a single file over 300 lines
  no-commands      no `code`-formatted commands
  claude-shadow    a CLAUDE.md / CLAUDE.local.md next to or above an AGENTS.md that does not import it
                   (Claude Code then reads CLAUDE.md instead of AGENTS.md)
  broken-link      relative Markdown links to files that do not exist
  secret           something that looks like a credential
  override-sibling AGENTS.override.md and AGENTS.md in the same directory (only the override is read by Codex)

Usage: agents_md_check.py [repo-root] [--json]   Exit 1 if any error.
"""
import json
import os
import re
import sys

NAMES = {"AGENTS.md", "AGENTS.override.md", "CLAUDE.md", "CLAUDE.local.md", "GEMINI.md"}
SKIP = {".git", "node_modules", ".venv", "venv", "dist", "build", "target", "vendor", "__pycache__"}
CODEX_LIMIT = 32 * 1024
LINK = re.compile(r"\]\((?!https?://|#|mailto:)([^)\s]+)\)")
FENCE = re.compile(r"^```.*?^```", re.S | re.M)
SECRET = re.compile(r"(AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{36,}|sk-[A-Za-z0-9_\-]{32,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)")


def find_files(root):
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP and not (d.startswith(".") and d not in (".github", ".cursor", ".claude")))
        rel = os.path.relpath(dirpath, root)
        for f in sorted(filenames):
            p = os.path.join(rel, f) if rel != "." else f
            if f in NAMES or p.replace(os.sep, "/") == ".github/copilot-instructions.md" \
                    or (f.endswith(".mdc") and ".cursor" in p.split(os.sep)) or f.endswith(".instructions.md"):
                found.append(p)
    return found


def read(root, rel):
    with open(os.path.join(root, rel), encoding="utf-8", errors="replace") as f:
        return f.read()


def check(root):
    files = find_files(root)
    out = []

    def add(sev, rule, path, msg):
        out.append({"severity": sev, "rule": rule, "file": path, "message": msg})

    texts = {f: read(root, f) for f in files}
    agents = [f for f in files if os.path.basename(f) in ("AGENTS.md", "AGENTS.override.md")]
    agent_dirs = {}
    for f in agents:
        agent_dirs.setdefault(os.path.dirname(f), []).append(os.path.basename(f))
    for d, names in agent_dirs.items():
        if len(names) == 2:
            add("warning", "override-sibling", os.path.join(d, "AGENTS.override.md"),
                "Codex reads only AGENTS.override.md in this directory; AGENTS.md here is ignored by Codex.")
    for f, t in texts.items():
        if not t.strip():
            add("warning", "empty", f, "empty file (Codex skips empty files)")
            continue
        if t.count("\n") > 300:
            add("warning", "long", f, f"{t.count(chr(10))} lines; long instruction files are followed less reliably")
        base = os.path.basename(f)
        if base in ("AGENTS.md", "AGENTS.override.md", "CLAUDE.md", "GEMINI.md") and "`" not in t \
                and not re.search(r"^@\S", t, re.M):
            add("warning", "no-commands", f, "no `code` formatted commands; agents need exact build/test commands")
        for target in LINK.findall(FENCE.sub("", t)):
            target = target.split("#")[0]
            if target and not os.path.exists(os.path.join(root, os.path.dirname(f), target)):
                add("error", "broken-link", f, f"link to missing file {target}")
        if SECRET.search(t):
            add("error", "secret", f, "possible credential in an instruction file")
    # Codex: concatenated size from root to each directory that has an AGENTS file
    for d in agent_dirs:
        chain, size, cur = [], 0, d
        parts = [] if d in ("", ".") else d.split(os.sep)
        for i in range(len(parts) + 1):
            sub = os.path.join(*parts[:i]) if i else ""
            names = agent_dirs.get(sub, [])
            pick = "AGENTS.override.md" if "AGENTS.override.md" in names else ("AGENTS.md" if names else None)
            if pick:
                p = os.path.join(sub, pick) if sub else pick
                size += len(texts[p].encode("utf-8"))
                chain.append(p)
        if size > CODEX_LIMIT:
            add("warning", "size-chain", chain[-1],
                f"combined size {size} bytes along {' -> '.join(chain)} exceeds Codex's default 32 KiB limit")
    # Claude Code: a CLAUDE.md at or above an AGENTS.md directory shadows it unless it imports it
    claude = [f for f in files if os.path.basename(f) in ("CLAUDE.md", "CLAUDE.local.md")]
    for a in agents:
        if os.path.basename(a) != "AGENTS.md":
            continue
        adir = os.path.dirname(a)
        for c in claude:
            cdir = os.path.dirname(c)
            above = cdir == adir or cdir == "" or adir.startswith(cdir + os.sep)
            if above and not re.search(r"(?m)^\s*@(\./)?AGENTS\.md\b", texts[c]) and not os.path.islink(os.path.join(root, c)):
                add("warning", "claude-shadow", c,
                    f"Claude Code reads this instead of {a} (by default). Add '@AGENTS.md' to it, or remove it.")
    return files, out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    as_json = "--json" in argv
    args = [a for a in argv if not a.startswith("--")]
    root = args[0] if args else "."
    files, findings = check(root)
    if as_json:
        print(json.dumps({"files": files, "findings": findings}, indent=2))
    else:
        print("Instruction files:")
        for f in files or ["(none)"]:
            print(f"  {f}")
        for x in findings:
            print(f"{x['file']}: {x['severity']}: [{x['rule']}] {x['message']}")
        print(f"{len(findings)} finding(s)")
    return 1 if any(x["severity"] == "error" for x in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
