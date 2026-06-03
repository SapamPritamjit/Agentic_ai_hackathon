"""
Legacy mock API (demo stubs only).

For production and hackathon demos, run the real backend:

    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

Then Streamlit:

    streamlit run frontend_streamlit/streamlit_app.py
"""

if __name__ == "__main__":
    print("Use: uvicorn app.main:app --reload --port 8000")
    print("Mock server removed — connect Streamlit to app.main instead.")
