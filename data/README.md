# Data

| Path | Committed | What it is |
|---|---|---|
| `raw/` | no | Building Data Genome Project 2 files from Kaggle (`python -m backend.scripts.fetch_data`) |
| `processed/` | no | Derived tables, including the 100,000-row x 59-column classification table |
| `sample_inputs.csv` | yes | One held-out record with the 54 model features and no target column |
| `sample_request.json` | yes | Left over from the earlier 300-feature demo; not used by the current API |

The source data are public (Miller et al. 2020, https://doi.org/10.1038/s41597-020-00712-x).
