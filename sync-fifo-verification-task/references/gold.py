#!/usr/bin/env python3
"""Generate the reference SystemVerilog testbench and SVA files."""
from pathlib import Path
import os

OUT = Path(os.environ.get("VERIF_OUT", "/app/data/verif"))
OUT.mkdir(parents=True, exist_ok=True)

# The include guard lets the testbench be compiled alone or together with
# sync_fifo_sva.sv without defining the checker twice.
SVA = r"""`ifndef SYNC_FIFO_SVA_SV
`define SYNC_FIFO_SVA_SV
module sync_fifo_sva #(
  parameter int DATA_W = 8,
  parameter int DEPTH = 8,
  parameter int CNT_W = $clog2(DEPTH+1)
) (
  input logic              clk, rst_n, wr_en, rd_en,
  input logic [DATA_W-1:0] rd_data,
  input logic              full, empty,
  input logic [CNT_W-1:0]  count
);
  wire do_wr = wr_en && !full;
  wire do_rd = rd_en && !empty;

  ap_reset_state: assert property (@(posedge clk)
    !rst_n |-> (count == '0 && empty && !full));
  ap_empty: assert property (@(posedge clk) disable iff (!rst_n)
    empty == (count == '0));
  ap_full: assert property (@(posedge clk) disable iff (!rst_n)
    full == (count == CNT_W'(DEPTH)));
  ap_range: assert property (@(posedge clk) disable iff (!rst_n)
    count <= CNT_W'(DEPTH));
  ap_write_only: assert property (@(posedge clk) disable iff (!rst_n)
    (do_wr && !do_rd) |=> count == $past(count) + 1'b1);
  ap_read_only: assert property (@(posedge clk) disable iff (!rst_n)
    (do_rd && !do_wr) |=> count == $past(count) - 1'b1);
  ap_both_or_none: assert property (@(posedge clk) disable iff (!rst_n)
    (do_wr == do_rd) |=> $stable(count));
  ap_head_stable: assert property (@(posedge clk) disable iff (!rst_n)
    (!empty && !rd_en) |=> $stable(rd_data));
endmodule
`endif
"""

