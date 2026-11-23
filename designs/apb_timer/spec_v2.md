# APB timer: specification

A down-counting 8-bit timer with an APB slave interface (AMBA APB, zero wait states). Software loads a value, enables the timer, and the timer counts down once per clock; when it reaches zero it raises a status flag (and, if enabled, the `irq` output) and either reloads (auto-reload) or stops (one-shot).

## Ports

| Port | Dir | Width | Meaning |
|---|---|---|---|
| `clk` | in | 1 | Clock; everything happens on its rising edge |
| `rst_n` | in | 1 | Asynchronous reset, active low |
| `psel` | in | 1 | APB select: this slave is addressed |
| `penable` | in | 1 | APB enable: second and last cycle of a transfer |
| `pwrite` | in | 1 | 1 = write transfer, 0 = read transfer |
| `paddr` | in | 4 | Byte address of the register |
| `pwdata` | in | 8 | Write data |
| `prdata` | out | 8 | Read data |
| `pready` | out | 1 | Transfer ready |
| `pslverr` | out | 1 | Transfer error |
| `irq` | out | 1 | Interrupt request |

There are no parameters.

## How to read this specification

* Everything is sampled at rising clock edges. The value of an output "at an edge" is the value the design shows at that edge **before** the edge's update; a register "at an edge" likewise. An update made at edge t is visible at edge t+1.
* A **transfer** happens at an edge where `psel` is 1 and `penable` is 1. It is a **write** if `pwrite` is 1 and a **read** if `pwrite` is 0. The address and data of the transfer are those on `paddr`, `pwdata` at that edge.
* The APB protocol has two cycles per transfer: a *setup* edge (`psel` = 1, `penable` = 0) followed by exactly one *access* edge (`psel` = 1, `penable` = 1), because the slave never waits. Nothing happens at a setup edge except that the master presents the address and data.
* **Master rules.** The requirements below hold when the master obeys the APB protocol. These rules are the environment's guarantees, not requirements of the design:
  * **M1** `penable` is 1 only at the edge right after a setup edge (so `psel` is 1, and `psel` was 1 and `penable` was 0 at the previous edge).
  * **M2** after a setup edge the next edge is an access edge, or `rst_n` is low at that next edge (a started transfer is not abandoned, except by reset).
  * **M3** `paddr`, `pwrite` and `pwdata` do not change between the setup edge and the next edge, unless `rst_n` is low at that next edge.
  * **M4** while `rst_n` is low, `psel` and `penable` are 0.
  * Reset itself (`rst_n`) may be asserted and released at any time, including right after a setup edge: a transfer interrupted by reset has no effect.

## Registers

Four registers, at these byte addresses. Any other `paddr` value is **unmapped**.

| Address | Name | Access | Bits | Reset value |
|---|---|---|---|---|
| `4'h0` | `LOAD` | read/write | [7:0] reload value | 0 |
| `4'h4` | `CTRL` | read/write | [0] `enable`, [1] `auto_reload`, [2] `irq_enable`; [7:3] reserved | 0 |
| `4'h8` | `VALUE` | read only | [7:0] current count | 0 |
| `4'hC` | `STATUS` | read, write-1-to-clear | [0] `flag`; [7:1] reserved | 0 |

Reserved bits read as 0 and writes to them are ignored.

## Requirements

* **R1 Reset.** While `rst_n` is low, `prdata` is 0, `pslverr` is 0, `irq` is 0, and every register and the count are 0. After reset is released the registers still hold 0 until written (or until the timer counts). A transfer interrupted by reset (setup edge, then reset low at the next edge) has no effect.
* **R2 Ready.** `pready` is 1 at every edge, including during reset.
* **R3 Read data.** At an edge where a read transfer happens, `prdata` is the value of the addressed register at that edge: `LOAD` returns the last value written to `LOAD`; `CTRL` returns `{5'b0, irq_enable, auto_reload, enable}`; `VALUE` returns the current count; `STATUS` returns `{7'b0, flag}`; an unmapped address returns 0. At every other edge `prdata` is 0.
* **R4 Errors.** `pslverr` is 1 exactly at the edges where a transfer happens (read or write) to an unmapped address, and 0 at every other edge. A write to an unmapped address changes nothing.
* **R5 Writes.** At an edge where a write transfer to a mapped address happens, the update is visible at the next edge:
  * `LOAD`: the register takes `pwdata[7:0]`, and the count also takes `pwdata[7:0]` (the load is also a count load).
  * `CTRL`: `enable`, `auto_reload`, `irq_enable` take `pwdata[0]`, `pwdata[1]`, `pwdata[2]`.
  * `VALUE`: the write is ignored (no error).
  * `STATUS`: if `pwdata[0]` is 1, `flag` is cleared; if `pwdata[0]` is 0 the write changes nothing.
  A read transfer changes no register.
