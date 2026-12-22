#!/usr/bin/env python3
"""Local grader: score an answer script against the good DUT and broken copies.

This is a local check only. It is not the platform's scoring method.

    python3 verifier/report.py references/gold.py
"""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
RTL = ROOT / "environment" / "rtl" / "sync_fifo.sv"
CONFIGS = [(8, 8), (16, 8), (32, 16)]

# name: (original text, broken text)
MUTANTS = {
    "write when full if reading": ("(wr_en && !full), (", "(wr_en && (!full || rd_en)), ("),
    "write rejected data": ("            case ({", "            if (wr_en && full) mem[wr_ptr] <= wr_data;\n            case ({"),
    "read when empty": ("(rd_en && !empty)})", "rd_en})"),
    "full flag early": ("(count == DEPTH);", "(count >= DEPTH-1);"),
    "empty flag wrong": ("(count == 0);", "(count <= 1);"),
    "synchronous reset": ("posedge clk or negedge rst_n", "posedge clk"),
    "rd_ptr not reset": ("            rd_ptr <= '0;\n", ""),
    "wr_ptr not reset": ("            wr_ptr <= '0;\n", ""),
    "early write wrap": ("wr_ptr <= (wr_ptr == DEPTH-1) ? '0 : wr_ptr + 1'b1;\n                    count",
                         "wr_ptr <= (wr_ptr == DEPTH-2) ? '0 : wr_ptr + 1'b1;\n                    count"),
    "count changes on read+write": ("rd_ptr + 1'b1;\n                end\n                default",
                                    "rd_ptr + 1'b1;\n                    count <= count + 1'b1;\n                end\n                default"),
    "wrong data order": ("rd_data = mem[rd_ptr];", "rd_data = mem[rd_ptr ^ 1'b1];"),
}


def simulate(rtl, tb, build, data_w, depth):
    """Return (passed, log). A compile error stops the run: it is not a detection."""
    compile_cmd = ["verilator", "--binary", "--timing", "--assert", "-Wno-fatal",
                   "--top-module", "tb_sync_fifo", f"-GDATA_W={data_w}", f"-GDEPTH={depth}",
                   str(rtl), str(tb), "-Mdir", str(build)]
    result = subprocess.run(compile_cmd, capture_output=True, text=True)
    if result.returncode:
        sys.exit(f"COMPILE ERROR\n{result.stdout}{result.stderr}")
    try:
        run = subprocess.run([str(build / "Vtb_sync_fifo")], capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        return False, "timeout"
    return run.returncode == 0 and "PASS" in run.stdout, run.stdout + run.stderr


def main():
    answer = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "references" / "gold.py").resolve()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        subprocess.run([sys.executable, str(answer)], check=True,
                       env={**os.environ, "VERIF_OUT": str(tmp / "verif")})
        tb = tmp / "verif" / "tb_sync_fifo.sv"

        for data_w, depth in CONFIGS:
            ok, log = simulate(RTL, tb, tmp / f"good_{data_w}_{depth}", data_w, depth)
            print(f"good DUT DATA_W={data_w} DEPTH={depth}: {'PASS' if ok else 'FAIL'}")
            if not ok:
                print(log)
                print("LOCAL SCORE: 0.00")
                return 1

        source = RTL.read_text()
        caught = 0
        for index, (name, (old, new)) in enumerate(MUTANTS.items()):
            if source.count(old) != 1:
                sys.exit(f"mutant '{name}' does not match the RTL exactly once")
            broken = tmp / f"mutant_{index}.sv"
            broken.write_text(source.replace(old, new))
            ok, _ = simulate(broken, tb, tmp / f"obj_{index}", 8, 8)
            caught += not ok
            print(f"mutant {name:30s} {'MISSED' if ok else 'caught'}")

        print(f"caught {caught}/{len(MUTANTS)}")
        print(f"LOCAL SCORE: {caught / len(MUTANTS):.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
