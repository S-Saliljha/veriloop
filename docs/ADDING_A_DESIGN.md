# Adding your own design

This guide shows how to run VeriLoop on a design that is not one of the four benchmarks. Every command below was run on
a small worked example, `examples/updown_counter/`, and the outputs shown are the real ones (shortened). The example
lives outside `designs/` on purpose: nothing that produces a reported number reads it.

Terms used throughout:

* **Reference design**: the RTL you trust to be correct. Everything is judged against it.
* **Property**: one SystemVerilog assertion (`assert property`), cover (`cover property`) or helper register, written in
  VeriLoop's SVA subset (defined in `veriloop/sva_subset.py`).
* **PROVEN**: the formal tool showed the property holds for every input sequence, forever. **BOUNDED**: no failure was
  found up to a depth, but no proof either. Only PROVEN properties are ever scored.
* **Mutant**: a copy of the reference RTL with one small mechanical change (an operator, a constant, a condition).
  A mutant is **killed** when a detector (the testbench or a property set) fails on it.
* **Dev / held-out**: the valid mutants are split into two halves by a hash of their content. You may look at dev
  results while you tune; held-out is scored once. The **seal** is a hash over the held-out set, so it cannot change
  silently.
* **Gate**: the parser and checker every model reply goes through before anything is simulated or proved.

## 1. What VeriLoop can and cannot take

* **One clock** (properties are sampled at its rising edge) and one reset port (active low or high). No multiple clock
  domains.
* **Verilog / SystemVerilog that Yosys, Icarus Verilog and pyslang all read.** The reference RTL must be one file if you
  want mutants (`mutation currently supports single-file designs`).
* **Small blocks.** Formal must close on the reference: the proof step uses k-induction, then PDR with a 600 s limit per
  property (the same 600 s limit applies to each kill check). A design that needs longer is out of reach.
* **Properties see ports and parameters only**, plus up to 4 helper registers (`helper NAME [W-1:0] = EXPR when COND;`,
  a register that captures EXPR at edges where COND holds). Internal signals are not visible.
* **No unbounded delays** (`##[1:$]`), **no sequence operators** (`intersect`, `throughout`, ...), single delays and
  `$past` depths up to 64, bounded ranges `##[M:N]` only in a consequent (span at most 16).

## 2. Three levels of use

| Level | What you get | What the design folder needs |
|---|---|---|
| **L1** | A model writes assertions from your spec; the judge tells you which are true on your RTL | `spec.md`, the RTL, `design.json`, a self-checking testbench |
| **L2** | The same, **scored**: how many held-out mutants the model's properties kill, next to your testbench and your reference properties | L1 + reference properties (`props/<name>.props`) + a sealed mutant manifest (`mutation/manifest.json`, built by a command) |
| **L3** | The full experiment of the four benchmarks: worked-example feedback (route D), RTL repair, the weak judge | L2 + `spec_v2.md` with worked examples, an `.assume` file for bus interfaces, hand-written realistic bugs, a repair plan, an ablation property set |

The worked example goes to L2. L3 is outlined in section 6.

## 3. Folder layout and `design.json`

```
examples/updown_counter/
  design.json                      the manifest below
  spec.md                          the specification (ports table, how to read it, requirements R1..R5)
  rtl/updown_counter.sv            the reference RTL
  tb/updown_counter_tb.sv          the self-checking testbench
  props/updown_counter.props       reference properties (7 asserts, 1 helper, 3 covers)
  props/gate_demo.props            items for the gate demonstration in step 5.6 (not reference properties)
  mutation/manifest.json           written by `mutants --build` (step 5.4); never edit it
```

`examples/updown_counter/design.json`:

```json
{
  "name": "updown_counter",
  "top": "updown_counter",
  "rtl": ["rtl/updown_counter.sv"],
  "params": {},
  "clock": "clk",
  "reset": {"port": "rst_n", "active_low": true},
  "tb": {"files": ["tb/updown_counter_tb.sv"], "top": "updown_counter_tb", "min_checks": 1000, "timeout_s": 60},
  "props": "props/updown_counter.props",
  "formal": {"depth": 10},
  "formal_cover_depth": 20,
  "equiv": {"depth": 20}
}
```

Every field (paths are relative to the design folder; read by `veriloop/design.py`):