* **R6 Counting.** At an edge where `enable` is 1 and the count is not 0 and no write to `LOAD` happens, the count at the next edge is the count minus 1. At an edge where `enable` is 0 and no write to `LOAD` happens, the count does not change. A write to `LOAD` takes priority over counting (the count at the next edge is the value written). `enable` at an edge is the register value at that edge, so writing `enable` = 1 at edge t starts counting at edge t+1.
* **R7 Expiry.** At an edge where `enable` is 1 and the count is 0 (the timer has expired):
  * `flag` is 1 at the next edge (a `STATUS` write at the same edge does not prevent it: set wins over clear);
  * if `auto_reload` is 1, the count at the next edge is the `LOAD` register value, and the timer keeps running;
  * if `auto_reload` is 0, the count stays 0 and `enable` is 0 at the next edge (one-shot: the timer stops).
  A write to `LOAD` at the same edge takes priority for the count (R6), and a write to `CTRL` at the same edge takes priority for all three `CTRL` bits (so the one-shot clearing of `enable` does not apply).
* **R8 Interrupt.** `irq` is 1 at an edge exactly when `flag` is 1 and `irq_enable` is 1 at that edge (both register values at that edge), and 0 otherwise. `flag` changes only by expiry (set, R7) and by a `STATUS` write with `pwdata[0]` = 1 (clear, R5); it is not affected by `enable`, `auto_reload` or `irq_enable`.

## Examples

Worked examples of the requirements above (they were checked against the reference design by simulation). Each row is one rising clock edge; inputs are the values the design sees at that edge, outputs are the values seen at that edge before the edge's update. `-` means not specified.

### Example E1: LOAD = 2 with auto-reload; the count, the flag and `irq`  (requirements: R2, R3, R5, R6, R7, R8)
`LOAD` is written with 2 (setup at edge 2, access at edge 3), so the count is 2 from edge 4. `CTRL` is written with 8'h07 (`enable`, `auto_reload`, `irq_enable`; access at edge 5), so the timer runs from edge 6: the count is 2 at edge 6, 1 at edge 7, 0 at edge 8. At edge 8 the timer has expired: `flag` is 1 from edge 9, `irq` is 1 from edge 9, and the count is 2 again from edge 9 (reloaded from `LOAD`), so the period is 3 edges. The reads at edges 7, 9 and 11 are access edges and show `VALUE` = 1, `STATUS` = 1, `VALUE` = 0.

| edge | rst_n | psel | penable | pwrite | paddr | pwdata | prdata | pready | pslverr | irq |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 | 4'h0 | 8'h00 | 8'h00 | 1 | 0 | 0 |
| 1 | 0 | 0 | 0 | 0 | 4'h0 | 8'h00 | 8'h00 | 1 | 0 | 0 |
| 2 | 1 | 1 | 0 | 1 | 4'h0 | 8'h02 | 8'h00 | 1 | 0 | 0 |
| 3 | 1 | 1 | 1 | 1 | 4'h0 | 8'h02 | 8'h00 | 1 | 0 | 0 |
| 4 | 1 | 1 | 0 | 1 | 4'h4 | 8'h07 | 8'h00 | 1 | 0 | 0 |
| 5 | 1 | 1 | 1 | 1 | 4'h4 | 8'h07 | 8'h00 | 1 | 0 | 0 |
| 6 | 1 | 1 | 0 | 0 | 4'h8 | 8'h00 | 8'h00 | 1 | 0 | 0 |
| 7 | 1 | 1 | 1 | 0 | 4'h8 | 8'h00 | 8'h01 | 1 | 0 | 0 |
| 8 | 1 | 1 | 0 | 0 | 4'hC | 8'h00 | 8'h00 | 1 | 0 | 0 |
| 9 | 1 | 1 | 1 | 0 | 4'hC | 8'h00 | 8'h01 | 1 | 0 | 1 |
| 10 | 1 | 1 | 0 | 0 | 4'h8 | 8'h00 | 8'h00 | 1 | 0 | 1 |
| 11 | 1 | 1 | 1 | 0 | 4'h8 | 8'h00 | 8'h00 | 1 | 0 | 1 |

