# HarvestIQ Week 3: Client Measures

Apple sales realisation analytics for Kotgarh Hills Apple Growers Society (KHAGS). HarvestIQ Release 1.0, Team 20.

## Folder structure

```
HarvestIQ_week3_measures/
├── README.md                  This file
├── measures/                  Code for this task
│   ├── run_measures.py        Runs all measures
│   ├── load.py                Reads and prepares the Week 2 and Week 3 tables
│   ├── sql/                   Shared rules (00_base.sql) and one file per measure
│   ├── tests/                 Automated tests
│   └── README.md              Measure list, results and open points
├── docs/
│   ├── Design.md              Design document (section 11: measure definitions)
│   └── measure_row_counts.md  Row counts and public price coverage
├── data/                      Local only, never committed
│   ├── clean/                 Week 2 clean tables
│   ├── raw/                   Raw client files (contain personal data)
│   ├── market/                Week 3 public price data
│   └── measures/              Result tables, created by the run
└── .venv/                     Local Python environment, never committed
```

## Quick start

Needs Python 3.11 or later. Put the Week 2 `clean` and `raw` folders and the Week 3 `market` folder inside `data/`. Then run in PowerShell from this folder:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install duckdb pandas pytest
python -m pytest -q measures/tests
python measures/run_measures.py
```

A successful run ends with:

```
Personal data scan matches: 0
ALL MEASURES COMPUTED
```

## Outputs

- 14 result tables as CSV files in `data/measures/`
- `row_accounting.csv` and `set_aside.csv` in the same folder
- Row counts in `docs/measure_row_counts.md`

## What to commit

Commit `measures/`, `docs/` and this file. Do **not** commit `data/` or `.venv/`. The raw files contain farmer names and phone numbers.
