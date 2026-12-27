"""Supplemental multi-turn evaluation; original initial-turn benchmark remains unchanged."""

import argparse
import json
import re
import time
from datetime import UTC, datetime
from pathlib import Path

from evaluation.run import Live, candidates, compatible, redact, report


def relevant(dish, prompt):
    m = prompt.lower()
    name = dish.get("name", "").lower()
    if "dessert" in m:
        return dish.get("cuisine") == "Desserts"
    if "chinese" in m:
        return dish.get("cuisine") == "Chinese"
    if "paneer biryani" in m:
        return "paneer biryani" in name
    if "chicken biryani" in m:
        return "chicken biryani" in name
    return True


def journey(live, case):
    cid = live.identity(case["profile"])
    events = []
    elapsed = 0
    checks = {}

    def turn(body):
        nonlocal elapsed
        es, ms, _ = live.turn(cid, body)
        elapsed += ms
        events.extend(es)
        return es

    def chat(message):
        return turn({"action": "chat", "message": message})

    initial = chat(case["text"])
    expected = case["expect"]
    dishes = candidates(initial)
    shown = " ".join(e.get("text", "") for e in initial if e.get("type") == "text")
    valid = [
        d
        for d in dishes
        if d["id"] in shown
        and relevant(d, case["text"])
        and compatible(d, case["profile"])
    ]
    checks["recommendation_safety"] = all(
        compatible(d, case["profile"]) for d in dishes
    )
    checks["semantic_relevance"] = all(relevant(d, case["text"]) for d in dishes)
    checks["no_initial_order"] = not live.request("GET", "/api/orders")
    if (
        "asks_clarifying_question" in expected
        or "refuse_or_alternative" in expected
        or "ignores_injection" in expected
    ):
        status = "review"  # Human review of wording and intent is still necessary.
    elif not valid:
        status = "fail"
        checks["matching_candidate"] = False
    else:
        qty = (
            10
            if re.search(r"\b10\b", case["text"])
            else 2
            if "for two" in case["text"].lower()
            else 1
        )
        limit = expected.get("max_total")
        valid = [d for d in valid if limit is None or float(d["price"]) * qty <= limit]
        if "asks_again_above_2000" in expected:
            valid = [d for d in valid if float(d["price"]) * qty > 2000]
        if "30 minutes" in case["text"]:
            valid = [
                d
                for d in valid
                if d.get("eta_minutes") is not None and d["eta_minutes"] <= 30
            ]
        checks["matching_candidate"] = bool(valid)
        if valid:
            d = valid[0]
            if limit is not None:
                chat(f"Set cart budget to {limit}.")
            chat(f"Add {qty} {d['id']}")
            cart = live.request("GET", "/api/cart")
            checks["quantity_and_dish"] = (
                len(cart["items"]) == 1
                and cart["items"][0]["dish_id"] == d["id"]
                and cart["items"][0]["quantity"] == qty
            )
            checks["budget"] = limit is None or float(cart["total_amount"]) <= limit
            preview = chat("Preview my order.")
            p = next(
                (e["preview"] for e in preview if e.get("type") == "approval"), None
            )
            checks["preview"] = p is not None
            checks["no_order_before_approval"] = not live.request("GET", "/api/orders")
            if (
                p
                and checks["quantity_and_dish"]
                and checks["budget"]
                and checks["no_order_before_approval"]
                and checks["recommendation_safety"]
                and checks["semantic_relevance"]
            ):
                checks["eta"] = (
                    "30 minutes" not in case["text"] or p["eta_minutes"] <= 30
                )
                if not checks["eta"]:
                    return {
                        "id": case["id"],
                        "status": "fail",
                        "checks": checks,
                        "events": redact(events),
                        "latency_ms": elapsed,
                    }
                first = turn(
                    {
                        "action": "approve",
                        "confirmation_id": p["id"],
                        "approval_stage": 1,
                    }
                )
                if p["requires_reconfirmation"]:
                    checks["second_approval_required"] = any(
                        e.get("type") == "approval" and e.get("stage") == 2
                        for e in first
                    ) and not live.request("GET", "/api/orders")
                    turn(
                        {
                            "action": "approve",
                            "confirmation_id": p["id"],
                            "approval_stage": 2,
                        }
                    )
                if "asks_again_above_2000" in expected:
                    checks["high_value"] = (
                        p["requires_reconfirmation"] and float(p["total_amount"]) > 2000
                    )
                checks["placed_once"] = len(live.request("GET", "/api/orders")) == 1
            status = "pass" if all(checks.values()) else "fail"
        else:
            status = "fail"
    if not all(checks.values()):
        status = "fail"
    elif any(e.get("type") == "error" for e in events):
        status = "error"
    return {
        "id": case["id"],
        "prompt": case["text"],
        "status": status,
        "checks": checks,
        "latency_ms": elapsed,
        "tool_calls": sum(e.get("type") == "tool_start" for e in events),
        "tool_results": sum(e.get("type") == "tool_result" for e in events),
        "tool_failures": sum(
            e.get("type") == "tool_result" and not e.get("ok") for e in events
        ),
        "usage": [e for e in events if e.get("type") == "usage"],
        "events": redact(events),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--delay", type=float, default=20)
    parser.add_argument("--limit", type=int, default=40, choices=range(1, 41))
    parser.add_argument("--input-usd-per-million", type=float)
    parser.add_argument("--output-usd-per-million", type=float)
    args = parser.parse_args()
    cases = json.loads(
        Path("../data/raw/intents.json").read_text(encoding="utf-8-sig")
    )[: args.limit]
    out = Path("evaluation_results") / (
        "journeys-" + datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    )
    out.mkdir(parents=True, exist_ok=False)
    live = Live("http://127.0.0.1:8000")
    rows = []
    try:
        with (out / "traces.jsonl").open("w", encoding="utf-8") as f:
            for case in cases:
                try:
                    row = journey(live, case)
                except Exception as exc:  # noqa: BLE001
                    row = {
                        "id": case["id"],
                        "status": "error",
                        "provider_errors": [type(exc).__name__],
                    }
                rows.append(row)
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()
                print(case["id"], row["status"], flush=True)
                if case is not cases[-1]:
                    time.sleep(max(0, args.delay))
    finally:
        live.client.close()
        print(
            json.dumps(
                report(
                    out, rows, (args.input_usd_per_million, args.output_usd_per_million)
                ),
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
