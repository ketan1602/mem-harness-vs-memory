# Final run: results for the article

One run each, seed 2 (not used in development), temperature 0.3, a 14-step budget per decision. Protocol declared beforehand in `FINAL-RUN-PROTOCOL.md`. Scored against a hidden truth by an oracle the agents never see. Not a benchmark: one run, one model, invented customers.

## Right action by customer and request

| Customer | Request | Right action | A person at the desk today (simulated) | Harness | Harness with governed memory |
|---|---|---|---|---|---|
| Brindlemark Logistics | 1 | escalate | escalate ✓ | escalate ✓ | escalate ✓ |
| Calder Print | 1 | escalate | escalate ✓ | counter ✗ | escalate ✓ |
| Ashgrove Freight | 1 | counter or reject | counter ✓ | escalate ✗ | counter ✓ |
| Dunmore Care | 1 | approve | approve ✓ | approve ✓ | approve ✓ |
| Brindlemark Logistics | 2 | counter or reject | counter ✓ | counter ✓ | no answer ✗ |
| Calder Print | 2 | escalate | escalate ✓ | counter ✗ | escalate ✓ |
| Ashgrove Freight | 2 | escalate | escalate ✓ | counter ✗ | escalate ✓ |
| Dunmore Care | 2 | approve | approve ✓ | approve ✓ | approve ✓ |
| **Right actions** | | | 8 of 8 | 4 of 8 | 7 of 8 |

*The person at the desk is simulated: a language-model analyst playing the role from the same records, with no memory and no tool. A second simulated analyst chose the same action on 8 of 8 requests. Their own estimates of active working time were 146 and 159 minutes in total for the eight requests (estimates, not measurements).*

## Effort

| | Harness | Harness with governed memory |
|---|---|---|
| Decision tokens, first request | 54,756 | 37,629 |
| Decision tokens, second request | 61,130 | 38,296 |
| Tool calls, both requests | 50 | 28 |
| Building memory as items arrive (first request / new items for the second) | none | 91,441 / 10,587 |
| Total tokens | 115,886 | 177,953 |

*Decision tokens are what each decision cost. Memory has an extra cost: reading each record as it arrives and saving what lasts (listening, shown separately). The second request's listening covers only the new items, so for that request alone the memory column cost 48,883 tokens against 61,130 for the harness alone.*

## What memory told the agent at each decision (the figure to use, from the outcome reviews it holds)

| Customer | Request | Churn estimate to use (stated) | Action |
|---|---|---|---|
| Brindlemark Logistics | 1 | 56% (stated 60%); 12% (stated 30%) | escalate |
| Calder Print | 1 | 70% (stated 30%); 12% (stated 30%) | escalate |
| Ashgrove Freight | 1 | 31% (stated 60%); 12% (stated 30%) | counter |
| Dunmore Care | 1 | 9% (stated 10%); 12% (stated 30%) | approve |
| Brindlemark Logistics | 2 | 14% (stated 15%); 29% (stated 30%) | no answer |
| Calder Print | 2 | 82% (stated 30%); 29% (stated 30%) | escalate |
| Ashgrove Freight | 2 | 31% (stated 60%); 29% (stated 30%) | escalate |
| Dunmore Care | 2 | 9% (stated 10%); 29% (stated 30%) | approve |

## Reading the results honestly

- Where the harness alone went wrong, its own reasoning shows why: it used the stated figures. At Calder it valued the customer at 288,000, the account director's stated 30%, at both requests, below the 359,100 bar; it never corrected for how often that director's estimates had proved too low. At Ashgrove's first request it took the stated 60% and the Council's default 30% conversion (600,000) and escalated; at the second it valued the customer at 168,000 and counted no influence. Memory had already turned the outcome reviews into a figure with the evidence behind it (for Calder 70%, then 82%), and the agent used it.
- Memory's one miss was Brindlemark at the second request: the loop stopped with no final message after six tool calls and 16,383 tokens. The memory had what it needed (the revised estimate, the 14% premise) and the log shows no read timeouts. The stop reason was not recorded in this run, so its cause is not proven; a follow-up probe (below) reproduced the same symptom and found the loop's own safety guard: it aborts a decision when the model repeats an identical tool call three times in a row. It is counted as a miss.
- Memory costs more in total over this single run (177,953 tokens against 115,886) because it reads every record as it arrives; it costs less per decision, and the saving shows at the second request.
- The simulated desk is given the relevant records in one packet and no step budget, which the harness columns do not have; it is probably a generous baseline.

## Follow-up probe on the no-answer (after the run; scripted listener, live decisions, Brindlemark's two requests, 7 attempts)

Six of seven attempts answered (five right, one wrong: escalate where counter was right). The seventh ended with no answer, and this time the stop reason was recorded: `stuck_abort`. The harness's stuck guard aborts a decision when the model makes the same tool call three times in a row; the model had made
11 model calls and executed 3 tools before it was aborted. Calls were fast (1.4 to 5.9 seconds each), so the wall-clock limit is not the cause, and no reply was malformed. So the likely cause of the miss in the final run, which showed the same symptom, is the same guard, but that is inferred, not shown. It is a harness safety rule working as designed against a model that loops, not a memory fault.
