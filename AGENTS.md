# AI CLI Agents Detector

This project detects AI CLI agents installed on the system.

## Structure

- `ai-agents.py` — main tool (English)
- `ai-agents_pl.py` — Polish version

## Agent definitions

Add new agents to `AGENT_DEFS` list in the script:
- tuple: `(binary_name, [config_dirs], [config_files])`
- Then add it to `AGENT_BIN_NAMES` set
- Optionally add uninstall info to `UNINSTALL_INFO`

## Agent markers for project detection

Add agent marker files to `KNOWN_MARKERS` in `get_usage_history()`.
Add AGENTS.md content signatures to `AGENTS_MD_PREFIXES`.

## Testing

Run directly:
```bash
python3 ai-agents.py
python3 ai-agents.py --json
```