### Example E2: a one-shot expires and stops; the flag is cleared by writing 1  (requirements: R5, R7, R8)
`LOAD` = 1 (access at edge 3), then `CTRL` = 8'h05 (`enable` and `irq_enable`, `auto_reload` = 0; access at edge 5). The count is 1 at edge 6 and 0 at edge 7, where the timer expires: `flag` and `irq` are 1 from edge 8 and `enable` is 0 from edge 8 (one-shot), so the `CTRL` read at edge 9 returns 8'h04. A write of 1 to `STATUS` (access at edge 11) clears the flag from edge 12.

| edge | rst_n | psel | penable | pwrite | paddr | pwdata | prdata | pready | pslverr | irq |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 | 4'h0 | 8'h00 | 8'h00 | 1 | 0 | 0 |
| 1 | 0 | 0 | 0 | 0 | 4'h0 | 8'h00 | 8'h00 | 1 | 0 | 0 |
| 2 | 1 | 1 | 0 | 1 | 4'h0 | 8'h01 | 8'h00 | 1 | 0 | 0 |
| 3 | 1 | 1 | 1 | 1 | 4'h0 | 8'h01 | 8'h00 | 1 | 0 | 0 |
| 4 | 1 | 1 | 0 | 1 | 4'h4 | 8'h05 | 8'h00 | 1 | 0 | 0 |
| 5 | 1 | 1 | 1 | 1 | 4'h4 | 8'h05 | 8'h00 | 1 | 0 | 0 |
| 6 | 1 | 1 | 0 | 0 | 4'h8 | 8'h00 | 8'h00 | 1 | 0 | 0 |
| 7 | 1 | 1 | 1 | 0 | 4'h8 | 8'h00 | 8'h00 | 1 | 0 | 0 |
| 8 | 1 | 1 | 0 | 0 | 4'h4 | 8'h00 | 8'h00 | 1 | 0 | 1 |
| 9 | 1 | 1 | 1 | 0 | 4'h4 | 8'h00 | 8'h04 | 1 | 0 | 1 |
| 10 | 1 | 1 | 0 | 1 | 4'hC | 8'h01 | 8'h00 | 1 | 0 | 1 |
| 11 | 1 | 1 | 1 | 1 | 4'hC | 8'h01 | 8'h00 | 1 | 0 | 1 |
| 12 | 1 | 1 | 0 | 0 | 4'hC | 8'h00 | 8'h00 | 1 | 0 | 0 |
| 13 | 1 | 1 | 1 | 0 | 4'hC | 8'h00 | 8'h00 | 1 | 0 | 0 |

### Example E3: transfers to unmapped addresses raise `pslverr` and change nothing  (requirements: R3, R4, R5)
`LOAD` is written with 8'h5A. A read of the unmapped address 4'h3 (access at edge 5) returns 0 and raises `pslverr` for that edge only; a write of 8'hFF to the unmapped address 4'h1 (access at edge 7) raises `pslverr` and changes nothing: the final read of `LOAD` (edge 9) still returns 8'h5A with `pslverr` = 0.

| edge | rst_n | psel | penable | pwrite | paddr | pwdata | prdata | pready | pslverr | irq |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 | 4'h0 | 8'h00 | 8'h00 | 1 | 0 | 0 |
| 1 | 0 | 0 | 0 | 0 | 4'h0 | 8'h00 | 8'h00 | 1 | 0 | 0 |
| 2 | 1 | 1 | 0 | 1 | 4'h0 | 8'h5A | 8'h00 | 1 | 0 | 0 |
| 3 | 1 | 1 | 1 | 1 | 4'h0 | 8'h5A | 8'h00 | 1 | 0 | 0 |
| 4 | 1 | 1 | 0 | 0 | 4'h3 | 8'h00 | 8'h00 | 1 | 0 | 0 |
| 5 | 1 | 1 | 1 | 0 | 4'h3 | 8'h00 | 8'h00 | 1 | 1 | 0 |
| 6 | 1 | 1 | 0 | 1 | 4'h1 | 8'hFF | 8'h00 | 1 | 0 | 0 |
| 7 | 1 | 1 | 1 | 1 | 4'h1 | 8'hFF | 8'h00 | 1 | 1 | 0 |
| 8 | 1 | 1 | 0 | 0 | 4'h0 | 8'h00 | 8'h00 | 1 | 0 | 0 |
| 9 | 1 | 1 | 1 | 0 | 4'h0 | 8'h00 | 8'h5A | 1 | 0 | 0 |

