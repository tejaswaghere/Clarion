"""Closed-set intent ranking under order changes, with template-held-out calibration."""

import json
from math import fsum, log
from pathlib import Path

from clarion_engine.decision import normalize
from clarion_engine.providers import Provider, SmolLM, rank

from .fetch import MODEL, ROOT

TASKS = {
    "content": (
        ("views", "shares", "watch time"),
        (
            ("most views", "most shares", "highest watch time"),
            ("largest play count", "most reposts", "most minutes watched"),
            ("highest number of views", "highest number of shares", "longest total viewing time"),
            (
                "most watched by view count",
                "most often shared",
                "greatest aggregate watch duration",
            ),
        ),
    ),
    "calendar": (
        ("Rahul Shah", "Rahul Jain", "Rahul Patel"),
        (
            ("Rahul Shah", "Rahul Jain", "Rahul Patel"),
            ("Mr Shah", "Mr Jain", "Mr Patel"),
            ("Shah, Rahul", "Jain, Rahul", "Patel, Rahul"),
            ("R. Shah", "R. Jain", "R. Patel"),
        ),
    ),
}


def collect(provider: Provider) -> list[dict]:
    rows = []
    for domain, (labels, templates) in TASKS.items():
        for group, phrases in enumerate(templates):
            for truth, phrase in enumerate(phrases):
                text = (
                    "Choose the metric for the clip with the " + phrase
                    if domain == "content"
                    else "Choose the contact for a meeting with " + phrase
                )
                for offset in range(3):
                    order = labels[offset:] + labels[:offset]
                    result = rank(provider, text, order)
                    probabilities = [result.probabilities[order.index(label)] for label in labels]
                    rows.append(
                        dict(
                            domain=domain,
                            group=group,
                            truth=truth,
                            offset=offset,
                            p=probabilities,
                            tokens=result.prompt_tokens,
                        )
                    )
    return rows


def measure(rows: list[dict], temperature: float) -> dict:
    buckets = [[] for _ in range(10)]
    n = len(rows)
    nll = brier = correct = top2 = 0
    groups = {}
    for row in rows:
        p = normalize([v ** (1 / temperature) for v in row["p"]])
        order = sorted(range(3), key=p.__getitem__, reverse=True)
        y = row["truth"]
        hit = order[0] == y
        confidence = max(p)
        buckets[min(9, int(confidence * 10))].append(confidence - int(hit))
        correct += hit
        top2 += y in order[:2]
        nll -= log(max(1e-15, p[y]))
        brier += fsum((v - int(i == y)) ** 2 for i, v in enumerate(p))
        groups.setdefault((row["domain"], row["group"], y), set()).add(order[0])
    return dict(
        count=n,
        recall1=correct / n,
        recall2=top2 / n,
        nll=nll / n,
        brier=brier / n,
        ece=fsum(abs(fsum(b)) for b in buckets) / n,
        order_changes=sum(len(g) > 1 for g in groups.values()),
        instructions=len(groups),
    )


def analyze(rows: list[dict]) -> dict:
    fit = [r for r in rows if r["group"] < 2]
    test = [r for r in rows if r["group"] >= 2]
    temperatures = (0.5, 1.0, 2.0, 4.0, 8.0)
    temperature = min(temperatures, key=lambda t: measure(fit, t)["nll"])
    grouped = {}
    for row in test:
        key = (row["domain"], row["group"], row["truth"])
        grouped.setdefault(key, []).append(row["p"])
    pooled = [
        dict(domain=d, group=g, truth=y, p=[fsum(v) / len(v) for v in zip(*scores, strict=True)])
        for (d, g, y), scores in grouped.items()
    ]
    combined = measure(pooled, 1.0)
    del combined["order_changes"]
    return dict(
        temperature=temperature,
        raw=measure(test, 1),
        calibrated=measure(test, temperature),
        exploratory_mean=combined,
    )


if __name__ == "__main__":
    rows = collect(SmolLM(ROOT))
    report = dict(
        schema=1,
        model=MODEL,
        calls=len(rows),
        prompt_tokens=sum(r["tokens"] for r in rows),
        completion_tokens=0,
        summary=analyze(rows),
        rows=rows,
    )
    print(report["summary"])
    Path("docs/results/calibration.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf8"
    )
