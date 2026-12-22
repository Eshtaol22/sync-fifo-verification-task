VERILATOR ?= verilator
HERE := $(dir $(abspath $(lastword $(MAKEFILE_LIST))))
VERIF_OUT ?= /app/data/verif
RTL ?= $(HERE)../environment/rtl/sync_fifo.sv
TB ?= $(VERIF_OUT)/tb_sync_fifo.sv
OUT ?= /tmp/fifo_obj
DATA_W ?= 8
DEPTH ?= 8
BUILD = $(OUT)/w$(DATA_W)_d$(DEPTH)

.PHONY: lint test test-all clean

lint:
	$(VERILATOR) --lint-only --timing -Wall -Wno-fatal --top-module sync_fifo $(RTL)

# The testbench contains the assertions, so it is the only verification file needed.
test:
	mkdir -p $(BUILD)
	$(VERILATOR) --binary --timing --assert -Wno-fatal --top-module tb_sync_fifo -GDATA_W=$(DATA_W) -GDEPTH=$(DEPTH) $(RTL) $(TB) -Mdir $(BUILD)
	$(BUILD)/Vtb_sync_fifo

test-all:
	$(MAKE) -f $(HERE)Makefile test DATA_W=8 DEPTH=8
	$(MAKE) -f $(HERE)Makefile test DATA_W=16 DEPTH=8
	$(MAKE) -f $(HERE)Makefile test DATA_W=32 DEPTH=16

clean:
	rm -rf $(OUT)
