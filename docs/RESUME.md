# Résumé lines for VeriLoop

Pick 2–3. Replace the bracketed parts with your own campaign numbers once you
have run it. Do not claim LLM numbers before you have them.

**Project title:** VeriLoop: formally-judged LLM assertion generation and RTL repair
(Python, SystemVerilog, Yosys/SymbiYosys, Icarus) · github.com/S-Saliljha/veriloop

* Built a verification loop in which an independent judge (nonce-bound
  simulation, formal k-induction/PDR proofs, and formal equivalence checking)
  decides every verdict on LLM-generated SystemVerilog assertions and RTL bug fixes.
* Designed a strict SVA subset with a parser-based quality gate and a compiler
  to plain-Verilog monitors that run unchanged in Icarus simulation and Yosys
  formal; validated the compiler by differential testing against an
  independent reference semantics.
* Built mutation qualification from the syntax tree (9 operator families), with
  formally proven equivalent-mutant filtering, sealed held-out splits and 95%
  Wilson intervals. It exposed reset-behaviour holes in my own arbiter testbench
  and properties, which I fixed and documented.
* Benchmarks: FIFO, round-robin arbiter and UART transmitter; all 35 reference
  properties proven for all time (PDR closed the data-path and 40-cycle frame
  properties that k-induction could not).
* [After the campaign:] Compared gpt-oss-120b and Gemma: [X]% vs [Y]% held-out
  mutant kill rate for generated assertions; formal equivalence grading
  flagged [Z] repair candidates that passed every visible check but were incorrect.

**One-line version:** LLM assertion generation and RTL repair judged by formal
proofs and equivalence checking, scored with sealed mutation testing.
