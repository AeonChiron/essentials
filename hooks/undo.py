"""Which steps can't be taken back: sending, publishing, deleting for good, spending. Used by route.py.

It knows the common commands and the names connectors give their tools. It is a safety net under Claude's own judgement, not a full list.
"""
import json
import re

# A named folder inside the work is ordinary cleaning up. Everything here, a whole home, another place or the history isn't.
FAR = r"(?=.*\s[\"']?(?:/|~|\$|\.\./|\.{1,2}(?:/?[\"']?(?:\s|$)|/\.)|\*|[A-Za-z]:|\S*\.git\b))"
OURS = re.compile(r"^(?:/tmp/|/var/tmp/|\$\{?TMP)[^\s]|^(?:\S*/)?(?:node_modules|dist|build|out|coverage|target|\.cache|__pycache__|\.venv|venv)/?$")
AWAY = re.compile(r"^(?:/|~|\$|\*|[A-Za-z]:|\.{1,2}/?$|\./?[.*])|(?:^|/)\.\.(?:/|$)|(?:^|/)\.git(?:/|$)")
WHOLE = re.compile(r"^(?:~|\$\{?HOME\}?|/|\.\.|/[^/]+|/(?:home|Users)/[^/]+|[A-Za-z]:|[A-Za-z]:[\\/](?:Users[\\/][^\\/]+)?)[\\/]?$")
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


def deleted(part, home=False):
    """The far places that rm with -r, or a find that deletes, would take. Every target counts, not only the first.
    home: a cd before it went to a whole home or drive, where a plain name is no longer a folder inside the work."""
    rm, find = RM.search(part), FIND.search(part)
    if rm:
        words = rm[1].split()
        if any(re.match(r"-\w*[rR]|--recursive", w) for w in words):
            places = [w for w in words if not w.startswith("-")]
            if not places and re.search(r"\bxargs\b", part):
                return ["*"]                # whatever comes through the pipe
            return [w for w in places if far(w) or home and not OURS.search(w.strip("\"'"))]
    if find:
        places = re.split(r"\s[-(!]|\s\\\(", " " + find[1], maxsplit=1)[0].split() or ["."]
        some = bool(re.search(r"\s-i?(?:name|path|regex)\b", find[1]))
        return [p for p in places if far(p, some) or home and not some]
    return []


def shell(command):
    """[(kind, the part of the command that does it, the places it deletes)] for each part that can't be taken back."""
    out, home = [], False
    for part in re.split(r"\n|;|&&|\|\|?", NOTE.sub(r"\1\3", command)):
        went = re.match(r"^\s*[({]?\s*(?:cd|pushd|Set-Location)(?:\s+(?:--\s+)?[\"']?([^\"'\s]*))?", part)
        if went:
            home = bool(WHOLE.match(went[1] or "~"))
        if TALK.match(part):
            continue
        # "ls ~ | xargs rm" is one deletion, though the pipe cuts it in two
        places = deleted(part, home)
        kind = "delete files" if places else next((kind for kind, pattern in SHELL if pattern.search(part)), "")
        if kind:
            out.append((kind, part, places))
    return out


def cannot(name, given):
    """What this call does that can't be taken back: "publish", "delete files"... Empty when it can."""
    if name in ("Bash", "PowerShell"):
        return next((kind for kind, _, _ in shell(str(given.get("command", "")))), "")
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
         DIRECTOR: r"(?:use|start|run|load|do|with|let) director|director(?= please\b| ,|$| (?:finish|run|do|build|go|keep|work|continue|make|fix|take)\b)|keep going|keep working|"
                   r"(?:run|go on|continue|finish|do|work|build)\b.{0,40}\b(?:without me|by yourself|on your own|non ?stop|while i (?:sleep|eat|drive|go (?:out|to)|(?:m|am) (?:away|asleep|sleeping|out|gone|off|at|in|busy|not here))|overnight|until (?:it is|its|it s) (?:done|finished))"}
