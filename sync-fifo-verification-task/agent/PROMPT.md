# Task: Verify a Parameterized Synchronous FIFO

Write a self-checking SystemVerilog testbench and SystemVerilog Assertions (SVA) for the supplied `sync_fifo` DUT. Do not modify the RTL.

## DUT interface

Module: `sync_fifo`

Parameters:
- `DATA_W` (default 8)
- `DEPTH` (default 8; supported values are powers of two from 4 through 16)

Ports:
- `clk`, `rst_n` (asynchronous active-low reset)
- `wr_en`, `wr_data[DATA_W-1:0]`
- `rd_en`
- `rd_data[DATA_W-1:0]`
- `full`, `empty`
- `count[$clog2(DEPTH+1)-1:0]`

## Required behavior

1. A write is accepted on a rising edge only when `wr_en && !full` was true immediately before that edge.
2. A read is accepted on a rising edge only when `rd_en && !empty` was true immediately before that edge.
3. Accepted data must be returned in FIFO order. `rd_data` is the combinational value at the current read pointer and is meaningful when `empty==0`.
4. `count` reports the number of stored words, from zero through DEPTH. `empty` is true exactly when count is zero; `full` is true exactly when count equals DEPTH.
5. If read and write are requested together, each is independently accepted according to the pre-edge `full` and `empty` flags. Thus a write requested while full is rejected even if a read is also requested on that edge; a read requested while empty is rejected even if a write is also requested.
6. Reset is asynchronous and active low. It clears the FIFO state, count, full, and empty status (empty asserted, full deasserted). No pre-reset word may appear after reset.
7. Pointer wraparound must preserve ordering.

## Verification requirements

- Provide `/app/data/verif/tb_sync_fifo.sv` as the primary artifact.
- Provide `/app/data/verif/sync_fifo_sva.sv` with meaningful assertions.
- Include directed tests for reset, empty reads, filling to full, rejected writes while full, draining, simultaneous read/write, and multiple pointer wraparounds.
- Include deterministic randomized traffic with reproducible seeds and backpressure-like bursts of read/write requests.
- Maintain an independent scoreboard. Check `count`, `full`, `empty`, and every accepted read's data.
- Exercise at least two parameter configurations, including a non-default DATA_W and DEPTH, if the harness permits parameterized runs.
- The testbench must fail on a mismatch and finish with a clear PASS message.
- Do not rely only on DUT internal signals. Do not change the DUT.
