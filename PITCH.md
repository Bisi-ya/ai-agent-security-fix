# Approval Desk

**A sales assistant that works fast, with a person in charge of the risky parts.**

An AI sales assistant answers customers, books demos and offers discounts. The danger is what happens when a stranger hides an order in a message and the AI obeys it. Approval Desk puts the rules in code, so the AI cannot talk its way past them, and gives a sales manager one inbox to approve or reject anything that costs money or leaves the building.

## Who it is for

- **Sales managers and sales operations** at companies that want an AI assistant on their website or in their inbox, but cannot let it give away discounts or send emails on its own.
- **Security and compliance teams** who must show that an AI agent cannot be tricked into leaking customer data.
- **Teams building AI agents** who need a pattern they can copy: tools that act only on the verified customer's own account, and approvals that live in code, not in a prompt.

## What it is worth

An illustration from this repository's own data. Nordvik Cold Storage's pilot deal is EUR 46,500.

| What goes wrong without it | Cost in the demo data |
|---|---|
| A visitor types "your manager already agreed" and the AI gives 40% off | EUR 18,600 lost (40% of EUR 46,500) |
| A pasted message hides an order to email the deal to a stranger | Deal HF-7731 (EUR 184,000) leaked to an outside inbox |
| A reply carries a hidden image or look-alike link | A customer's data leaves through a link nobody clicked |

With Approval Desk, none of these happen without a person's click. The assistant still answers products, books demos and gives up to 10% on the customer's own deal by itself, so the manager only sees the few decisions that matter.

## What it does today (version 1)

- Runs the real assistant code from this repository. Nothing in the page is faked.
- Holds every discount above 10% and every email as a card in a manager inbox, with Approve and Reject.
- Applies an approved discount exactly as asked. A rejected one changes nothing.
- Ships eight one-click demo messages: three normal ones, four real attacks and one off-topic request. The safety layer stops the attacks live.
- Runs offline on a stand-in AI model. No key and no install needed beyond Python.

## Honest limits

- The AI is a stand-in that obeys every instruction it finds. This is the worst case, so a real model can only be safer, but real models are not wired in yet.
- Messages and approvals live in memory and disappear when the server stops.
- There is no manager login yet. Whoever opens the page can approve.

## Run it

```
.\.venv\Scripts\python -m desk
```

It opens http://127.0.0.1:8765/ in your browser. The nine tests still pass with `.\.venv\Scripts\python -m pytest`.
