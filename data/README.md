# Data

Place dataset files here. The repo expects (but does **not** require) the
**US Accidents (2016–2023)** dataset from Kaggle:

- https://www.kaggle.com/datasets/sobhanmoosavi/us-accidents

After downloading, drop the CSV at:

```
data/raw/us_accidents.csv
```

The streaming producer (`backend/app/streaming/producer.py`) and the seed
script (`backend/scripts/seed_data.py`) will both detect the file
automatically and fall back to the **synthetic event generator**
(`backend/app/etl/synthetic.py`) if the CSV is missing — so the entire
platform runs end-to-end out-of-the-box without any external download.

## Folder layout

```
data/
├── raw/             # original CSV(s) — git-ignored
└── processed/       # cleaned parquet/feather files — git-ignored
```