ORDER["delete files"] = ORDER["delete data"] = ORDER["delete"]
# An order stands where a request begins. "The post is ugly" names a post and orders nothing.
LEADS = {"", ",", "please", "and", "then", "now", "you", "to", "just", "also", "ok", "okay", "yes", "yeah", "yep", "sure", "can", "great", "good", "perfect", "ahead", "lets", "or", "directly", "immediately"}
ASSENT = re.compile(r"(?:yes|yeah|yep|yup|sure|ok(?:ay)?|go ahead|do it|go for it|please do|you do it|sounds good|approved?|confirm(?:ed)?|oui|ja|si|s\u00ed)\b", re.I)
FILLS = set("yes yeah yep yup sure ok okay go ahead for it do please you sounds good approve approved confirm confirmed oui ja si s\u00ed that this is s fine great perfect thanks thank now both all of course exactly right".split())
AGAINST = re.compile(r"\b(?:don t|dont|do not|doesn t|can t|cannot|never|not|no|without|stop|wait|before|after|when|once|if|unless|should (?:i|we)|shall (?:i|we)|how|what|why|did you|have you)\b")
LATER = re.compile(r"\b(?:not yet|yet|until|unless|only (?:if|after|when)|but (?:not|wait|first))\b")
# Said after an order, this takes it back. Wide on purpose: asking once more costs less than a step that can't be undone.
BACK = re.compile(r"\b(?:don t(?! stop)|dont(?! stop)|do not(?! stop)|(?<!non )(?<!don t )(?<!dont )(?<!do not )stop|wait|hold (?:on|off)|never ?mind|cancel|not (?:yet|now)|(?:forget|leave|scrap|undo) (?:it|that|this)|changed my mind|on second thoughts?|not anymore|rather not|nah|nope|skip (?:it|that)"
                  r"|(?:take|took) (?:it|that) back)\b|^(?:\w+ ){0,2}no(?:$| ,| (?:stop|wait|don t|dont|not)\b)|\bno$")
# What a merge on GitHub is called. "Merge the two columns" is another job.
MERGED = re.compile(r"\bmerge(?: (?:it|this|that|them|now|please|already))*(?=$| ,| and\b| then\b)|\b(?:pr|prs|pull requests?|branch|release|version|main|master|github|\d+ \d+(?: \d+)?)\b")
# How the app writes down a press on a button: the words on it, and what was asked.
TAP = re.compile(r'\s*Chose "(.+?)" on the decision card asking "(.+?)"(?:\s*Beside it, the card said: "(.+)")?\s*', re.S)
# "merge 1.9.1 (PR 3) and 1.9.2": the versions or pull requests that stand together right behind the word.
PULL = r"(?:prs?|pull requests?)\s*#?|#"
ITEM = rf"(?:(?:{PULL})\s*(\d+)|v?(\d+(?:\.\d+)+)(?:\s*\(?(?:{PULL})\s*(\d+)\)?)?)"
FIRST = re.compile(rf"\bmerg(?:e|es|ing)\s+(?:[^\W\d]+:?\s+){{0,3}}?(?={ITEM})", re.I)
NEXT = re.compile(rf"\s*(?:,\s*and\b|,\s*then\b|,|&|\band then\b|\band\b|\bthen\b)\s*(?:(?:essentials|version)\s+)?(?:{ITEM}|(\d+)\b(?!\.\d))", re.I)
CALLED = re.compile(r"/pulls?/(\d+)|\bpr\s+merge\s+(?:-\S+\s+)*[\"']?#?(\d+)|(?:pull_?number|pr_?number|pr|number)[\"']?\s*:\s*[\"']?(\d+)", re.I)


PEOPLE = re.compile(r"^(?:to|cc|bcc|recipients?|channel|user|email|emails|attendees|guests|invitees|phone|number|contact|thread)(?:_?\w*)$", re.I)
EMPTY = set("the and for with that this from your you our all http https www com org net html true false none main origin head git api put post delete remove force bash sudo users home".split())


def tokens(text):
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", str(text))
    return {w for w in re.split(r"[\W_]+", text.lower()) if len(w) >= 3 or len(w) == 2 and w.isdigit()} - EMPTY


def values(given, people=False):
    """The short values of a call, each on its own: names, addresses, titles. A long text isn't a name for anything."""
    out = []
    def walk(value, takes):
        if isinstance(value, dict):
            for k, v in value.items():
                walk(v, not people or takes and people == "in" or bool(PEOPLE.match(str(k))))
        elif isinstance(value, (list, tuple)):
            for v in value:
                walk(v, takes)
        elif takes and isinstance(value, (str, int)) and not isinstance(value, bool) and len(str(value)) <= 120:
            out.extend(p for p in (re.split(r"[,;]", value) if people and isinstance(value, str) else [str(value)]) if p.strip())
    walk(given, False)
    return out


