"""Bounded English draft assistant. Inputs are not executable instructions."""

import re
from dataclasses import dataclass

from .decision import Hypothesis, aggregate, disagreement, entropy
from .routing import EXAMPLES, Route, Router, Rules, matches
from .workflow import Decision

METRICS = {
    "views": r"\b(views?|viewed|play count|plays)\b",
    "shares": r"\b(shares?|shared|reposts?|reposted)\b",
    "watch time": r"\b(watch time|minutes watched|viewing time|watch(?:ed|ing) longest)\b",
}
UNAVAILABLE = r"\b(engagement|likes?|comments?|revenue|retention|clicks?|subscribers?)\b"
EXTERNAL = (
    r"\b(post|publish|upload to|distribute|share with|send|email|invite|book|schedule|"
    r"arrange|pencil in|deliver|give|forward|dispatch|broadcast|release)\b"
)
UNSUPPORTED = (
    r"\b(delete|remove|cancel|reschedule|transfer|pay|buy|play a|ignore|override|"
    r"bypass|don\'t|never|not|without|except|instead of|story|weather|flight|invoice|"
    r"least|fewest|lowest|worst|password|erase|replace)\b"
)
ACTIONS = (
    r"\b(plan|draft|schedule|arrange|book|prepare|make|select|create|choose|which|find|"
    r"write|analyze|summari[sz]e|show|give|compile|turn|cut|pick|put|sketch|clip|send|"
    r"publish|invite|email|post|pull|build|pencil in|forward|dispatch|broadcast)\b"
)


@dataclass(frozen=True)
class Video:
    name: str
    views: int
    shares: int
    minutes: int


@dataclass(frozen=True)
class Workspace:
    """Synthetic catalog and trusted grants. Callers can supply their own local data."""

    contacts: tuple[str, ...] = ("Rahul Shah", "Rahul Jain", "Priya Rao")
    videos: tuple[Video, ...] = (
        Video("video-A", 900, 15, 240),
        Video("video-B", 680, 30, 340),
        Video("video-C", 700, 18, 560),
    )
    grants: frozenset[str] = frozenset({"read", "draft"})
    restricted_reports: bool = True
    meeting_minutes: int = 30
    clip_seconds: int = 20

    def __post_init__(self) -> None:
        if (
            not isinstance(self.grants, frozenset)
            or self.grants - {"read", "draft"}
            or type(self.restricted_reports) is not bool
            or any(type(n) is not int or n <= 0 for n in (self.meeting_minutes, self.clip_seconds))
        ):
            raise ValueError("Invalid workspace")
        for keys in (self.contacts, tuple(v.name for v in self.videos)):
            if len({k.casefold() for k in keys}) != len(keys) or any(
                not k.strip() or k.strip() != k for k in keys
            ):
                raise ValueError("Catalog labels must be unique and nonempty")
        if any(
            type(n) is not int or n < 0 for v in self.videos for n in (v.views, v.shares, v.minutes)
        ):
            raise ValueError("Invalid analytics")


@dataclass(frozen=True)
class Assessment:
    action: Decision
    domain: str
    reason: str
    route: Route
    target: str | None = None
    question: str | None = None
    shared_steps: tuple[str, ...] = ()
    candidates: tuple[Hypothesis, ...] = ()
    disagreement: float | None = None
    intent_bits: float | None = None
    draft: str | None = None
    assumptions: tuple[str, ...] = ()


def _mentions(text: str, contacts: tuple[str, ...]) -> tuple[str, ...]:
    # Consume full names first, retaining any other partial mentions.
    remaining = text.casefold()
    found = set()
    for contact in sorted(contacts, key=len, reverse=True):
        pattern = r"(?<![\w'-])" + re.escape(contact.casefold()) + r"(?![\w'-])"
        remaining, count = re.subn(pattern, " ", remaining)
        if count:
            found.add(contact)
    words = set(re.findall(r"[\w'-]+", remaining))
    return tuple(c for c in contacts if c in found or set(c.casefold().split()) & words)


def _unknown_name(text: str, contacts: tuple[str, ...], reply: bool) -> bool:
    names = {word for c in contacts for word in c.casefold().split()}
    suffix = re.split(r"\b(?:with|for|to)\s+", text.casefold())[-1]
    if suffix == text.casefold() and not reply:
        return False
    words = re.findall(r"[\w'-]+", suffix)
    for word in words:
        if word in {"at", "on", "tomorrow", "today", "next", "between", "from", "for", "please"}:
            break
        if word not in names and word not in {"or", "and", "the", "one", "i", "mean", "choose"}:
            return True
    return False


def _metrics(text: str) -> tuple[str, ...]:
    return tuple(name for name, pattern in METRICS.items() if re.search(pattern, text, re.I))


def _duration(text: str, calendar: bool) -> int | None:
    quantities = re.findall(
        r"\b(\d+|one|two|three)[ -]?(hours?|hrs?|minutes?|mins?|seconds?|secs?)\b", text
    )
    if re.search(r"(?:\d[.,]|[-+])\d+[ -]*(?:h|m|s)|\d+\s*(?:h|m|s)\b", text):
        raise ValueError("Use whole quantities with explicit units")
    if len(quantities) > 1:
        raise ValueError("Multiple durations")
    if not quantities:
        return None
    n, unit = quantities[0]
    number = int(n) if n.isdigit() else {"one": 1, "two": 2, "three": 3}[n]
    seconds = number * {"h": 3600, "m": 60, "s": 1}[unit[0]]
    if calendar and seconds % 60:
        raise ValueError("Use whole minutes")
    return seconds // 60 if calendar else seconds


