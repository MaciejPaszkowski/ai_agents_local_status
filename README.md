# AI CLI Agents Detector

Detects installed AI CLI agents, API keys, AI models (Ollama, LM Studio), and projects on your system.

## Usage

```bash
python3 ai-agents.py          # default: show everything
python3 ai-agents.py --json   # JSON output (machine-readable)
python3 ai-agents.py --uninstall  # interactive uninstall mode
```

## What it detects

### AI CLI Agents
Scans `PATH` + standard config directories for: opencode, Claude Code, Codex, Cursor, Kiro, Zencoder, Freebuff, Aider, Copilot, Tabby, and more.

### API Keys
Reads environment variables (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, etc.) and Codex auth files. Keys are masked on display.

### Usage History
Extracts project directories from:
- Claude Code: `~/.claude/projects/`, sessions, `history.jsonl`
- Codex: `~/.codex/config.toml`, session JSONL files
- Kiro: session files in `~/.kiro/sessions/cli/`
- Zencoder: session files in `~/.zencoder/sessions/`
- Freebuff: projects in `~/.config/manicode/projects/`

Also scans `~/AI/`, `~/programing/`, `~/projects/` for directories with agent markers (`.claude/`, `.opencode/`, `.cursor/`, `.cursorrules`, `.codex/`, `AGENTS.md`, etc.)

### AI Models
- **Ollama**: lists locally pulled models
- **LM Studio**: scans `~/.lmstudio/models/` and queries the local API

## Uninstall

```bash
python3 ai-agents.py --uninstall
```

Shows removal commands for each detected agent and can execute them interactively.

## Cross-platform

Runs on Linux, macOS, and Windows with Python 3.9+. No external dependencies (stdlib only).

## Polish version

A Polish-language version is available as `ai-agents_pl.py`.
