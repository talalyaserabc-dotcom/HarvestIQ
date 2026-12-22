# make ingest ZIP=path/to/KHAGS_apple_pattis_Dec25_Nov26.zip
ZIP ?= KHAGS_apple_pattis_Dec25_Nov26.zip
ingest:
	python -m pipeline.ingest --zip "$(ZIP)"
scan:
	python scripts/pii_scan.py --raw "$(ZIP)" --scan data/clean logs docs .
test:
	python -m pytest -q
