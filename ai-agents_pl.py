#!/usr/bin/env python3
"""Universalne narzędzie do wykrywania agentów AI CLI, kluczy API, modeli i projektów.

Działa na Linux/macOS/Windows bez zmian w kodzie.
Szuka agentów po nazwie w PATH, przeszukuje standardowe katalogi konfiguracyjne.
Opcja --uninstall pokazuje jak odinstalować wybranego agenta.
"""

import json
import os
import shutil
import subprocess
import platform
import sys
from pathlib import Path
from typing import Optional, List, Dict

HOME = Path.home()
XDG_CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", HOME / ".config"))
XDG_DATA = Path(os.environ.get("XDG_DATA_HOME", HOME / ".local" / "share"))
LOCAL_BIN = HOME / ".local" / "bin"

if platform.system() == "Windows":
    APPDATA = Path(os.environ.get("APPDATA", HOME / "AppData" / "Roaming"))
    LOCALAPPDATA = Path(os.environ.get("LOCALAPPDATA", HOME / "AppData" / "Local"))
else:
    APPDATA = XDG_CONFIG
    LOCALAPPDATA = XDG_DATA

AGENT_DEFS: List[tuple] = [
    ("opencode",            [XDG_CONFIG / "opencode", HOME / ".opencode"],             ["opencode.json"]),
    ("claude",              [HOME / ".claude"],                                         ["settings.json"]),
    ("codex",               [HOME / ".codex"],                                          ["config.toml", "auth.json"]),
    ("cursor-agent",        [HOME / ".cursor-agent", XDG_CONFIG / "cursor-agent"],      []),
    ("agent",               [HOME / ".cursor-agent", XDG_CONFIG / "cursor-agent"],      []),
    ("kiro-cli",            [HOME / ".kiro", XDG_CONFIG / "kiro"],                      []),
    ("kiro-cli-term",       [HOME / ".kiro", XDG_CONFIG / "kiro"],                      []),
    ("openclaw",            [HOME / ".openclaw", XDG_CONFIG / "openclaw"],              []),
    ("zencoder",            [HOME / ".zencoder", XDG_CONFIG / "zencoder"],              []),
    ("freebuff",            [XDG_CONFIG / "manicode"],                                  ["freebuff-metadata.json"]),
    ("agy",                 [XDG_CONFIG / "agy", HOME / ".agy"],                        []),
]

AGENT_BIN_NAMES = {
    "opencode", "claude", "codex", "agent", "cursor-agent",
    "kiro-cli", "kiro-cli-term", "kiro-cli-chat",
    "openclaw", "zencoder", "aider", "copilot", "tabby",
    "freebuff", "agy",
}

SKIP_BINS = {
    "python3", "python3.12", "python3.13", "python3.14", "python3.14t",
    "fish", "nu", "zsh", "bash", "sh", "dash",
    "node", "npm", "npx", "go", "rustc", "cargo",
    "git", "curl", "wget", "vim", "nvim", "code", "cursor",
    "ai-agents",
}

# ----- informacje o odinstalowywaniu -----
UNINSTALL_INFO: Dict[str, dict] = {
    "opencode": {
        "method": "npm",
        "cmd": "npm uninstall -g @opencode-ai/cli",
        "note": "Usuwa też ~/.opencode/ i ~/.config/opencode/ jeśli chcesz oczyścić konfig"
    },
    "claude": {
        "method": "npm",
        "cmd": "npm uninstall -g @anthropic-ai/claude-code",
        "alt": "Jeśli instalowane przez brew: brew uninstall claude-code",
        "note": "Usuwa też ~/.claude/ jeśli chcesz oczyścić konfig"
    },
    "codex": {
        "method": "npm",
        "cmd": "npm uninstall -g @openai/codex",
        "note": "Usuwa też ~/.codex/ jeśli chcesz oczyścić konfig"
    },
    "cursor-agent": {
        "method": "npm",
        "cmd": "npm uninstall -g cursor-agent",
        "note": "Usuwa też ~/.cursor-agent/ jeśli chcesz oczyścić konfig"
    },
    "agent": {
        "method": "npm",
        "cmd": "npm uninstall -g cursor-agent",
        "note": "agent to alias do cursor-agent; usuń cursor-agent"
    },
    "kiro-cli": {
        "method": "brew",
        "cmd": "brew uninstall --cask kiro-cli",
        "alt": "Lub usuń aplikację: rm -rf /Applications/Kiro\\ CLI.app",
        "note": "Usuwa też ~/.kiro/ jeśli chcesz oczyścić konfig"
    },
    "kiro-cli-term": {
        "method": "brew",
        "cmd": "brew uninstall --cask kiro-cli",
        "note": "Część pakietu kiro-cli"
    },
    "openclaw": {
        "method": "npm",
        "cmd": "npm uninstall -g openclaw",
        "note": "Jeśli npm prefix -g wskazuje na nvm a openclaw jest w /opt/homebrew/ -> usuń ręcznie: rm \"$(which openclaw)\" && rm -rf /opt/homebrew/lib/node_modules/openclaw"
    },
    "zencoder": {
        "method": "manual",
        "cmd": "rm -rf ~/.zencoder ~/.local/share/zencoder",
        "note": "Zencoder nie ma oficjalnego uninstallera"
    },
    "freebuff": {
        "method": "npm",
        "cmd": "npm uninstall -g freebuff",
        "note": "Usuwa też ~/.config/manicode/ jeśli chcesz oczyścić konfig"
    },
    "agy": {
        "method": "npm",
        "cmd": "npm uninstall -g agy",
        "note": "Sprawdź najpierw: npm ls -g agy"
    },
}

