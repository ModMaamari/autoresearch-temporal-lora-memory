# Memory Evaluation

Evaluate the memory assistant independently of AutoResearch `val_bpb` under
four conditions: no memory, retrieval only, LoRA only, and LoRA plus retrieval.

Use held-out closed windows and score:

- exact commit and `val_bpb` recall;
- hallucinated commit and metric rates;
- avoidance of unchanged failed ideas;
- grounded, specific next-experiment recommendations;
- accurate temporal comparisons;
- adapter eval loss and context-generation latency.

`memory_system.eval_memory` provides exact-recall and hallucination primitives.
Human recommendation scoring uses 0–3: unsupported/repeated failure, plausible
but generic, grounded, or grounded plus low-risk/specific/testable.

The practical acceptance gate is that LoRA plus retrieval is at least as useful
as retrieval only for recommendations, while retrieval remains authoritative
for exact facts. Never interpret lower adapter loss alone as memory usefulness.