| Field | Meaning |
|---|---|
| `name` | Short name. Run folders go to `runs/<name>/`; keep it free of `:` and spaces. |
| `top` | The top module of the RTL. |
| `rtl` | RTL files. One file if you want mutants. |
| `params` | Parameter overrides, e.g. `{"DATA_W": 8}`; applied the same way in simulation, formal and the gate. |
| `clock` | The clock port. |
| `reset` | `port` and `active_low` (true for `rst_n`). The formal run starts in reset. |
| `tb.files`, `tb.top` | Testbench files and top module. |
| `tb.min_checks` | Fewest checks a run must report to count as a PASS (default 1). |
| `tb.timeout_s` | Simulation time limit in seconds (default 60). |
| `props` | The reference properties (L2). Optional for L1. |
| `formal.depth` | Depth of bounded model checking and k-induction (default 10). |
| `formal_cover_depth` | How many cycles a cover or vacuity check may search (default twice `formal.depth`). |
| `equiv.depth` | Depth of the equivalence check that decides whether a mutant (or a repair) really differs from the reference. |
| `equiv.care` | Optional: `{"output": "condition"}`, compare that output only when the condition holds (fifo: `rd_data` only when `!empty`). |
| `assumptions` | Optional (L3, bus interfaces): `{"file": "props/<name>.assume", "sha256": "<hex>"}`. See section 6. |

## 4. The testbench contract

The simulation judge (`veriloop/judge.py`) does not trust an exit code: a testbench that crashed early, or one that
prints PASS without checking anything, also exits with 0. A run is a **PASS** only if all of these hold:

1. The testbench reads the plusargs `+NONCE=<hex>` and `+SEED=<n>`. The judge draws a fresh random nonce for every run.
2. For every mismatch it prints a line starting `VL_ERROR nonce=<the nonce>`.
3. At the end it prints exactly one line `VL_RESULT nonce=<the nonce> checks=<n> errors=<n>` (the nonce as 16 hex digits).
   Because the nonce is new every run, that line cannot be canned or left over from another run.
4. `checks` is at least `tb.min_checks`, `errors` is 0, the `VL_ERROR` count agrees, and no property monitor failed.

To let the judge add property monitors, the testbench includes this inside its module (copy it as it is):

```systemverilog
`ifdef VL_PROPS
    `include "vl_props_inst.svh"
`endif
```

The example testbench (`tb/updown_counter_tb.sv`, structure copied from `designs/apb_timer/tb/apb_timer_tb.sv`) keeps a
model written from the spec (not from the RTL), drives inputs at the falling edge, compares both outputs just before
every rising edge, and fails itself if it saw too few corner cases (wraps, loads, resets).

## 5. Step by step (L1 and L2), with the counter

Load the tools first (Windows: `. C:\oss-cad-suite\oss-cad-suite\environment.ps1`; Linux:
`source oss-cad-suite/environment`), and run everything from the repository root. Each command writes its evidence to a
new folder `runs/<name>/<time>_<kind>/` (not committed).

### 5.1 `check`: does the RTL elaborate, and do the properties parse?

```
python -m veriloop check examples/updown_counter
ACCEPTED: 10 properties
```

(10 = 7 asserts + 3 covers; the helper is counted separately.)

### 5.2 `sim`: the testbench on the reference

```
python -m veriloop sim examples/updown_counter --seed 7
PASS  (40004 checks, 0 errors, 0 property failures)
  checks=40004 covers_hit=['c_wrap_down', 'c_wrap_up'] never_triggered=[]
```

The run also compiles the reference properties as monitors. The testbench's own coverage line, from `sim.log`:
`VL_STATS wrap_up=241 wrap_down=366 loads=918 loads_with_en=805 holds=2434 resets=241`.

### 5.3 `formal`: prove every reference assertion

```
python -m veriloop formal examples/updown_counter
  assert   a_reset                      PROVEN       k-induction closed (depth 10)
  vacuity  a_reset                      REACHED      reached within 20 cycles
  ...                                   (the same for a_load, a_count_up, a_count_down, a_hold, a_wrap_set, a_wrap_only)
  cover    c_wrap_up                    REACHED      reached within 20 cycles
  cover    c_wrap_down                  REACHED      reached within 20 cycles
  cover    c_load_over_count            REACHED      reached within 20 cycles
  summary: {'assert:PROVEN': 7, 'vacuity:REACHED': 7, 'cover:REACHED': 3}
