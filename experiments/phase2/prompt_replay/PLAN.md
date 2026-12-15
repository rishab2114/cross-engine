# Local generator comparison

Parent bcedd01. [Pre-run prediction and handoff to Claude](https://github.com/rishab2114/cross-engine/commit/f217f27b32880dc2dbe37193585c52de1b797918). Development data only. No registered changes. S3 is excluded. The independent water pilot awaits a public problem pack and confirmation of key custody.

The first comparison uses exactly 28 ordered packets from 9c98217, including four without sources. Use build.py ORIG and SCHEMA with titles truncated to 95 characters and the original local system message, Qwen2.5 0.5B Instruct Q4_K_M GGUF via llama-cpp-python 0.3.38, temperature zero, seed 13, two CPU threads, context 1536. Each packet gets each instruction at both caps. The stochastic Claude pilot is a different model and an unmatched comparison.

Prospective expectation: more than 12 of 24 sourced schema jobs at 128 tokens will hit the cap. Check for reversal of schema minus original between caps. Score all attempts including abstentions, retain stop reasons, track context overflow and show completed-only rates separately. Both the early 10c1e22 and revised e699135 field rules apply after stripping Data. An explicit signed number can satisfy the revised checker. Passing does not establish support. The schema invites guesses. Report those separately.

The sandbox lock and subsequent read-only filesystem blocked the initial local checkout. Actual generation uses pinned inputs in memory, with stdout receipts. A first in-memory launch failed before generation because a future import came after a wrapper. The corrected launcher omitted that import for inline use. File-based replay uses the original module. No private excerpts, weights, held-out labels or hidden targets in this branch.