### Example E4: a write to LOAD at the expiry edge wins over the reload  (requirements: R5, R6, R7)
`LOAD` = 1 and `CTRL` = 8'h03 (`enable`, `auto_reload`) are written, so the timer runs from edge 6 with count 1 (edge 6) and 0 (edge 7). Edge 7 is the expiry edge, and it is also the access edge of a write of 8'h09 to `LOAD`: the write takes priority, so the count is 9 at edge 8 (not the old `LOAD` value 1), and 8 at edge 9, which the `VALUE` read at edge 9 shows. The expiry still sets `flag`: the `STATUS` read at edge 11 returns 1 (`irq` stays 0 because `irq_enable` = 0).

| edge | rst_n | psel | penable | pwrite | paddr | pwdata | prdata | pready | pslverr | irq |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 | 4'h0 | 8'h00 | 8'h00 | 1 | 0 | 0 |
| 1 | 0 | 0 | 0 | 0 | 4'h0 | 8'h00 | 8'h00 | 1 | 0 | 0 |
| 2 | 1 | 1 | 0 | 1 | 4'h0 | 8'h01 | 8'h00 | 1 | 0 | 0 |
| 3 | 1 | 1 | 1 | 1 | 4'h0 | 8'h01 | 8'h00 | 1 | 0 | 0 |
| 4 | 1 | 1 | 0 | 1 | 4'h4 | 8'h03 | 8'h00 | 1 | 0 | 0 |
| 5 | 1 | 1 | 1 | 1 | 4'h4 | 8'h03 | 8'h00 | 1 | 0 | 0 |
| 6 | 1 | 1 | 0 | 1 | 4'h0 | 8'h09 | 8'h00 | 1 | 0 | 0 |
| 7 | 1 | 1 | 1 | 1 | 4'h0 | 8'h09 | 8'h00 | 1 | 0 | 0 |
| 8 | 1 | 1 | 0 | 0 | 4'h8 | 8'h00 | 8'h00 | 1 | 0 | 0 |
| 9 | 1 | 1 | 1 | 0 | 4'h8 | 8'h00 | 8'h08 | 1 | 0 | 0 |
| 10 | 1 | 1 | 0 | 0 | 4'hC | 8'h00 | 8'h00 | 1 | 0 | 0 |
| 11 | 1 | 1 | 1 | 0 | 4'hC | 8'h00 | 8'h01 | 1 | 0 | 0 |

### Example E5: a write interrupted by reset has no effect  (requirements: R1)
`LOAD` is written with 8'h11 (access at edge 3). At edge 4 a write of 8'h77 to `LOAD` starts (setup), but reset is low at edge 5, so the transfer is interrupted and has no effect; reset also clears `LOAD`. After reset is released, a read of `LOAD` (edge 7) returns 0: neither 8'h11 nor 8'h77.

| edge | rst_n | psel | penable | pwrite | paddr | pwdata | prdata | pready | pslverr | irq |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 | 4'h0 | 8'h00 | 8'h00 | 1 | 0 | 0 |
| 1 | 0 | 0 | 0 | 0 | 4'h0 | 8'h00 | 8'h00 | 1 | 0 | 0 |
| 2 | 1 | 1 | 0 | 1 | 4'h0 | 8'h11 | 8'h00 | 1 | 0 | 0 |
| 3 | 1 | 1 | 1 | 1 | 4'h0 | 8'h11 | 8'h00 | 1 | 0 | 0 |
| 4 | 1 | 1 | 0 | 1 | 4'h0 | 8'h77 | 8'h00 | 1 | 0 | 0 |
| 5 | 0 | 0 | 0 | 0 | 4'h0 | 8'h77 | 8'h00 | 1 | 0 | 0 |
| 6 | 1 | 1 | 0 | 0 | 4'h0 | 8'h00 | 8'h00 | 1 | 0 | 0 |
| 7 | 1 | 1 | 1 | 0 | 4'h0 | 8'h00 | 8'h00 | 1 | 0 | 0 |