```

10 s. A **vacuity** line is an automatic cover on an assertion's trigger (the left side of `|->`): if the trigger can
never happen, the assertion passes without checking anything, so it must be REACHED. Every assert must be PROVEN and
every cover and vacuity check REACHED before mutants can be built.

### 5.4 `mutants --build`: generate, filter, split and seal the mutants

```
python -m veriloop mutants examples/updown_counter --build
{
 "counts": {"VALID": 23, "EQUIVALENT": 0, "LIKELY_EQUIVALENT": 0, "STILLBORN": 2, "EQUIV_ERROR": 0},
 "split_counts": {"dev": 10, "heldout": 13},
 "heldout_seal": "0444210d166883c9f80782c74c37e5f85f9db8a542fb8b3a50cd4b4021aa2594"
}
```

26 s. It first repeats steps 5.2 and 5.3 (the **golden gate**) and stops if either fails. Then: STILLBORN mutants do not
elaborate or synthesize (here, the two that broke the reset condition of the asynchronous-reset `always_ff`);
EQUIVALENT ones cannot be told apart from the reference by any test, so they are excluded instead of counted as misses;
VALID ones are split into dev and held-out. `mutants --show` lists them:

```
python -m veriloop mutants examples/updown_counter --show
  CNI_001_L13        STILLBORN                   L13: negate condition (!rst_n)
  CRP_001_L14        VALID              heldout  L14: constant 8'h00 -> 8'h1
  AOR_001_L21        VALID              heldout  L21: operator + -> -
  ...
```

### 5.5 `killmatrix`: how many held-out mutants do the testbench and the reference properties kill?

```
python -m veriloop killmatrix examples/updown_counter --split heldout
| Detector | Kill rate (95% CI) | Invalid runs |
|---|---|---|
| tb | 13/13 = 100% [95% CI 77-100%] | 0 |
| ref_props | 13/13 = 100% [95% CI 77-100%] | 0 |
| combined | 13/13 = 100% [95% CI 77-100%] | - |
```

36 s. The interval is a 95% Wilson interval: with only 13 mutants, 13/13 still only says "at least 77%".
`--props <file> --label <name>` adds another property set as a detector (for example one written by hand or by a model).

### 5.6 The gate: what a model reply must get through

There is no subcommand for the gate itself, so `examples/gate_check.py` calls the same function a model reply goes
through (`gen_sva._gate`, grammar v5). Run it as a module from the repository root:

```
python -m examples.gate_check examples/updown_counter examples/updown_counter/props/updown_counter.props
ACCEPTED helper last_load
ACCEPTED a_reset
...
10 accepted, 1 helper(s), 0 rejected

