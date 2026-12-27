# Zippto Night Owl: are late-night orders making or losing money?

**Answer:** Night orders (00:00 to 04:00 IST) lose Rs 21.52 per order since launch. Day orders earn Rs 97.17.

## Links
- Dashboard: https://zippto-night-owl-e9ksbezd7nf8hklyedgrax.streamlit.app/
- Report and CFO memo: https://docs.google.com/document/d/1AZwCTlfm23PhRzc8VIlmJ1vEI4FVmfyXGl8-lhkgmJ8/edit?usp=sharing

## Files
| File | What it does |
|---|---|
| `zippto_analysis.ipynb` | Data cleaning, unit economics, 12 answers, experiment and final plan |
| `app.py` | Streamlit dashboard |
| `data/app_orders.parquet` | Cleaned orders used by the dashboard |
| `requirements.txt` | Packages needed by the dashboard |

## How to run
1. Open `zippto_analysis.ipynb` in Google Colab.
2. Choose Runtime, then Run all.
3. Upload the dataset zip when asked.

## Recommended plan (estimate, not tested)
- 2 night stores per city instead of 4
- Bengaluru and Mumbai: free delivery
- Gurugram and Hyderabad: Rs 15 fee and no discount
- Optional Rs 15 express, and packaging only where needed
- A/B test the discount in Bengaluru and Mumbai

## Use of AI
An AI assistant (Claude) helped write the code, run calculations. The final decisions are mine.
