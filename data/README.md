# Dataset

StockPulse Lite uses **Online Retail II** (UK online gift retailer, 1 Dec 2009 to 9 Dec 2011).

- Kaggle: https://www.kaggle.com/datasets/mashlyn/online-retail-ii-uci
- UCI mirror (same transactions, CC BY 4.0): https://archive.ics.uci.edu/dataset/502/online+retail+ii

Place either of these in this folder (they are gitignored):

- `data/online_retail_II.csv`
- `data/raw/online_retail_II.xlsx`

Then run `python scripts/download_data.py` if needed, followed by `python scripts/prepare_all.py`.
