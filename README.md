# TalentScout — Hiring Assistant (Full Project)

This repository contains a complete, ready-to-run hiring assistant chatbot built with Streamlit.

## Features
- Streamlit frontend for conversational flow and candidate data collection.
- LLM-backed question generation with fallback.
- Sentiment analysis (TextBlob or optional HF sentiment model).
- Multilingual support via deep-translator.
- Admin panel to review candidate answers, mark pass/hold/fail, and export CSVs.
- Local SQLite storage.

## Run locally
1. Create virtualenv and activate.
2. pip install -r requirements.txt
3. streamlit run app.py

## Notes
- To enable OpenAI: set OPENAI_API_KEY and OPENAI_MODEL.
- To enable HF generation/sentiment: set HF_MODEL and HF_SENTIMENT_MODEL and install torch.
