# Atajo opcional para Linux/macOS. En Windows usa:  python run.py <orden>
PY ?= python3
.PHONY: run quick solve test instances bench analyze clean
run:       ; $(PY) run.py run
quick:     ; $(PY) run.py quick
test:      ; $(PY) run.py test
instances: ; $(PY) run.py instances
bench:     ; $(PY) run.py bench
analyze:   ; $(PY) run.py analyze
clean:     ; $(PY) run.py clean
INSTANCE ?= instances/city_N15.json
solve:     ; $(PY) run.py solve --instance $(INSTANCE)
