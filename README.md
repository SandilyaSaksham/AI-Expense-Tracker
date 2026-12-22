# AI Expense Tracker
Python + SQL (SQLAlchemy) + Claude AI + Streamlit

## Local run
    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    export ANTHROPIC_API_KEY="sk-ant-..."                # Windows: set ANTHROPIC_API_KEY=...
    streamlit run app.py

## API key optional
Bina key ke bhi sab features chalte hain (local rule-based parser + insights).
Key daalne par (`ANTHROPIC_API_KEY`) Claude AI automatically use hota hai.
