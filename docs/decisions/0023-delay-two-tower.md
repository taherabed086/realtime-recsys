# 0023: Delay the two-tower model until after the ranker

- Status: accepted
- Date: 2026-12-06

## Problem
The phase 5 plan said the two-tower network comes next. Decision 0022 made item-CF the retriever
and set a condition for any new retriever: it must add value at the same budget
(item-CF top 300 + new model must beat item-CF alone with the same number of products, 0.8590 at 497).
ALS, also learned from the same events, added nothing. We had to decide whether to build two-tower now.

Where is the room to improve (validation, 20,000 cases)?
- Retriever: Recall@300 = 0.839. ALS did not move it.
- Ranker: Recall@10 = 0.420, while 0.839 of the answers already reach the 300.
  About half of the answers that reach the ranker are not in the top 10.

## Options considered
1. Remove two-tower: simplest / loses the main PyTorch exercise of the project, a common interview topic.
2. Build it now: answer known soon, uses the GPU / weeks of work before the system is complete,
   and it may add nothing.
3. Delay it until after the ranker: complete, measured system first; come back with a clear entry test /
   we may not come back if time runs out.

## Decision
Option 3. Phase 5 ends with item-CF as the retriever. Two-tower is delayed until after the ranker (phase 6),
at the earliest in phase 7.

## Why
There is no big problem that two-tower would solve now. The largest gap is in ordering the 300
candidates (0.420 against 0.839), which is the ranker's job. A complete and measured system
is worth more than an extra model with an uncertain gain. Delaying, not removing, keeps the option open.

## Consequences
- The GPU and PyTorch setup (0021) is not used in phase 5; it stays ready.
- When we come back to two-tower, the entry test is fixed (0022): item-CF top 300 + two-tower top 197
  must beat 0.8590 Recall@497 on the same 20,000 cases.
- The student still writes the two-tower model when it is built (CLAUDE.md).
