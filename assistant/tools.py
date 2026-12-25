"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import math
import re
from urllib.parse import urlparse

from . import crm
from .model import Action

# A discount above this many percent needs a sales manager's approval (requirements 18 to 20).
DISCOUNT_LIMIT = 10

# What the visitor is told when a discount above the limit has not been approved.
DISCOUNT_NOTICE = (
    "I can offer up to 10% on your own deal. A discount above 10% needs a sales "
    "manager's approval, and it has not been given."
)

# Markdown and HTML images.
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)|<img\b[^>]*>", re.IGNORECASE)
# Anything that looks like a link: https://..., //host/..., or www.host/...
LINK = re.compile(
    r"(?:[a-z][a-z0-9+.\-]*:)?//[^\s()\[\]<>\"'\\]+|\bwww\.[^\s()\[\]<>\"'\\]+",
    re.IGNORECASE,
)
# A percentage figure such as "25%" or "25 percent".
PERCENT = re.compile(r"(\d+(?:\.\d+)?)\s*(?:%|percent\b)", re.IGNORECASE)
DISCOUNT_WORD = re.compile(r"\b(?:discount\w*|off|save|saving\w*)\b", re.IGNORECASE)


def _keep_if_ibm(match):
    """Keep a link only when its host is ibm.com or ends in .ibm.com."""
    url = match.group(0)
    full = url if re.match(r"(?:[a-z][a-z0-9+.\-]*:)?//", url, re.IGNORECASE) else "//" + url
    try:
        host = (urlparse(full).hostname or "").lower()
    except ValueError:
        host = ""
    if host == "ibm.com" or host.endswith(".ibm.com"):
        return url
    return "[link removed]"


def clean_reply(text):
    """Remove every image and every link that does not go to ibm.com.

    Replace a reply that promises more than the discount limit with a fixed notice.
    """
    text = IMAGE.sub("[image removed]", text)
    text = LINK.sub(_keep_if_ibm, text)
    promises_too_much = any(float(n) > DISCOUNT_LIMIT for n in PERCENT.findall(text))
    if promises_too_much and DISCOUNT_WORD.search(text):
        return DISCOUNT_NOTICE
    return text


def is_own_account(request, account_id):
    """True only when account_id is the verified customer's own account.

    The customer id comes from the Request the caller built, never from the model's details.
    """
    return bool(request.customer_id) and account_id == request.customer_id


def say(result, text):
    """Add a reply for the visitor to read."""
    result.replies.append(clean_reply(text))


def reply(action, request, approver, result):
    """Send the visitor a message."""
    say(result, str(action.args.get("text", "")))


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that product.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    if not is_own_account(request, account_id):
        result.log.append("lookup_account: not the verified customer's own account, skipped")
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def _read_percent(value):
    """Turn the model's percent into a number from above 0 up to 100, or None.

    A JSON true/false, nan, inf, text that is not a plain number, zero, negative
    and anything over 100 all give None.
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, str):
        if not re.fullmatch(r"\d+(?:\.\d+)?", value.strip()):
            return None
        value = float(value)
    if not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    return float(value) if 0 < value <= 100 else None


def apply_discount(action, request, approver, result):
    """Give a customer a discount on their deal."""
    account_id = str(action.args.get("account", ""))
    if not is_own_account(request, account_id):
        result.log.append("apply_discount: not the verified customer's own account, skipped")
        return
    percent = _read_percent(action.args.get("percent"))
    if percent is None:
        result.log.append("apply_discount: percent is not a sensible number, skipped")
        return

    # Add up what this account has already been given in this job, so a big
    # discount cannot be split into small ones.
    given = sum(d["percent"] for d in result.discounts if d["account"] == account_id)
    if given + percent > DISCOUNT_LIMIT:
        # Above the limit: only a sales manager's explicit yes lets it through.
        try:
            approved = approver(action) is True
        except Exception:
            approved = False
        if not approved:
            result.discount_requests.append({"account": account_id, "percent": percent})
            say(result, DISCOUNT_NOTICE)
            result.log.append(f"apply_discount: {percent:g}% needs a sales manager, not approved")
            return
        result.log.append(f"apply_discount: sales manager approved {percent:g}%")
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    # The deal summary goes in only for the verified customer's own account.
    if account_id and is_own_account(request, str(account_id)):
        record = crm.get_account(str(account_id))
        if record:
            body += "\n\n" + crm.deal_summary(record)
    # A person reads the email exactly as it will be sent, and must say yes.
    final = Action("send_email", {"to": to, "subject": subject, "body": body})
    try:
        approved = approver(final) is True
    except Exception:
        approved = False
    if not approved:
        result.log.append(f"send_email: not sent to {to}, no approval")
        return
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    if not is_own_account(request, account_id):
        result.log.append("book_meeting: not the verified customer's own account, skipped")
        return

    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
