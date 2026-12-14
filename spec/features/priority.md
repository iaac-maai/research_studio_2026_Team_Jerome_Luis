# Feature: priority inside a level (D153)

Status: first version, 2 Dec 2026. Code: `src/triage/priority.py`. Tests: `tests/test_priority.py`.

## Purpose
In a tab of the expert's wall (Category 3, Expert needed, Category 2, Category 1), which case to open first. The counters on top are the priorities, from the most to the least urgent, and each one filters the list; inside each, the case that has waited longest comes first.

## Rules (first match wins; every value illustrative until calibrated)
| Level | Priority | When |
|---|---|---|
| Category 3 | Immediate attention | exposed steel bars; a danger sign (offset, sagging, growing, recent earthquake, sticking doors or windows); 3 mm or more on a column or beam; waiting more than 7 days |
| | High priority | spalling; a column or beam; 1 mm or more; waiting 3 days or more |
| | Standard priority | the rest |
| Expert needed | Review first | exposed steel bars; a danger sign; 1 mm or more; it may be on a column or beam; spalling; waiting more than 7 days |
| | Standard review | the rest |
| Category 2 | Escalation watch | any warning sign; a width within 15 % of its band's upper edge (with its error); a column or beam; recheck overdue (30 days) |
| | Routine follow-up | the rest |
| Category 1 | Recheck due | a warning sign; more than 6 months |
| | Routine monitoring | the rest |

## Rules for the rules
- A priority never changes the level (AGENTS.md rule 5): it only orders the cases of one tab.
- It reads the result's own numbers: the photos, the resident's yes to a warning sign (D120), growth since an earlier photo (D99) and the waiting time. Never the drawn building, never a language model.
- No word that means "safe".

## Not yet
Checked against the order an expert would choose; the expert's own priority, set on the wall.
