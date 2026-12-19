# Run from the project root with the Ubuntu virtual environment prepared.
PYTHON ?= .venv/bin/python
IMG ?= data/demo/test.png
ALG ?= msr
GAMMA ?= 0.5
SIGMA ?= 30

TB_DIR ?= data/testbench/tm_died
TB_OUT ?= build/testbench
TB_ALGS ?= gamma clahe ssr msr improved
TB_MAX_SIDE ?= 1280
TB_LIMIT ?= 0

.PHONY: run testbench tb
run:
	"$(PYTHON)" -m src.main --input "$(IMG)" --algorithm "$(ALG)" --gamma "$(GAMMA)" \
	--sigma "$(SIGMA)" --output "build/$(ALG)"

testbench:
	"$(PYTHON)" -m src.testbench --input-dir "$(TB_DIR)" --output "$(TB_OUT)" \
	--algorithms $(TB_ALGS) --max-side "$(TB_MAX_SIDE)" --limit "$(TB_LIMIT)" \
	--gamma "$(GAMMA)" --sigma "$(SIGMA)"

tb: testbench
