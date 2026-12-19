
# make run ALG="$alg" IMG=data/demo/test.png
PYTHON ?= .venv/bin/python
IMG ?= data/demo/test.png
ALG ?= msr
GAMMA ?= 0.5
SIGMA ?= 30
TM_DIED_REPO ?= AwAwWang/tm-died-testbench

.PHONY: run
run:
	"$(PYTHON)" -m src.main --input "$(IMG)" --algorithm "$(ALG)" --gamma "$(GAMMA)" \
	--sigma "$(SIGMA)" --output "build/$(ALG)"
