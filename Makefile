
# make run ALG="$alg" IMG=data/demo/test.png
PYTHON ?= .venv/bin/python
IMG ?= data/demo/test.png
ALG ?= msr
GAMMA ?= 0.5
SIGMA ?= 30

.PHONY: run
run:
	"$(PYTHON)" main.py --input "$(IMG)" --algorithm "$(ALG)" --gamma "$(GAMMA)" \
	--sigma "$(SIGMA)" --output "build/$(ALG)"
