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

LOL_ROOT ?= data/testbench/lol_v1_10
EVAL_LOW ?= $(LOL_ROOT)/low
EVAL_HIGH ?= $(LOL_ROOT)/high
DEV_LOW ?= $(LOL_ROOT)/low
DEV_HIGH ?= $(LOL_ROOT)/high
SPLIT_MANIFEST ?= $(LOL_ROOT)/manifest.json
EVAL_SPLIT ?= test
DEV_SPLIT ?= dev
EVAL_OUT ?= build/evaluation
ABL_OUT ?= build/ablation
TUNE_OUT ?= build/tuning
EVAL_LIMIT ?= 0
TUNE_LIMIT ?= 0
EVAL_EXAMPLES ?= 3
CONFIG ?=
EVAL_ARGS ?=
CONFIG_ARG = $(if $(CONFIG),--config "$(CONFIG)",)
SPLIT_ARG = $(if $(SPLIT_MANIFEST),--split-manifest "$(SPLIT_MANIFEST)",)
EVAL_COMMON = --gamma "$(GAMMA)" --sigma "$(SIGMA)" $(CONFIG_ARG) $(SPLIT_ARG) $(EVAL_ARGS)

.PHONY: data-lol check-lol evaluate eval ablation tune test
check-lol:
	"$(PYTHON)" -m src.prepare_lol --root "$(LOL_ROOT)"

data-lol: check-lol

evaluate:
	"$(PYTHON)" -m src.evaluate --mode compare --low "$(EVAL_LOW)" --high "$(EVAL_HIGH)" \
	--output "$(EVAL_OUT)" --limit "$(EVAL_LIMIT)" --examples "$(EVAL_EXAMPLES)" --split "$(EVAL_SPLIT)" $(EVAL_COMMON)

eval: evaluate

ablation:
	"$(PYTHON)" -m src.evaluate --mode ablation --low "$(EVAL_LOW)" --high "$(EVAL_HIGH)" \
	--output "$(ABL_OUT)" --limit "$(EVAL_LIMIT)" --examples "$(EVAL_EXAMPLES)" --split "$(EVAL_SPLIT)" $(EVAL_COMMON)

tune:
	"$(PYTHON)" -m src.evaluate --mode tune --low "$(DEV_LOW)" --high "$(DEV_HIGH)" \
	--output "$(TUNE_OUT)" --limit "$(TUNE_LIMIT)" --examples 0 --split "$(DEV_SPLIT)" $(EVAL_COMMON)

test:
	"$(PYTHON)" -m unittest discover -s tests -v
