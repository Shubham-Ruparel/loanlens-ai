# loanlens-ai
Spam-free Agentic AI loan matcher, CIBIL/card/BNPL health tracker & multilingual doc-checklist copilot.

## Run
    pip install -r requirements.txt
    cp .env.example .env      # then add your Gemini key
    streamlit run app.py

## Files
- app.py: screens
- logic.py: EMI, APR, payoff, affordability
- agent.py: Gemini extraction and chat
- models.py: data shapes

Use sample documents only on the Gemini free tier.
