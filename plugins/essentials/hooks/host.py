"""Tells the pack's scripts where Codex keeps what they look for. Imported first, by the hook and by every script that reads a chat.

The scripts were written for Claude Code: they look for its settings folder and the id of the chat in two variables. In Codex
the folder is this plugin's own data folder, where codex.py keeps a record of each chat, so nothing here depends on
Codex's own chat files.
"""
import os
from pathlib import Path

SESSION = os.environ.get("CODEX_SESSION_ID") or os.environ.get("CODEX_THREAD_ID") or ""


def data():
    if os.environ.get("PLUGIN_DATA"):
        return Path(os.environ["PLUGIN_DATA"])                 # Codex gives this to a hook, not to a command
    plugins = next((p for p in Path(__file__).resolve().parents if p.name == "plugins" and (p / "data").is_dir()), None)
    if not plugins:
        return Path.home() / ".codex" / "essentials-data"
    # Codex names the folder with a code, so look for the one with this chat's record, or else the last one the hooks wrote in.
    kept = sorted((p for p in plugins.glob("data/**/projects/codex") if p.is_dir()), key=lambda p: p.stat().st_mtime, reverse=True)
    mine = [p for p in kept if (p / f"{chat_id(SESSION)}.jsonl").is_file()]
    return (mine or kept or [plugins / "data" / "essentials" / "projects" / "codex"])[0].parents[1]


def chat_id(given):
    """Codex ids begin with the time, so two chats of one minute look alike in the first eight signs, which is all the project files keep.
    The last block goes first. real_id turns it round again."""
    first, _, last = given.rpartition("-")
    return f"{last}-{first}" if first else given


def real_id(given):
    first, _, rest = given.partition("-")
    return f"{rest}-{first}" if rest else given


os.environ["CLAUDE_CONFIG_DIR"] = str(data())
os.environ["CLAUDE_CODE_SESSION_ID"] = chat_id(SESSION)