def named(kind, name, given):
    """What the person has to name for this call: a list of word sets, one word from each. None when nothing in it can be named.
    Everyone who gets a message and every folder that goes has to be named, not only one of them."""
    if kind == "merge":
        groups = [set(pulls(given) or re.findall(r"\d+", str(given)))]            # the number of the pull request, held against one they name
    elif name in ("Bash", "PowerShell"):
        groups = []
        for found, part, places in shell(str(given.get("command", ""))):
            verbs = re.compile(rf"^(?:{ORDER.get(found, '')})$")
            groups += [tokens(p.strip("\"'").rstrip("/\\").replace("\\", "/").rsplit("/", 1)[-1]) for p in places] or [{t for t in tokens(part) if not verbs.match(t)}]
    elif kind == "send":
        groups = [tokens(v.split("@")[0]) for v in values(given, people=True)]
    else:
        groups = [set().union(*map(tokens, values(given)))]
        if kind == "publish":           # publish_website: "the website" names it
            groups[0] |= {t for t in tokens(name.split("__")[-1]) if not re.match(rf"^(?:{ORDER[kind]}|files?|version)$", t)}
    return groups if groups and all(groups) else None


def pulls(given):
    """The numbers of the pull requests that this call merges."""
    text = str(given["command"]) if "command" in given else json.dumps(given, default=str)
    return sorted({next(filter(None, m)) for m in CALLED.findall(text)})


def merges(text):
    """The merges these words name, one by one: {the version or the number: the number of the pull request, where it is said}."""
    start, out = FIRST.search(text or ""), {}
    if not start:
        return out
    found, first = re.compile(ITEM, re.I).match(text, start.end()), True
    while found:
        bare = None if first else found[4]
        if bare and not all(out.values()):
            break                                   # "1.9.1 and 2 pages": a bare number only goes on after pull requests
        number = found[1] or found[3] or bare or ""
        out[found[2] or number] = number
        found, first = NEXT.match(text, found.end()), False
    return out


def meant(sentence, tap):
    """The merges a yes covers. Of a button: what its own words name, or its question; what the card said beside it can only narrow that."""
    if not tap:
        return merges(sentence)
    own, beside = merges(tap[1]) or merges(tap[2]), merges(tap[3])
    return {k: v or beside[k] for k, v in own.items() if k in beside} if own and beside else own or beside


def orders(kind, words, sentence, groups):
    """Do these words of the person, in the sentence they come from, order this step? They have to ask for this kind of step, and
    name what it is done to (`named`). In doubt the answer is no: asking once more costs less than a step that can't be undone."""
    whole, given = flat(sentence), flat(words)
    if kind not in ("merge", DIRECTOR) and not (groups and all(g & (set(whole.split()) - {","}) for g in groups)):
        return False
    if kind == "merge":
        number = set(re.findall(r"\b(?:pr|pull request) (\d+)", whole)) | set(filter(None, merges(sentence).values()))
        if not MERGED.search(whole) or number and groups and not number & groups[0]:
            return False
    for verb in re.finditer(rf"\b(?:{ORDER[kind]})\b", whole):
        before, after = whole[:verb.start()].split(), whole[verb.end():]
        if kind == "delete files":          # "remove the border in the documents page" doesn't remove the documents
            thing = set(re.split(r"\b(?:in|on|from|inside|within|of|at)\b", after)[0].split())
            if not all(g & thing for g in groups):
                continue
        if (verb[0] in given and (before[-1] if before else "") in LEADS and not AGAINST.search(whole[:verb.start()])
                and not LATER.search(after.replace(" until ", " ") if kind == DIRECTOR else after) and not BACK.search(after)):
            return True
    return False


def agrees(kind, sentence, asked=""):
    """Is this a plain yes to what was just asked, and nothing else? "Yes, blue is good" answers another question.
    asked: the question beside a button, which has to be about this kind of step."""
    if asked and not re.search(rf"\b(?:{ORDER[kind]})\b", flat(asked)):
        return False
    whole = flat(sentence)
    rest = set(re.sub(rf"\b(?:{ORDER[kind]})\b", " ", whole).replace(",", " ").split()) - FILLS
    return bool(ASSENT.match(whole)) and not rest and not AGAINST.search(whole)


def taken_back(sentences):
    """Did they take an order back in what they wrote after it?"""
    return any(BACK.search(flat(s)) for s in sentences)


def flat(text):
    return " ".join(re.sub(r"[^\w, ]", " ", re.sub(r"\blet['\u2019]?s\b", "lets", text.lower())).replace(",", " , ").split())
