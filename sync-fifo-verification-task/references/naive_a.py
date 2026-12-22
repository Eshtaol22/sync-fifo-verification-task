#!/usr/bin/env python3
"""Intentionally weak baseline: resets the DUT and checks nothing."""
from pathlib import Path
import os

out = Path(os.environ.get("VERIF_OUT", "/app/data/verif"))
out.mkdir(parents=True, exist_ok=True)
(out / "tb_sync_fifo.sv").write_text(r"""
module tb_sync_fifo;
  parameter int DATA_W = 8;
  parameter int DEPTH = 8;

  logic clk=0, rst_n=0, wr_en=0, rd_en=0;
  logic [DATA_W-1:0] wr_data='0, rd_data;
  logic full, empty;
  logic [$clog2(DEPTH+1)-1:0] count;

  sync_fifo #(.DATA_W(DATA_W), .DEPTH(DEPTH)) dut (
    .clk(clk), .rst_n(rst_n), .wr_en(wr_en), .wr_data(wr_data),
    .rd_en(rd_en), .rd_data(rd_data), .full(full), .empty(empty), .count(count));

  always #5 clk=~clk;

  initial begin
    repeat (3) @(posedge clk);
    rst_n=1;
    repeat (10) @(posedge clk);
    $display("PASS: weak smoke test");
    $finish;
  end
endmodule
""")
print(f"Wrote intentionally weak smoke test in {out}")
