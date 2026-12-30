"""Which steps can't be taken back: sending, publishing, deleting for good, spending. Used by route.py.

It knows the common commands and the names connectors give their tools. It is a safety net under Claude's own judgement, not a full list.
"""
import re

# A named folder inside the work is ordinary cleaning up. Everything here, a whole home, another place or the history isn't.
FAR = r"(?=.*\s[\"']?(?:/|~|\$|\.\./|\.{1,2}(?:/?[\"']?(?:\s|$)|/\.)|\*|[A-Za-z]:|\S*\.git\b))"
OURS = re.compile(r"^(?:/tmp/|/var/tmp/|\$\{?TMP)[^\s]|^(?:\S*/)?(?:node_modules|dist|build|out|coverage|target|\.cache|__pycache__|\.venv|venv)/?$")
AWAY = re.compile(r"^(?:/|~|\$|\*|[A-Za-z]:|\.{1,2}/?$|\./?[.*])|(?:^|/)\.\.(?:/|$)|(?:^|/)\.git(?:/|$)")
RM = re.compile(r"(?<!git )\brm\s+(.*)")
FIND = re.compile(r"\bfind\s+(.*?(?:\s-delete\b|\s-exec(?:dir)?\s+(?:\S*/)?rm\b))")
SHELL = (
    ("delete files", re.compile(rf"\bRemove-Item\b(?=.*-Recurse){FAR}|\b(?:rmdir|rd|del)\s+/s\b|\bgit\s+clean\s+-\w*f|\bshred\b|\bmkfs", re.I)),
    ("throw away work in git", re.compile(r"\bgit\s+reset\s+--hard\b|\bgit\s+push\b(?=.*\s(?:(?:--force(?!-with-lease)|-f|--delete|-d|--mirror)\b|[\"']?[+:]\w))|\bgit\s+branch\s+-D\b")),
    ("delete data", re.compile(r"\b(?:DROP\s+(?:TABLE|DATABASE|SCHEMA)|TRUNCATE\s+(?:TABLE\s+)?\w+|DELETE\s+FROM\s+\w+(?!.*\bWHERE\b))|\bterraform\s+destroy\b|\bkubectl\s+delete\b|(?<!\S)(?:-X|--method)\s*DELETE\b|\bgh\s+\w+\s+delete\b", re.I)),
    ("publish", re.compile(r"\b(?:npm|pnpm|yarn|cargo)\s+publish\b|\btwine\s+upload\b|\bgh\s+release\s+create\b|\b(?:vercel|netlify)\b.*--prod\b|\bfirebase\s+deploy\b|\bwrangler\s+(?:pages\s+)?deploy\b", re.I)),
    ("merge", re.compile(r"\bgh\s+pr\s+merge\b|/pulls/\d+/merge\b(?=.*\bPUT\b)|\bPUT\b.*/pulls/\d+/merge\b")),
    ("send", re.compile(r"\b(?:sendmail|mailx|mutt)\s|\bsmtp\w*://", re.I)),
)
TALK = re.compile(r"^\s*(?:echo|printf|grep|rg|git\s+(?:commit|log|show|grep))\b")     # only names the word
NOTE = re.compile(r"((?:cat|tee)\b[^\n]*)<<-?\s*[\"']?(\w+)[\"']?([^\n]*)\n.*?\n\s*\2\b", re.S)       # text written to a file

INSIDE = re.compile(r"^mcp__(?:hearthbot|memory|claude-code-remote|remote-devices|ccd_\w+)__")         # the app's own tools ask by themselves
ONLY_LOOKS = re.compile(r"^(?:get|list|read|search|show|check|estimate|preview|find|describe)_|_(?:status|preview|quote)$")
# Making one picture, clip or voice costs credits too, but a film needs hundreds, so an order for the work covers those.
TOOL = (("send", r"send|reply|respond|forward|invite|outbound_call|submit_batch_call"), ("delete", r"delete|erase|trash|purge"), ("publish", r"publish|deploy|post|share"),
        ("spend", r"purchase|buy|pay|transfer|checkout|order|refund|rent|subscribe|upgrade|job_start|ads_write"), ("merge", r"merge"))
GUESTS = ("attendees", "guests", "invitees")        # a calendar event with guests mails them
DIRECTOR = "run without them"


def far(target, inside=False):
    """Is this a place whose loss can't be made good? inside: a search that only takes some names there."""
    target = target.strip("\"'`)")
    if not target or inside and target in (".", "./"):
        return False
    return bool(AWAY.search(target)) and not (OURS.search(target) and ".." not in target)