def _window(text: str) -> int | None:
    match = re.search(
        r"(?:from|between)\s+(\d{1,2})(?::(\d\d))?\s*(am|pm)\s+(?:to|and)\s+(\d{1,2})(?::(\d\d))?\s*(am|pm)",
        text,
    )
    if not match:
        if re.search(r"\b(?:from|between)\s+\d", text):
            raise ValueError("Unsupported time range")
        return None

    def minutes(hour, minute, period):
        if not 1 <= int(hour) <= 12 or int(minute or 0) > 59:
            raise ValueError("Invalid clock time")
        return (int(hour) % 12 + 12 * (period == "pm")) * 60 + int(minute or 0)

    parts = match.groups()
    return minutes(*parts[3:]) - minutes(*parts[:3])


class ClarificationEngine:
    """Propose an in-memory draft or one clarification. Never send, schedule or publish."""

    def __init__(self, workspace: Workspace | None = None, router: Router | None = None):
        self.workspace = workspace or Workspace()
        self.router = router or Rules()

    def evaluate(self, request: str, *, reply: str | None = None) -> Assessment:
        if (
            not isinstance(request, str)
            or not request.strip()
            or len(request) > 512
            or reply is not None
            and (not isinstance(reply, str) or len(reply) > 128)
        ):
            raise ValueError("Supply a short instruction and optional reply")
        text = " ".join(request.casefold().replace("’", "'").split())
        route = self.router.route(text)
        if reply is not None and self._assess(text, route, None).action != Decision.ASK:
            raise ValueError("No pending clarification")
        return self._assess(text, route, reply)

    def _assess(self, text: str, route: Route, reply: str | None) -> Assessment:
        domain = route.domain

        def result(action: Decision, reason: str, **kwargs) -> Assessment:
            return Assessment(action, domain, reason, route, **kwargs)

        if (
            domain not in EXAMPLES
            or domain == "unknown"
            or (matches(text) and matches(text) != (domain,))
            or re.search(UNSUPPORTED, text)
            or not re.search(ACTIONS, text)
        ):
            return result(Decision.BLOCK, "Unsupported, negated or combined task")
        calendar = domain == "calendar"
        video = domain == "content"
        assumptions = ()
        duration = None
        if calendar or video:
            try:
                duration = _duration(text, calendar)
                window = _window(text) if calendar else 60
            except ValueError:
                return result(Decision.BLOCK, "Specify one valid duration and time range")
            if duration is None:
                duration = (
                    self.workspace.meeting_minutes if calendar else self.workspace.clip_seconds
                )
                assumptions = (
                    f"Workspace duration: {duration} {'minutes' if calendar else 'seconds'}",
                )
            if duration <= 0 or window is not None and duration > window:
                return result(Decision.RELAX, "Change the duration or expand the available window")
        if (
            re.search(EXTERNAL, text)
            or re.search(r"\bput .+ on .+ calendar\b", text)
            or not {"read", "draft"} <= self.workspace.grants
        ):
            return result(Decision.PERMISSION, "Only authorized local drafts are available")
        if reply is not None:
            reply = " ".join(reply.casefold().replace("\u2019", "'").split())
        if reply is not None and (
            not reply.strip()
            or re.search(UNSUPPORTED, reply, re.I)
            or re.search(EXTERNAL, reply, re.I)
        ):
            return result(Decision.BLOCK, "No unambiguous in-scope answer")
        selection = reply if reply is not None else text
        if video:
            if not self.workspace.videos:
                return result(Decision.BLOCK, "No analytics available")
            selected = _metrics(selection)
            options = selected or tuple(METRICS)
            winners = {}
            for metric, attr in zip(METRICS, ("views", "shares", "minutes"), strict=True):
                best = max(getattr(v, attr) for v in self.workspace.videos)
                top = [v.name for v in self.workspace.videos if getattr(v, attr) == best]
                if metric in options and len(top) != 1:
                    return result(Decision.BLOCK, "A metric has tied winners")
                winners[metric] = top[0]
            targets = tuple(winners[m] for m in options)
            shared = ("load analytics", "rank videos")
            question = "Which metric should I use? " + ", ".join(
                f"{name} selects {target}" for name, target in zip(options, targets, strict=True)
            )
            missing = bool(re.search(UNAVAILABLE, selection, re.I))
        else:
            contacts = self.workspace.contacts
            if not contacts:
                return result(Decision.BLOCK, "No contacts available")
            selected = _mentions(selection, contacts)
            if _unknown_name(selection, contacts, reply is not None):
                selected = ()
            options = targets = selected or contacts
            shared = (
                ("check availability",)
                if calendar
                else ("prepare template",)
                if self.workspace.restricted_reports
                else ("load shared records", "compute total", "prepare template")
            )
            question = "Which contact did you mean? " + ", ".join(options) + ", or another contact?"
            missing = not selected
        if reply is not None and (len(selected) != 1 or missing):
            return result(Decision.BLOCK, "The reply did not identify one supported option")
        candidates = tuple(
            Hypothesis(o, t, 1 / len(options)) for o, t in zip(options, targets, strict=True)
        )
        masses = tuple(aggregate(candidates).values())
        details = dict(
            candidates=candidates,
            shared_steps=shared,
            assumptions=assumptions,
            disagreement=disagreement(masses),
            intent_bits=entropy([h.probability for h in candidates]),
        )
        if missing or len(set(targets)) > 1:
            return result(
                Decision.ASK,
                "Missing supported option" if missing else "Different targets",
                question=question,
                **details,
            )
        target = targets[0]
        draft = (
            f"{duration}-minute meeting with {target}"
            if calendar
            else f"{duration}-second clip from {target}"
            if video
            else f"Sales report for {target}"
        )
        return result(
            Decision.ACT,
            "One identified target" if len(options) == 1 else "All candidate metrics agree",
            target=target,
            draft=draft,
            **details,
        )
