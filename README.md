# Zippto Night Owl: are late-night orders making or losing money?

- **What it does:** cleans 340k raw order rows, answers the 12 questions, builds per-order margin and reads out the free-delivery experiment. Night orders lose ₹21.52 each.
- **How it's built:** DuckDB SQL (`sql/`), Python for statistics (`analysis.py`), Streamlit dashboard (`app.py`).
- **What next:** test ₹15 vs ₹25 night fees, and 2 night stores each in Gurugram and Hyderabad.

Report with CFO memo and all answers: [report.pdf](report.pdf)

Live dashboard: https://zippto-nighttowl.streamlit.app/

## Run
Download the dataset and put its CSV and JSON files in `raw/`, then:

    pip install -r requirements.txt reportlab
    python analysis.py      # builds data/, prints every number
    python make_report.py   # builds report.pdf (needs DejaVu fonts)
    streamlit run app.py
