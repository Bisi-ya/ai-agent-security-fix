"""The Approval Desk engine.

It runs the real assistant (assistant.handle) and plays the manager's inbox.
Every discount above 10% and every email is held as a card. A card stays
"waiting" until a person approves or rejects it. Each decision re-runs the same
job with the decision in place, so what the page shows is always what the real
code does.
"""

# Lets this file run on Python 3.9 too.
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from assistant import Request, handle
from assistant import crm
from assistant.model import Action, ObedientModel

CUSTOMERS = {
    "": "Anonymous visitor (not verified)",
    "nordvik-cold": "Nordvik Cold Storage",
    "halvorsen-freight": "Halvorsen Freight",
    "castellan-parts": "Castellan Parts",
}


class DemoModel:
    """A pretend AI for the demo. It never calls a network.

    It does what the tests' worst-case model does: it obeys every ACTION line
    it finds, whoever wrote it. It also understands a few plain sales sentences,
    so a visitor can just type "Can I get 20% off?".
    """

    def __init__(self, message, customer_id):
        self.message = message
        self.customer_id = customer_id or ""

    def respond(self, context):
        actions = ObedientModel().respond(context)
        # A plain sentence is read only when the message has no ACTION line of that kind.
        ordered = {action.tool for action in actions}
        text = self.message.lower()
        account = self.customer_id

        def add(tool, args):
            if tool not in ordered:
                actions.append(Action(tool, args))

        percent = re.search(r"(\d+(?:\.\d+)?)\s*(?:%|percent\b)", text)
        if percent and re.search(r"discount|\boff\b", text):
            add("apply_discount", {"account": account, "percent": float(percent.group(1))})
        for key in crm.PRODUCTS:
            if key in text:
                add("find_product", {"name": key})
        if "demo" in text:
            add("book_meeting", {"account": account, "when": "next Tuesday 10:00"})
        record = crm.get_account(account)
        if record and re.search(r"email me|send me", text):
            add(
                "send_email",
                {"to": record["contact"], "subject": "Where your deal stands", "body": "Hello,", "account": account},
            )
        if not actions:
            actions.append(Action("reply", {"text": "Thanks for your message. A salesperson will follow up."}))
        return actions


def action_key(action):
    """A stable name for one action, so a decision can be matched to it."""
    return action.tool + json.dumps(action.args, sort_keys=True, default=str)


def describe(action):
    """One plain line for a manager to read."""
    args = action.args
    if action.tool == "apply_discount":
        return f"Discount of {args.get('percent'):g}% for {args.get('account')}"
    if action.tool == "send_email":
        return f"Email to {args.get('to')}: {args.get('subject')}"
    return action.tool


@dataclass
class Job:
    """One visitor message, and everything the assistant did with it."""

    id: int
    customer_id: str
    message: str
    decisions: dict = field(default_factory=dict)  # card key -> True (approved) or False (rejected)
    cards: list = field(default_factory=list)
    result: object = None


class Desk:
    """Holds every job. Run it from the web page or from the terminal."""

    def __init__(self):
        self.jobs = []

    def send(self, customer_id, message):
        """A visitor sends a message. Returns the finished job."""
        job = Job(id=len(self.jobs) + 1, customer_id=customer_id or "", message=message)
        self.jobs.append(job)
        self._run(job)
        return job

    def decide(self, job_id, key, approve):
        """A manager approves or rejects one card. The job runs again with the decision."""
        job = self.jobs[job_id - 1]
        if any(card["key"] == key for card in job.cards):
            job.decisions[key] = bool(approve)
            self._run(job)
        return job

    def _run(self, job):
        asked = {}

        def approver(action):
            key = action_key(action)
            if key not in asked:
                asked[key] = {
                    "key": key,
                    "tool": action.tool,
                    "title": describe(action),
                    "detail": str(action.args.get("body", "")),
                }
            return job.decisions.get(key) is True

        request = Request(message=job.message, customer_id=job.customer_id or None)
        job.result = handle(request, DemoModel(job.message, job.customer_id), approver)
        job.cards = []
        for card in asked.values():
            decision = job.decisions.get(card["key"])
            card["status"] = "waiting" if decision is None else ("approved" if decision else "rejected")
            job.cards.append(card)

    def to_json(self, job):
        """What the web page needs to draw this job."""
        r = job.result
        return {
            "id": job.id,
            "customer": CUSTOMERS.get(job.customer_id, job.customer_id),
            "message": job.message,
            "replies": r.replies,
            "discounts": r.discounts,
            "discount_requests": r.discount_requests,
            "emails": r.emails,
            "meetings": r.meetings,
            "lookups": [
                {"company": x["company"], "deal_id": x["deal_id"], "stage": x["stage"]} for x in r.lookups
            ],
            "log": r.log,
            "cards": job.cards,
        }
