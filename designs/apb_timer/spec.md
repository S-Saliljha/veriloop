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