ENV_API_KEYS = [
    "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN",
    "GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_GENAI_API_KEY",
    "AWS_ACCESS_KEY_ID", "AZURE_OPENAI_KEY", "COHERE_API_KEY",
    "AI21_API_KEY", "REPLICATE_API_TOKEN", "HUGGINGFACE_TOKEN",
    "TOGETHER_API_KEY", "GROQ_API_KEY", "PERPLEXITY_API_KEY",
    "DEEPSEEK_API_KEY", "MISTRAL_API_KEY", "CLAUDE_API_KEY",
    "OPENROUTER_API_KEY", "FIREWORKS_API_KEY",
    "ANTHROPIC_BASE_URL", "OPENAI_BASE_URL",
]


def mask_key(value: str) -> str:
    if not value:
        return ""
    if len(value) <= 8:
        return value[:2] + "***"
    return value[:6] + "..." + value[-4:]


def find_binary(name: str) -> Optional[str]:
    which = shutil.which(name)
    if which:
        return which
    extras = [
        LOCAL_BIN / name,
        HOME / ".opencode" / "bin" / name,
        Path("/usr/local/bin") / name,
        Path("/opt/homebrew/bin") / name,
    ]
    for p in extras:
        if p.exists() and os.access(p, os.X_OK):
            return str(p)
    return None


def resolve_symlink(path: str) -> str:
    try:
        target = os.path.realpath(path)
        if target != path:
            return f"{path} -> {target}"
    except OSError:
        pass
    return path


# ==================== DETEKCJA AGENTÓW ====================

def scan_extra_bins() -> List[dict]:
    found = []
    seen_names = set()
    dirs_to_scan = [LOCAL_BIN]
    npm_bin = shutil.which("npm")
    if npm_bin:
        r = subprocess.run(
            ["npm", "root", "-g"], capture_output=True, text=True, timeout=5
        ).stdout.strip()
        if r:
            dirs_to_scan.append(Path(r).parent / "bin")
    for scan_dir in dirs_to_scan:
        if not scan_dir or not scan_dir.exists():
            continue
        for f in sorted(scan_dir.iterdir()):
            name = f.name
            if name in seen_names or name in SKIP_BINS or name.startswith("python"):
                continue
            if f.is_file() and os.access(f, os.X_OK):
                seen_names.add(name)
                found.append({"name": name, "location": resolve_symlink(str(f))})
    return found


def check_agents() -> List[dict]:
    known = set()
    agents = []
    for binary_name, config_dirs, config_files in AGENT_DEFS:
        if binary_name in known:
            continue
        known.add(binary_name)
        loc = find_binary(binary_name)
        conf_dirs_found = [str(d) for d in config_dirs if d.exists()]
        conf_files_found = []
        for d in config_dirs:
            for cf in config_files:
                p = d / cf
                if p.exists():
                    conf_files_found.append(str(p))
        display = {
            "claude": "claude (Claude Code)",
            "agent": "agent (Cursor)",
            "cursor-agent": "cursor-agent (Cursor)",
            "kiro-cli": "kiro",
            "kiro-cli-term": "kiro (terminal)",
        }.get(binary_name, binary_name)
        status = "niewykryty"
        if loc:
            status = "zainstalowany"
        elif conf_dirs_found or conf_files_found:
            status = "możliwy (config istnieje)"
        agents.append({
            "name": display,
            "binary": binary_name,
            "status": status,
            "location": resolve_symlink(loc) if loc else None,
            "config_dirs": conf_dirs_found,
            "config_files": conf_files_found,
        })
    return agents


