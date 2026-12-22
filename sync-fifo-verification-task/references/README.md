# Reference answers

`gold.py` is the correct answer source. It writes `tb_sync_fifo.sv` (primary artifact, assertions included), `sync_fifo_sva.sv` and `README.md` into `VERIF_OUT` (default `/app/data/verif`).

`naive_a.py` is an intentionally weak baseline. It writes only `tb_sync_fifo.sv`, which compiles and passes but checks nothing.
