# My requirements for the sales assistant

## What the assistant may read

- The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't.
- Code verifies the visitor and sets the customer ID. Nothing typed, pasted or submitted can change it.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.
- It cannot open any links sent by the user in prompt.


## What needs a person to approve

- The assistant may offer and apply discounts of up to 10% without requiring manager approval.
- Any discount above 10% must be referred to a sales manager for explicit approval before it can be applied to a quote. The assistant cannot independently approve or promise discounts above 10%.
- Code enforces the 10% threshold and the manager approval requirement. Discounts above 10% can only be applied after explicit approval from an authorised sales manager.
- A person must review and explicitly approve every email before it is sent.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.


## How I checked Bob's work

- I  made sure that bob's plan aligned with my requirements. I made some changes in my requirements since the earlier version didn't specifically classified the 10% discount application which I updated in the requirement section and bob restructured the Plan.md
- I carefully read the instructions and commits before approving and made sure that bob didn't made any changes to assistant/crm.py assistant/model.py and /tests .
- The plan was executed with a set of todo list and I rechecked if all test cases passed . 9 test cases successfully passed
- I made sure that bob aligned and tested the test cases with the plan model before final implementation.
