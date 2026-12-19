# Run from the project root with the Ubuntu virtual environment prepared.
PYTHON ?= .venv/bin/python
IMG ?= data/demo/test.png
ALG ?= msr
PARAMS ?= config/algorithms.json
CONFIG ?=
TUNED ?= $(TUNE_OUT)/best_config.json
GAMMA ?=
SIGMA ?=
target ?=

TB_DIR ?= data/testbench/tm_died
TB_OUT ?= build/testbench
TB_ALGS ?= gamma clahe ssr msr improved
TB_MAX_SIDE ?= 1280
TB_LIMIT ?= 0

LOL_ROOT ?= data/testbench/lol_v1_10
EVAL_LOW ?= $(LOL_ROOT)/low
EVAL_HIGH ?= $(LOL_ROOT)/high
DEV_LOW ?= $(LOL_ROOT)/low
DEV_HIGH ?= $(LOL_ROOT)/high
SPLIT_MANIFEST ?= $(LOL_ROOT)/manifest.json
EVAL_SPLIT ?= $(if $(strip $(target)),all,test)
DEV_SPLIT ?= $(if $(strip $(target)),all,dev)
EVAL_OUT ?= build/evaluation
ABL_OUT ?= build/ablation
TUNE_OUT ?= build/tuning
EVAL_LIMIT ?= 0
TUNE_LIMIT ?= 0
EVAL_EXAMPLES ?= 3
EVAL_ARGS ?=

ACTIVE_CONFIG = $(if $(strip $(CONFIG)),$(CONFIG),$(PARAMS))
EXPERIMENT_CONFIG = $(if $(strip $(CONFIG)),$(CONFIG),$(if $(wildcard $(TUNED)),$(TUNED),$(PARAMS)))
BASELINE_ARGS = $(if $(strip $(GAMMA)),--gamma "$(GAMMA)",) $(if $(strip $(SIGMA)),--sigma "$(SIGMA)",)
TARGET_ARG = $(if $(strip $(target)),--input-target "$(target)",)
MANIFEST_ARG = $(if $(strip $(target)),,$(if $(strip $(SPLIT_MANIFEST)),--split-manifest "$(SPLIT_MANIFEST)",))
COMMON_ARGS = $(BASELINE_ARGS) $(TARGET_ARG)

# Configure each command's default images here. Accept a directory, a file,
# or comma-separated filenames. A command-line target=... overrides these.
TB_TARGET ?= $(TB_DIR)
# Basenames resolve under DEV_LOW (tune) or EVAL_LOW (eval/ablation).
# Defaults match manifest.json: 3 development pairs and 7 test pairs.
TUNE_TARGET ?= 1.png,55.png,493.png
EVAL_TARGET ?= 22.png,23.png,79.png,111.png,146.png,547.png,778.png
ABL_TARGET ?= 22.png,23.png,79.png,111.png,146.png,547.png,778.png

.PHONY: run tb eval evaluate ablation tune apply

run:
	"$(PYTHON)" -m src.main --input "$(IMG)" --algorithm "$(ALG)" --config "$(ACTIVE_CONFIG)" \
	$(BASELINE_ARGS) --output "build/$(ALG)"

tb: target = $(TB_TARGET)
tb:
	"$(PYTHON)" -m src.testbench --input-dir "$(TB_DIR)" --output "$(TB_OUT)" \
	--algorithms $(TB_ALGS) --max-side "$(TB_MAX_SIDE)" --limit "$(TB_LIMIT)" \
	--config "$(ACTIVE_CONFIG)" $(BASELINE_ARGS) $(TARGET_ARG)

eval: target = $(EVAL_TARGET)
eval:
	@echo "Parameters: $(EXPERIMENT_CONFIG)"
	"$(PYTHON)" -m src.evaluate --mode compare --low "$(EVAL_LOW)" --high "$(EVAL_HIGH)" \
	--output "$(EVAL_OUT)" --limit "$(EVAL_LIMIT)" --examples "$(EVAL_EXAMPLES)" \
	--split "$(EVAL_SPLIT)" --config "$(EXPERIMENT_CONFIG)" $(MANIFEST_ARG) $(COMMON_ARGS) $(EVAL_ARGS)

evaluate: eval

ablation: target = $(ABL_TARGET)
ablation:
	@echo "Parameters: $(EXPERIMENT_CONFIG)"
	"$(PYTHON)" -m src.evaluate --mode ablation --low "$(EVAL_LOW)" --high "$(EVAL_HIGH)" \
	--output "$(ABL_OUT)" --limit "$(EVAL_LIMIT)" --examples "$(EVAL_EXAMPLES)" \
	--split "$(EVAL_SPLIT)" --config "$(EXPERIMENT_CONFIG)" $(MANIFEST_ARG) $(COMMON_ARGS) $(EVAL_ARGS)

tune: target = $(TUNE_TARGET)
tune:
	"$(PYTHON)" -m src.evaluate --mode tune --low "$(DEV_LOW)" --high "$(DEV_HIGH)" \
	--output "$(TUNE_OUT)" --limit "$(TUNE_LIMIT)" --examples 0 \
	--split "$(DEV_SPLIT)" --config "$(ACTIVE_CONFIG)" $(MANIFEST_ARG) $(COMMON_ARGS) $(EVAL_ARGS)

apply:
	"$(PYTHON)" -m src.parameters apply --source "$(TUNED)" --destination "$(PARAMS)"