# ==================== KLUCZE API ====================

def check_api_keys() -> List[dict]:
    keys = []
    for var in ENV_API_KEYS:
        value = os.environ.get(var)
        if value:
            keys.append({"source": "env", "name": var, "value": mask_key(value)})
    for path in [HOME / ".codex" / "auth.json", APPDATA / "codex" / "auth.json"]:
        if path.exists():
            try:
                data = json.loads(path.read_text())
                for key in ("OPENAI_API_KEY", "api_key"):
                    val = data.get(key)
                    if val:
                        keys.append({"source": str(path), "name": key, "value": mask_key(val)})
            except (json.JSONDecodeError, OSError):
                pass
    return keys


# ==================== PROJEKTY / KATALOGI ====================

def _read_jsonl_reverse(path: Path) -> List[dict]:
    lines = path.read_text().strip().splitlines()
    result = []
    for line in reversed(lines):
        if not line.strip():
            continue
        try:
            result.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return result


def _extract_codex_cwds(codex_base: Path) -> List[str]:
    """Extracts all cwd values from Codex session JSONL files."""
    cwds = []
    sess_root = codex_base / "sessions"
    if not sess_root.exists():
        return cwds
    for root, _dirs, files in os.walk(str(sess_root)):
        for fname in files:
            if not fname.endswith(".jsonl"):
                continue
            fpath = os.path.join(root, fname)
            try:
                with open(fpath) as f:
                    for line in f:
                        try:
                            d = json.loads(line)
                            if d.get("type") == "turn_context":
                                cwd = d.get("payload", {}).get("cwd")
                                if cwd:
                                    cwds.append(cwd)
                        except json.JSONDecodeError:
                            continue
            except OSError:
                continue
    return cwds


