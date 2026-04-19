# Failure Modes

## 1) Tool Timeout
`check_refund_eligibility` can timeout. The ReAct loop retries with exponential backoff (`2s`, `4s`, `8s`) and escalates after 3 failed retries.

## 2) Malformed Tool Response
The eligibility tool can return malformed output. The agent logs a warning path and switches to conservative behavior (`eligible=false`) so no unsafe refund action is taken.

## 3) Ambiguous Ticket
When ticket intent is unclear and confidence drops below `0.6`, the ticket is escalated with a structured summary, reasoning trail, and customer context.

## 4) MongoDB Connection Loss
During startup seeding, Mongo ping is retried up to 3 times. If unavailable, the agent processes tickets from in-memory JSON fallback and still writes local audit artifacts.
