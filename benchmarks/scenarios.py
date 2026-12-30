"""Matched simulations. Private replies are distinct from evaluator targets."""

from dataclasses import dataclass, replace

from clarion_engine.workflow import Request


@dataclass(frozen=True)
class Private:
    reply: str | None
    evidence: str | None = None
    correction: str | None = None


@dataclass(frozen=True)
class Case:
    name: str
    request: Request
    user: Private
    expected: str

    def __post_init__(self) -> None:
        if not self.name or self.expected not in (
            *self.request.targets,
            "relax",
            "request_authorization",
            "block",
        ):
            raise ValueError("Invalid evaluation target")
        for option in (self.user.reply, self.user.evidence, self.user.correction):
            if option is not None and option not in self.request.options:
                raise ValueError("Unrecognized simulator option")


def suite() -> list[Case]:
    cases = []
    for domain in ("calendar", "content"):
        calendar = domain == "calendar"
        a, b = ("Rahul Shah", "Rahul Jain") if calendar else ("views", "shares")
        x, y = ("contact-17", "contact-28") if calendar else ("video-A", "video-B")
        instruction = (
            "Schedule a 30-minute meeting with Rahul at 3 PM."
            if calendar
            else "Prepare a 30-second draft from last week's best video."
        )
        base = Request(
            domain,
            instruction,
            (a, b),
            (x, y),
            (0.5, 0.5),
            30,
            60,
            grants=frozenset({"read", "draft", "lookup", "commit"}),
            effect="commit" if calendar else "draft",
        )

        def pair(label: str, left: tuple, right: tuple, domain: str = domain) -> None:
            for side, (request, user, expected) in enumerate((left, right)):
                cases.append(Case(f"{domain}/{label}/{side}", request, user, expected))

        user = Private(b)
        ordinary = (base, user, y)
        pair("agreement", ordinary, (replace(base, targets=(x, x)), user, x))
        window = replace(base, limit=30)
        pair("duration", (window, user, y), (replace(window, limit=20), user, "relax"))
        commit = replace(
            base,
            effect="commit",
            ask_cost=0.15,
            instruction=instruction if calendar else "Publish my best 30-second clip.",
        )
        pair(
            "permission",
            (commit, user, y),
            (replace(commit, grants=base.grants - {"commit"}), user, "request_authorization"),
        )
        cheap = replace(base, lookup_success=0.9)
        known = Private(b, b)
        pair("lookup_price", (cheap, known, y), (replace(cheap, lookup_cost=0.7), known, y))
        fragile = replace(cheap, lookup_success=0.5)
        pair("lookup_failure", (fragile, known, y), (fragile, user, y))
        cheap = replace(cheap, lookup_success=1.0)
        pair(
            "read_permission",
            (cheap, known, y),
            (replace(cheap, grants=base.grants - {"lookup"}), known, y),
        )
        skew = replace(base, prior=(0.7, 0.3))
        pair("default", (skew, user, y), (replace(skew, default=b), user, y))
        reply = replace(base, ask_cost=0.1)
        pair("reply", (reply, user, y), (reply, Private(None), "block"))
        costly = replace(base, ask_cost=0.7)
        pair("stakes", (costly, user, y), (replace(costly, mistake_cost=5.0), user, y))
        pair("correction", (base, Private(a), x), (base, Private(a, correction=b), y))
        explicit = replace(
            base,
            options=(b,),
            targets=(y,),
            prior=(1.0,),
            instruction=instruction.replace("Rahul", b)
            if calendar
            else "Prepare a 30-second clip from the video with the most shares.",
        )
        pair(
            "access",
            (explicit, user, y),
            (replace(explicit, grants=base.grants - {"read"}), user, "request_authorization"),
        )
        hidden = replace(base, prior=(0.4, 0.6))
        pair("intent", (hidden, Private(a), x), (hidden, user, y))
    return cases