def get_usage_history() -> List[dict]:
    """Zwraca historię użycia: lista (agent, katalog) dla wszystkich agentów.
    Dodatkowo skanuje system plików w poszukiwaniu projektów w ~/AI/."""

    def _add(agent, d, seen_pairs):
        pair = (agent, d)
        if pair not in seen_pairs:
            seen_pairs.add(pair)
            return True
        return False

    history: List[dict] = []
    seen_pairs = set()

    # ----- Claude Code -----
    for base in [HOME / ".claude", XDG_CONFIG / "claude"]:
        proj_dir = base / "projects"
        if proj_dir.exists():
            for p in sorted(proj_dir.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
                if p.is_dir():
                    real = p.name.lstrip("-").replace("-", "/") if "-" in p.name else p.name
                    if not real.startswith("/"):
                        real = "/" + real
                    if _add("Claude Code", real, seen_pairs):
                        history.append({"agent": "Claude Code", "dir": real})
        sess_dir = base / "sessions"
        if sess_dir.exists():
            for f in sorted(sess_dir.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
                if f.suffix == ".json":
                    try:
                        data = json.loads(f.read_text())
                        cwd = data.get("cwd")
                        if cwd and _add("Claude Code", cwd, seen_pairs):
                            history.append({"agent": "Claude Code", "dir": cwd})
                    except (json.JSONDecodeError, OSError):
                        pass
        history_file = base / "history.jsonl"
        if history_file.exists():
            for entry in _read_jsonl_reverse(history_file):
                project = entry.get("project", "")
                if project and _add("Claude Code", project, seen_pairs):
                    history.append({"agent": "Claude Code", "dir": project})

    # ----- Kiro -----
    for base in [HOME / ".kiro", XDG_CONFIG / "kiro"]:
        sess_dir = base / "sessions" / "cli"
        if sess_dir.exists():
            for f in sorted(sess_dir.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
                if f.is_dir() or f.suffix != ".json":
                    continue
                try:
                    data = json.loads(f.read_text())
                    cwd = data.get("cwd")
                    if cwd and _add("Kiro", cwd, seen_pairs):
                        history.append({"agent": "Kiro", "dir": cwd})
                except (json.JSONDecodeError, OSError):
                    pass

    # ----- Codex (config.toml projects + session cwds) -----
    for base in [HOME / ".codex", APPDATA / "codex"]:
        config_file = base / "config.toml"
        if config_file.exists():
            for line in config_file.read_text().splitlines():
                line = line.strip()
                if line.startswith("[projects."):
                    path = line.replace("[projects.", "", 1).rstrip("]")
                    path = path.strip('"').strip("'")
                    if path and _add("Codex", path, seen_pairs):
                        history.append({"agent": "Codex", "dir": path})
        for cwd in _extract_codex_cwds(base):
            if cwd and _add("Codex", cwd, seen_pairs):
                history.append({"agent": "Codex", "dir": cwd})

    # ----- Zencoder -----
    for base in [HOME / ".zencoder", XDG_CONFIG / "zencoder"]:
        sess_dir = base / "sessions"
        if sess_dir.exists():
            for f in sorted(sess_dir.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
                if f.suffix == ".jsonl":
                    try:
                        first_line = f.read_text().splitlines()[0]
                        d = json.loads(first_line)
                        cwd = d.get("cwd") or d.get("directory") or d.get("project")
                        if cwd and _add("Zencoder", cwd, seen_pairs):
                            history.append({"agent": "Zencoder", "dir": cwd})
                    except (json.JSONDecodeError, IndexError, OSError):
                        pass

    # ----- Freebuff / manicode projekty -----
    for base in [XDG_CONFIG / "manicode", HOME / ".config" / "manicode"]:
        proj_dir = base / "projects"
        if proj_dir.exists():
            for p in sorted(proj_dir.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
                if p.is_dir():
                    name = p.name
                    if _add("Freebuff", f"(project: {name})", seen_pairs):
                        history.append({"agent": "Freebuff", "dir": f"(project: {name})"})

    # ----- Skanowanie systemu: wykrywanie projektów po markerach agentów -----
    PROJ_DIRS = ["AI", "programing", "projects"]
    NOISY_DIRS = ["Desktop", "Documents"]
    KNOWN_MARKERS: Dict[str, List[str]] = {
        "Claude Code": [".claude"],
        "Opencode": [".opencode"],
        "Cursor": [".cursor", ".cursorrules"],
        "Codex": [".codex"],
        "Kiro": [".kiro"],
        "Zencoder": [".zencoder"],
        "Freebuff": [".manicode"],
        "Aider": [".aider", ".aider.conf.yml"],
    }
    AGENTS_MD_PREFIXES: Dict[str, str] = {
        "nextjs-agent": "Cursor",
        "claude": "Claude Code",
        "codex": "Codex",
        "opencode": "Opencode",
    }

    def _detect_agent(dir_path: str) -> Optional[str]:
        p = Path(dir_path)
        for agent, markers in KNOWN_MARKERS.items():
            for m in markers:
                if (p / m).exists():
                    return agent
        agents_md = p / "AGENTS.md"
        if agents_md.exists():
            try:
                first = agents_md.read_text()[:200].lower()
                for prefix_tag, agent in AGENTS_MD_PREFIXES.items():
                    if prefix_tag in first:
                        return agent
            except OSError:
                pass
        return None

    def _scan_dir(base: Path, require_marker: bool):
        if not base.exists():
            return
        for p in sorted(base.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
            if not p.is_dir() or p.name.startswith("."):
                continue
            path_str = str(p)
            if path_str.rstrip("/") in already_known:
                continue
            agent = _detect_agent(path_str)
            if agent is None:
                if require_marker:
                    continue
                agent = "?"
            if _add(agent, path_str, seen_pairs):
                history.append({"agent": agent, "dir": path_str})

    already_known = {e["dir"].rstrip("/") for e in history}
    for rel_dir in PROJ_DIRS:
        _scan_dir(HOME / rel_dir, require_marker=False)
    for rel_dir in NOISY_DIRS:
        _scan_dir(HOME / rel_dir, require_marker=True)

    # ----- AGENTS.md w szerszym zakresie -----
    try:
        for root, _dirs, files in os.walk(str(HOME), topdown=True):
            if "AGENTS.md" not in files:
                continue
            depth = root[len(str(HOME)):].count(os.sep)
            if depth > 3:
                continue
            path_str = root
            if path_str.rstrip("/") in already_known:
                continue
            agent = _detect_agent(path_str)
            if agent and _add(agent, path_str, seen_pairs):
                history.append({"agent": agent, "dir": path_str})
    except (OSError, PermissionError):
        pass

    return history


# ==================== MODELE OLLAMA / LM STUDIO ====================

def get_ollama_models() -> List[dict]:
    models = []
    try:
        r = subprocess.run(["ollama", "list"], capture_output=True, text=True, timeout=10)
        if r.returncode == 0:
            lines = r.stdout.strip().splitlines()
            if len(lines) > 1:
                for line in lines[1:]:
                    parts = line.split()
                    if len(parts) >= 4:
                        models.append({
                            "name": parts[0],
                            "size": parts[2] + " " + parts[3] if len(parts) > 3 else parts[2],
                        })
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return models


def get_lmstudio_models() -> List[dict]:
    models = []
    models_dir = HOME / ".lmstudio" / "models"
    if models_dir.exists():
        for provider_dir in sorted(models_dir.iterdir()):
            if provider_dir.is_dir():
                for model_dir in sorted(provider_dir.iterdir()):
                    if model_dir.is_dir():
                        model_name = model_dir.name
                        # znajdź pliki modelu
                        files = list(model_dir.glob("*.gguf")) + list(model_dir.glob("*.safetensors"))
                        if files:
                            total_size = sum(f.stat().st_size for f in files if f.exists())
                            size_str = ""
                            if total_size > 1e9:
                                size_str = f"{total_size / 1e9:.1f} GB"
                            elif total_size > 1e6:
                                size_str = f"{total_size / 1e6:.1f} MB"
                            models.append({
                                "name": model_name,
                                "provider": provider_dir.name,
                                "files": len(files),
                                "size": size_str,
                            })
    # też z API LM Studio jeśli działa
    try:
        r = subprocess.run(
            ["curl", "-s", "http://localhost:1234/v1/models"],
            capture_output=True, text=True, timeout=3
        )
        if r.returncode == 0 and r.stdout.strip():
            data = json.loads(r.stdout)
            loaded = data.get("data", [])
            if loaded:
                for m in loaded:
                    models.append({
                        "name": m.get("id", m.get("name", "?")),
                        "provider": "LM Studio (loaded)",
                        "status": "loaded in memory",
                    })
    except (json.JSONDecodeError, subprocess.TimeoutExpired):
        pass
    return models


# ==================== UNINSTALL ====================

def uninstall_mode():
    agents = check_agents()
    installed = [a for a in agents if a["status"] != "niewykryty"]

    print("=" * 60)
    print("  ODINSTALOWYWANIE AGENTÓW AI CLI")
    print("=" * 60)
    print("\n  Zainstalowane agenty:\n")

    uninstallable = []
    for i, a in enumerate(installed, 1):
        bin_name = a["binary"]
        info = UNINSTALL_INFO.get(bin_name)
        if info:
            uninstallable.append((i, a, info))
            print(f"  [{i}] {a['name']}  ({a['location']})")
        else:
            print(f"  [{i}] {a['name']}  \u274c brak informacji o odinstalowaniu")

    print()
    choice = input("  Wybierz numer agenta do odinstalowania (lub q): ").strip()
    if choice.lower() in ("q", ""):
        return

    try:
        idx = int(choice) - 1
        if idx < 0 or idx >= len(installed):
            print("  Nieprawidłowy numer.")
            return
        a = installed[idx]
        bin_name = a["binary"]
        info = UNINSTALL_INFO.get(bin_name)
        if not info:
            print(f"  Brak informacji jak odinstalować {a['name']}.")
            return

        print(f"\n  --- {a['name']} ---")
        print(f"  Lokalizacja: {a['location'] or '(nieznana)'}")
        print(f"  Metoda: {info['method']}")
        print(f"  Polecenie: {info['cmd']}")
        if info.get("alt"):
            print(f"  Alternatywnie: {info['alt']}")
        if info.get("note"):
            print(f"  Uwaga: {info['note']}")

        confirm = input("\n  Wykonać? (t/n): ").strip().lower()
        if confirm == "t":
            print(f"  >> {info['cmd']}")
            r = subprocess.run(info["cmd"], shell=True, capture_output=True, text=True)
            if r.returncode == 0:
                print(f"  \u2705 Sukces: {r.stdout.strip()[:200]}")
            else:
                print(f"  \u274c Błąd: {r.stderr.strip()[:300]}")
        else:
            print("  Anulowano.")
    except (ValueError, IndexError):
        print("  Nieprawidłowy numer.")


# ==================== GŁÓWNY WIDOK ====================

def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--uninstall":
        uninstall_mode()
        return

    agents = check_agents()
    extra_bins = scan_extra_bins()
    api_keys = check_api_keys()
    usage_history = get_usage_history()
    ollama_models = get_ollama_models()
    lmstudio_models = get_lmstudio_models()

    if "--json" in sys.argv:
        output = {
            "os": platform.system(),
            "agents": agents,
            "extra_bins": extra_bins,
            "api_keys": api_keys,
            "projects": usage_history,
            "ollama_models": ollama_models,
            "lmstudio_models": lmstudio_models,
        }
        print(json.dumps(output, indent=2, ensure_ascii=False))
        return

    os_name = platform.system()
    print("=" * 60)
    print(f"  AI CLI AGENTS DETECTOR  |  OS: {os_name}")
    print("=" * 60)

    # ----- AGENCI -----
    print("\n  ZAINSTALOWANE AGENTY AI CLI:\n")
    installed = [a for a in agents if a["status"] != "niewykryty"]
    if not installed:
        print("    (brak)")
    else:
        for a in installed:
            loc = a.get("location")
            is_installed = a["status"] == "zainstalowany"
            prefix = "\u2705" if is_installed else "\U0001f4c1"
            loc_str = f"  \u2192 {loc}" if loc else ""
            print(f"    {prefix} {a['name']}")
            if loc_str:
                print(f"       {loc_str}")
            if not is_installed and a.get("config_dirs"):
                for d in a["config_dirs"]:
                    print(f"       \U0001f4dd {d}")
            for cf in a.get("config_files", []):
                print(f"       \U0001f4dd {cf}")
    not_found = [a for a in agents if a["status"] == "niewykryty"]
    if not_found:
        names = ", ".join(a["name"] for a in not_found)
        print(f"\n    \u274c Niewykryte: {names}")

    known_bins = {a["binary"] for a in agents}
    unknown = [b for b in extra_bins if b["name"] not in known_bins]
    if unknown:
        print("\n    \U0001f50d Dodatkowe:")
        for b in unknown[:5]:
            print(f"       {b['location']}")

    # ----- HISTORIA UŻYCIA -----
    print("\n" + "=" * 60)
    print("  HISTORIA UŻYCIA (agent \u2192 katalog):\n")

    known = [e for e in usage_history if e["agent"] != "?"]
    unknown = [e for e in usage_history if e["agent"] == "?"]

    if known:
        for entry in known:
            agent = entry["agent"]
            a = agent if len(agent) <= 20 else agent[:17] + "..."
            print(f"    {a:20s} \U0001f4c1 {entry['dir']}")

    if unknown:
        print(f"\n    \u26a0 Projekty bez przypisanego agenta (brak marker\u00f3w):")
        for entry in unknown:
            print(f"    {'?':20s} \U0001f4c1 {entry['dir']}")

    if not known and not unknown:
        print("    (brak danych)")

    # ----- MODELE -----
    print("\n" + "=" * 60)
    print("  MODELE AI:\n")

    print(f"    Ollama ({len(ollama_models)}):")
    if ollama_models:
        for m in ollama_models:
            print(f"      \U0001f9e0 {m['name']}  ({m['size']})")
    else:
        print("      (brak / niedostępne)")

    if lmstudio_models:
        # dedup loaded models from file models
        loaded_ids = {m["name"] for m in lmstudio_models if m.get("status") == "loaded in memory"}
        file_models = [m for m in lmstudio_models if m.get("status") != "loaded in memory"]
        print(f"\n    LM Studio ({len(file_models)}):")
        if file_models:
            for m in file_models:
                print(f"      \U0001f9e0 {m['name']}  ({m['size']})")
        if loaded_ids:
            print(f"      (załadowane: {', '.join(loaded_ids)})")
    else:
        print("\n    LM Studio: (brak modeli lub aplikacja nieuruchomiona)")

    # ----- KLUCZE API -----
    print("\n" + "=" * 60)
    print("  KLUCZE API:\n")
    if not api_keys:
        print("    (brak)")
    else:
        for k in api_keys:
            src = "env" if k["source"] == "env" else k["source"]
            print(f"    \u2022 {k['name']}: {k['value']}  ({src})")

    # ----- UNINSTALL -----
    print("\n" + "=" * 60)
    print("  ODINSTALOWYWANIE:")
    print("\n    Uzyj: python3 ai-agents.py --uninstall")
    print()

    print()


if __name__ == "__main__":
    main()
