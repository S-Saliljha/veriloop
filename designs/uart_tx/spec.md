# UART transmitter — specification

Sends one byte as an asynchronous serial frame: a start bit, eight data
bits least-significant first, and a stop bit (8N1 format).

## Parameters

| Name | Default | Meaning |
|---|---|---|
| `CLKS_PER_BIT` | 4 | Clock cycles per serial bit (the baud period, in clocks); at least 2 |

## Ports

| Port | Dir | Width | Meaning |
|---|---|---|---|
| `clk` | in | 1 | Clock; everything happens on its rising edge |
| `rst_n` | in | 1 | Asynchronous reset, active low |
| `tx_start` | in | 1 | Request to send `tx_data` |
| `tx_data` | in | 8 | Byte to send |
| `tx` | out | 1 | Serial line |
| `busy` | out | 1 | A frame is being sent |

Let B = `CLKS_PER_BIT`. A frame occupies 10 bit periods = 10·B cycles.

## Requirements

* **R1 Reset and idle.** While `rst_n` is low, and whenever `busy` is 0, `tx` is 1 (the idle line level).
* **R2 Acceptance.** A request is *accepted* on a rising edge exactly when `tx_start` is 1 and `busy` is 0. The byte on `tx_data` at that edge is the byte sent. Later changes to `tx_data` do not affect the frame.
* **R3 Busy.** After an accepted request at edge t, `busy` is 1 for edges t+1 through t+10·B, and 0 at edge t+10·B+1.
* **R4 Requests while busy** are ignored: they do not restart, extend or change the current frame.
* **R5 Frame timing.** After an accepted request at edge t, sampled at rising edges:
  * start bit: `tx` = 0 at edges t+1 … t+B;
  * data bit i (i = 0 … 7, least significant first): `tx` = `tx_data[i]` (as sampled at edge t) at edges t+1+(i+1)·B … t+(i+2)·B;
  * stop bit: `tx` = 1 at edges t+1+9·B … t+10·B.
* **R6 Back-to-back.** A request at edge t+10·B+1 (the first edge where `busy` is 0 again) is accepted.