TB = r"""
module tb_sync_fifo;
  parameter int DATA_W = 8;
  parameter int DEPTH = 8;
  localparam int CNT_W = $clog2(DEPTH+1);

  logic clk = 0;
  logic rst_n = 0;
  logic wr_en = 0, rd_en = 0;
  logic [DATA_W-1:0] wr_data = '0;
  logic [DATA_W-1:0] rd_data;
  logic full, empty;
  logic [CNT_W-1:0] count;

  sync_fifo #(.DATA_W(DATA_W), .DEPTH(DEPTH)) dut (
    .clk(clk), .rst_n(rst_n), .wr_en(wr_en), .wr_data(wr_data),
    .rd_en(rd_en), .rd_data(rd_data), .full(full), .empty(empty), .count(count)
  );

  sync_fifo_sva #(.DATA_W(DATA_W), .DEPTH(DEPTH)) checks_sva (
    .clk(clk), .rst_n(rst_n), .wr_en(wr_en), .rd_en(rd_en),
    .rd_data(rd_data), .full(full), .empty(empty), .count(count)
  );

  always #5 clk = ~clk;

  // Independent scoreboard: a queue that never looks at DUT flags.
  logic [DATA_W-1:0] model[$];
  int checks = 0;
  logic [31:0] rng = 32'h51F0_2026;

  // xorshift32: unsigned, reproducible, and good in the low bits.
  function automatic logic [31:0] rand32();
    logic [31:0] x;
    x = rng;
    x = x ^ (x << 13);
    x = x ^ (x >> 17);
    x = x ^ (x << 5);
    rng = x;
    return x;
  endfunction

  function automatic logic [DATA_W-1:0] rand_word();
    logic [31:0] x;
    x = rand32();
    return DATA_W'(x);
  endfunction

  task automatic check_state(input string when_s);
    if (count !== CNT_W'(model.size()))
      $fatal(1, "%s: count=%0d expected=%0d", when_s, count, model.size());
    if (full !== (model.size() == DEPTH))
      $fatal(1, "%s: full=%b with %0d words", when_s, full, model.size());
    if (empty !== (model.size() == 0))
      $fatal(1, "%s: empty=%b with %0d words", when_s, empty, model.size());
    if (model.size() != 0 && rd_data !== model[0])
      $fatal(1, "%s: rd_data=%h expected=%h", when_s, rd_data, model[0]);
    checks++;
  endtask

  // Drive on the falling edge, check the head BEFORE the accepting rising edge,
  // update the model at that edge, then check the new state after it.
  task automatic cycle(input bit w, input bit r, input logic [DATA_W-1:0] d);
    bit accept_w, accept_r;
    @(negedge clk);
    wr_en = w; rd_en = r; wr_data = d;
    #1;
    check_state("before edge");
    accept_w = w && (model.size() < DEPTH);
    accept_r = r && (model.size() > 0);
    @(posedge clk);
    if (accept_r) void'(model.pop_front());
    if (accept_w) model.push_back(d);
    #1;
    check_state("after edge");
  endtask

  // Asserts reset between clock edges, so a synchronous reset is detected.
  task automatic reset_fifo;
    @(negedge clk);
    wr_en = 0; rd_en = 0; rst_n = 0;
    model.delete();
    #1;
    check_state("async reset");
    repeat (2) @(negedge clk);
    rst_n = 1;
  endtask

  task automatic random_cycle(input bit w, input bit r);
    logic [DATA_W-1:0] d;
    d = rand_word();
    cycle(w, r, d);
  endtask

  task automatic drain;
    while (model.size() > 0) cycle(0, 1, '0);
  endtask

  initial begin
    #1_000_000;
    $fatal(1, "timeout");
  end

  initial begin
    int wr_pct, rd_pct;
    int unsigned phase, wr_draw, rd_draw;
    bit w, r;
    logic [DATA_W-1:0] d;

    reset_fifo();

    // Empty boundary.
    cycle(0, 1, '0);
    cycle(1, 1, DATA_W'('hA5));   // write accepted, read rejected
    drain();

    // Full boundary.
    for (int i = 0; i < DEPTH; i++) cycle(1, 0, DATA_W'(i+1));
    cycle(1, 0, DATA_W'('hEE));   // rejected
    cycle(1, 1, DATA_W'('hDD));   // read accepted, write rejected
    cycle(1, 0, DATA_W'('hCC));   // refill
    cycle(1, 1, DATA_W'('hBB));
    drain();
    cycle(0, 1, '0);

    // Simultaneous read/write while partly occupied, across several wraps.
    for (int i = 0; i < DEPTH/2; i++) random_cycle(1, 0);
    for (int i = 0; i < DEPTH*3; i++) random_cycle(1, 1);
    drain();

    // Pointer wraparound with full-depth bursts.
    repeat (4) begin
      for (int i = 0; i < DEPTH; i++) random_cycle(1, 0);
      drain();
    end

    // Reset with pending data and non-zero pointers.
    for (int i = 0; i <= DEPTH/2; i++) random_cycle(1, 0);
    cycle(0, 1, '0);
    reset_fifo();
    cycle(0, 1, '0);
    cycle(1, 0, DATA_W'('h5A));
    cycle(0, 1, '0);

    // Reset while full.
    for (int i = 0; i < DEPTH; i++) random_cycle(1, 0);
    reset_fifo();
    cycle(1, 0, DATA_W'('h3C));
    cycle(0, 1, '0);

    // 2500 randomized cycles in write-heavy, read-heavy and balanced bursts.
    wr_pct = 50; rd_pct = 50;
    for (int i = 0; i < 2500; i++) begin
      if (i % 40 == 0) begin
        phase = rand32();
        case (phase % 3)
          0:       begin wr_pct = 90; rd_pct = 20; end
          1:       begin wr_pct = 20; rd_pct = 90; end
          default: begin wr_pct = 60; rd_pct = 60; end
        endcase
      end
      wr_draw = rand32();
      rd_draw = rand32();
      d = rand_word();
      w = (wr_draw % 100) < wr_pct;
      r = (rd_draw % 100) < rd_pct;
      cycle(w, r, d);
    end
    drain();

    $display("PASS: sync FIFO DATA_W=%0d DEPTH=%0d checks=%0d", DATA_W, DEPTH, checks);
    $finish;
  end
endmodule
"""

(OUT / "sync_fifo_sva.sv").write_text(SVA)
(OUT / "tb_sync_fifo.sv").write_text(SVA + TB)
(OUT / "README.md").write_text(
    "# FIFO verification artifacts\n\n"
    "- `tb_sync_fifo.sv`: self-contained testbench with scoreboard, boundary, reset, "
    "wraparound and 2500 randomized cycles. It includes the assertions.\n"
    "- `sync_fifo_sva.sv`: the same assertions as a separate file.\n\n"
    "Compile with the supplied `sync_fifo` RTL. Use `-GDATA_W=...` and `-GDEPTH=...` "
    "for other configurations.\n"
)
print(f"Generated verification artifacts in {OUT}")
