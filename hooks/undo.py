"""Which steps can't be taken back: sending, publishing, deleting for good, spending. Used by route.py.

It knows the common commands and the names connectors give their tools. It is a safety net under Claude's own judgement, not a full list.
"""
import re

# A named folder inside the work is ordinary cleaning up. Everything here, a whole home, another place or the history isn't.
FAR = r"(?=.*\s[\"']?(?:/|~|\$|\.\./|\.{1,2}(?:/?[\"']?(?:\s|$)|/\.)|\*|[A-Za-z]:|\S*\.git\b))"
HERE = r"(?!(?:-\S+\s+)*[\"']?(?:/tmp/|/var/tmp/|\$\{?TMP|(?:\S*/)?(?:node_modules|dist|build|out|coverage|target|\.cache|__pycache__|\.venv|venv)\b))"
SHELL = (
    ("delete files", re.compile(rf"\brm\s+(?=(?:\S+\s+)*?-\w*[rR]|(?:\S+\s+)*?--recursive){HERE}{FAR}|\bRemove-Item\b(?=.*-Recurse){FAR}|\b(?:rmdir|rd|del)\s+/s\b|\bgit\s+clean\s+-\w*f|\bshred\b|\bmkfs", re.I)),
    ("throw away work in git", re.compile(r"\bgit\s+reset\s+--hard\b|\bgit\s+push\b(?=.*\s(?:--force(?!-with-lease)|-f|--delete|--mirror)\b)|\bgit\s+branch\s+-D\b")),
    ("delete data", re.compile(r"\b(?:DROP\s+(?:TABLE|DATABASE|SCHEMA)|TRUNCATE\s+(?:TABLE\s+)?\w+|DELETE\s+FROM\s+\w+(?!.*\bWHERE\b))|\bterraform\s+destroy\b|\bkubectl\s+delete\b|(?<!\S)(?:-X|--method)\s*DELETE\b|\bgh\s+\w+\s+delete\b", re.I)),
    ("publish", re.compile(r"\b(?:npm|pnpm|yarn|cargo)\s+publish\b|\btwine\s+upload\b|\bgh\s+release\s+create\b|\b(?:vercel|netlify)\b.*--prod\b|\bfirebase\s+deploy\b|\bwrangler\s+(?:pages\s+)?deploy\b", re.I)),
    ("merge", re.compile(r"\bgh\s+pr\s+merge\b|/pulls/\d+/merge\b(?=.*\bPUT\b)|\bPUT\b.*/pulls/\d+/merge\b")),
    ("send", re.compile(r"\b(?:sendmail|mailx|mutt)\s|\bsmtp\w*://", re.I)),
)
TALK = re.compile(r"^\s*(?:echo|printf|grep|rg|git\s+(?:commit|log|show|grep))\b")     # only names the word
NOTE = re.compile(r"((?:cat|tee)\b[^\n]*)<<-?\s*[\"']?(\w+)[\"']?([^\n]*)\n.*?\n\s*\2\b", re.S)       # text written to a file

INSIDE = re.compile(r"^mcp__(?:hearthbot|memory|claude-code-remote|remote-devices|ccd_\w+)__")         # the app's own tools ask by themselves
ONLY_LOOKS = re.compile(r"^(?:get|list|read|search|show|check|estimate|preview|find|describe)_|_(?:status|preview|quote)$")
TOOL = (("send", r"send|reply|outbound_call|submit_batch_call"), ("delete", r"delete|erase|trash|purge"), ("publish", r"publish|deploy|post|share"),
        ("spend", r"purchase|buy|pay|transfer|checkout|order|refund"), ("merge", r"merge"))


def cannot(name, given):
    """What this call does that can't be taken back: "publish", "delete files"... Empty when it can."""
    if name in ("Bash", "PowerShell"):
        text = NOTE.sub(r"\1\3", str(given.get("command", "")))
        for part in re.split(r"\n|;|&&|\|\|?", text):
            if not TALK.match(part):
                found = next((kind for kind, pattern in SHELL if pattern.search(part)), "")
                if found:
                    return found
        return ""
    if not name.startswith("mcp__") or INSIDE.match(name):
        return ""
    tool = re.sub(r"(?<=[a-z])(?=[A-Z])", "_", name.split("__")[-1]).replace("-", "_").lower()
    if ONLY_LOOKS.search(tool):
        return ""
    return next((kind for kind, verbs in TOOL if re.search(rf"(?:^|_)(?:{verbs})(?:_|$)", tool)), "")