python -m examples.gate_check examples/updown_counter examples/updown_counter/props/gate_demo.props
ACCEPTED g_ok
ACCEPTED g_assume
REJECTED g_unbounded: unbounded ranges (##[m:$]) are not in the subset; give an upper bound
REJECTED g_internal: unknown name 'next_count' in g_internal term 0: properties may use only design ports and parameters (internal signals are not visible)
REJECTED g_seqop: '##' cannot appear inside a boolean expression (g_seqop term 0); a sequence may be parenthesised as a whole, but not mixed into &&, || or other operators
REJECTED g_toolong: delay ##70 exceeds the limit of 64
2 accepted, 0 helper(s), 4 rejected
```

In a real generation, the rejection messages go back to the model for up to two fix rounds. `g_assume` passes the gate
but is removed by the next step (the check on the reference, `gen_sva._classify`) and recorded as "assume properties are
not accepted from the model": a model never gets to constrain the environment.

### 5.7 The model call (needs an API key; not run in this guide)

```
python -m veriloop gen-sva examples/updown_counter --model cerebras:gpt-oss-120b --grammar v5 --max-tokens 20000 --score
```

The key comes from an environment variable only (`CEREBRAS_API_KEY`, `NVIDIA_API_KEY`, `GROQ_API_KEY`, ...; see
`docs/RUNNING_CAMPAIGNS.md`). The command gates the reply, checks every property on the reference (keeping only PROVEN
ones), and with `--score` scores the kept set on the held-out mutants next to the testbench and the reference properties.
`--samples N` repeats it; one sample is not a result. Add `--spec spec_v2.md` once you have worked examples (L3).

## 6. L3 in outline (not re-run for the counter)

These steps exist for the four benchmarks; `designs/apb_timer/` is the most complete reference.

* **Worked examples (route D).** Write `spec_v2.md`: the spec plus a `## Examples` section of small edge-by-edge tables
  (format in `veriloop/spec_examples.py`). `python -m veriloop spec-examples <design folder> --spec spec_v2.md` runs every
  example on the reference in simulation; a wrong example fails. Model feedback from these tables is route D
  (`route-d`, see the README).
* **Environment assumptions (bus interfaces).** If the inputs follow a protocol (APB, AXI, a valid/ready handshake), the
  formal tool will otherwise drive them illegally and refute true properties. Write the rules as `assume` items in
  `props/<name>.assume`, review them, then `python -m veriloop assumptions-check <design folder>` (covers that show legal
  traffic is still possible, and that your testbench obeys the rules) and `... --seal` to write its sha256 into
  `design.json`. Do this before `mutants --build`: the manifest records which assumptions it was built under.
* **Realistic bugs and repair.** Hand-written buggy copies of the RTL in `bugs/` with `bugs/bugs.json`;
  `python -m veriloop bugs-check <design folder>` checks each is a fair repair case, `bugs-freeze` seals them, and
  `repair-plan <design folder>` freezes `repair_plan.json`. Then `repair-run` (needs an API key).
* **Weak judge.** An ablation property set `props/ablation_<label>.props`, chosen before any bug exists. The label is looked
  up by design name in `ABLATIONS` (`veriloop/repair_plan.py`), so a new design needs one line added there.
* **Campaigns.** `campaign`, `baseline`, `route-d`, `helper-cap` and the audits take design **names** and look in
  `designs/<name>/`; they cannot take a folder elsewhere. For a design outside `designs/`, use the single-design commands
  above (`gen-sva --score` for L1 and L2).

## 7. Pitfalls

Found while building the example:

* **Line endings on Windows break the seal.** The manifest stores the SHA-256 of the RTL's exact bytes. Files created on
  Windows may have CRLF line endings; git stores them with LF (`.gitattributes`: `*.sv text eol=lf`), so on a fresh clone
  the hash no longer matches and every mutant command fails with `reference RTL changed since the manifest was sealed`.
  Convert your files to LF **before** `mutants --build`. (This happened to the example; the manifest was rebuilt from
  LF files before it was committed.)
* **Finish the RTL before sealing.** Any change to the RTL file after `mutants --build`, even one comment line, gives the
  same error. `--build` refuses to overwrite an existing manifest (`a sealed manifest is never regenerated silently`); to
  start again before anything was scored, delete `mutation/manifest.json` by hand. Both errors appear as Python
  tracebacks ending in `veriloop.qualify.ManifestError`.
* **`gen-sva` defaults to grammar v4.** Every reported number used v5 (ranges and helpers); pass `--grammar v5`.
* **A cover missed in simulation does not fail `sim`.** Here `c_load_over_count` needs a random load of exactly `8'h80`
  and the testbench never produced one (`covers_hit` lists two of three). Formal reached all three, and the golden gate
  asks formal, not simulation.
* **`killmatrix --split heldout` also prints a "Split: all" table.** It covers only the split that was computed, so it
  repeats the held-out numbers.
* **On Windows, run the commands from PowerShell, not Git Bash.** In Git Bash, Git's own folders (`/ucrt64/bin`,
  `/usr/bin`) come before the oss-cad-suite tools on `PATH`, and the Icarus simulator `vvp` then crashes (segmentation
  fault, exit code 139) without printing anything. `sim` reports `INCONCLUSIVE (expected exactly one VL_RESULT with this
  run's nonce, found 0)`: the judge refuses to call it a pass, but nothing was tested. (Found on 2026-12-01 while running
  CI's benchmark loop on a fresh clone; the same commands pass in PowerShell.)
* **Scripts next to the code.** `python examples/gate_check.py ...` fails with `No module named 'veriloop'` (Python puts
  the script's own folder on the import path); run `python -m examples.gate_check ...` from the repository root.
* **`$past` right after reset.** In VeriLoop, `disable iff (!rst_n)` also skips every check whose `$past` looks back to an
  edge in reset (`veriloop/sva_subset.py`, module docstring). Standard SVA does not, so the example keeps
  `$past(rst_n) &&` guards to mean the same in other tools. A test with and without the guard: both PROVEN, both pass in
  simulation.
* **Asynchronous reset gives stillborn mutants.** Mutations of the reset condition in `always_ff @(posedge clk or negedge
  rst_n)` no longer synthesize; they are counted as STILLBORN and leave the denominator.

Known from the benchmarks:

* **Windows 260-character path limit.** SymbiYosys cannot write files under very long paths and the run ends as INVALID
  ("Can't open output file"). Keep the repository near the drive root and design names short.
* **Time-limit fall-backs near 600 s.** When PDR hits its limit in a kill check, the check falls back to a bounded one; a
  mutant that survives after a fall-back might be a kill on a quieter machine. The kill-matrix report's "Timing" table
  counts these. Run long jobs alone on the machine.
* **BOUNDED is never scored.** A property that is only BOUNDED on the reference is set aside, not kept: it might be false
  beyond the depth checked.
* **A model-written `assume` is refused** (step 5.6): it passes the gate but is removed before any formal run.