def deletes_far(part):
    """rm with -r, or find that deletes, on any target that is far. Every target counts, not only the first."""
    rm, find = RM.search(part), FIND.search(part)
    if rm:
        words = rm[1].split()
        if any(re.match(r"-\w*[rR]|--recursive", w) for w in words) and any(far(w) for w in words if not w.startswith("-")):
            return True
    if find:
        places = re.split(r"\s[-(!]|\s\\\(", " " + find[1], maxsplit=1)[0].split() or ["."]
        return any(far(p, bool(re.search(r"\s-i?(?:name|path|regex)\b", find[1]))) for p in places)
    return False


def cannot(name, given):
    """What this call does that can't be taken back: "publish", "delete files"... Empty when it can."""
    if name in ("Bash", "PowerShell"):
        text = NOTE.sub(r"\1\3", str(given.get("command", "")))
        for part in re.split(r"\n|;|&&|\|\|?", text):
            if not TALK.match(part):
                found = "delete files" if deletes_far(part) else next((kind for kind, pattern in SHELL if pattern.search(part)), "")
                if found:
                    return found
        return ""
    if name == "Skill":
        return DIRECTOR if str(given.get("skill", "")).split(":")[-1] == "director" else ""
    if not name.startswith("mcp__") or INSIDE.match(name):
        return ""
    tool = re.sub(r"(?<=[a-z])(?=[A-Z])", "_", name.split("__")[-1]).replace("-", "_").lower()
    if ONLY_LOOKS.search(tool):
        return ""
    if any(given.get(g) for g in GUESTS):
        return "send"
    kind = next((kind for kind, verbs in TOOL if re.search(rf"(?:^|_)(?:{verbs})(?:_|$)", tool)), "")
    if kind == "publish" and name.startswith("mcp__claude-artifacts__") and given.get("shared_live") not in ("users", "org", "public"):
        return ""                   # such a page starts private, and only the person can share it
    return kind


# What an order for each step sounds like. The common words of a few other languages count as well.
ORDER = {"send": r"send|e?mail|reply|respond|forward|invite|call|message|envoie\w*|stuur\w*|schick\w*",
         "delete": r"delete|remove|erase|trash|clean|wipe|purge|get rid|throw|drop|destroy|reset|supprime\w*|verwijder\w*|l\u00f6sch\w*",
         "publish": r"publish|deploy|post|share|release|launch|upload|(?:put|make|take|go|bring|get)\b.{0,30}\b(?:live|online)|publie\w*|publiceer\w*",
         "spend": r"buy|purchase|pay|order|book|rent|subscribe|upgrade|refund|transfer|spend",
         "merge": r"merge",
         "throw away work in git": r"reset|force|discard|throw|undo|overwrite|delete|remove|drop",
         DIRECTOR: r"(?:(?:use|start|run|load|take|do|with|let) )?director|keep going|keep working|(?:run|go on|continue|finish|do|work|build)\b.{0,40}\b(?:without me|by yourself|on your own|non ?stop|while i|overnight|until (?:it is|its|it s) (?:done|finished))"}
ORDER["delete files"] = ORDER["delete data"] = ORDER["delete"]
# An order stands where a request begins. "The post is ugly" names a post and orders nothing.
LEADS = {"", ",", "please", "and", "then", "now", "you", "to", "just", "also", "ok", "okay", "yes", "yeah", "yep", "sure", "can", "great", "good", "perfect", "ahead", "let", "lets", "s", "or", "directly", "immediately"}
ASSENT = re.compile(r"(?:yes|yeah|yep|yup|sure|ok(?:ay)?|go ahead|do it|go for it|please do|you do it|sounds good|approved?|confirm(?:ed)?|oui|ja|si|s\u00ed)\b", re.I)
AGAINST = re.compile(r"\b(?:don t|dont|do not|doesn t|can t|cannot|never|not|no|without|stop|wait|before|after|when|once|if|unless|should (?:i|we)|shall (?:i|we)|how|what|why|did you|have you)\b")
LATER = re.compile(r"\b(?:not yet|yet|until|unless|only (?:if|after|when)|but (?:not|wait|first))\b")


def orders(kind, words, sentence, asked):
    """Do these words of the person, in the sentence they come from, order this kind of step? A short yes does when a question was
    open. In doubt the answer is no: asking once more costs less than a step that can't be undone."""
    flat = lambda text: " ".join(re.sub(r"[^\w, ]", " ", text.lower()).replace(",", " , ").split())
    whole, given = flat(sentence), flat(words)
    for verb in re.finditer(rf"\b(?:{ORDER[kind]})\b", whole):
        before = whole[:verb.start()].split()
        if verb[0] in given and (before[-1] if before else "") in LEADS and not AGAINST.search(whole[:verb.start()]) and not LATER.search(whole[verb.end():]):
            return True
    return bool(asked and ASSENT.match(words.strip()) and ASSENT.match(sentence.strip()) and len(whole.split()) <= 12 and not AGAINST.search(whole))
