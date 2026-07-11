# Streamlit Deployment

Deploy this repo as a single Streamlit app.

## Streamlit Cloud Settings

- **Main file path:** `frontend_streamlit/streamlit_app.py`
- **Python:** pinned by `runtime.txt` to Python 3.11
- **Runtime:** leave `CAMPUSOS_API_URL` unset, or set it to `local`

## Secrets

In Streamlit Cloud, open **App settings -> Secrets** and add:

```toml
GROQ_API_KEY = "your_groq_key"
TAVILY_API_KEY = "your_tavily_key_optional"
CAMPUSOS_DEMO_MODE = "false"
CAMPUSOS_API_URL = "local"
```

Use `CAMPUSOS_DEMO_MODE = "true"` for a no-key demo.

Users can choose the Groq model from the app sidebar. To customize the list, add:

```toml
GROQ_MODEL_OPTIONS = "llama-3.1-8b-instant,llama3-8b-8192,gemma2-9b-it,mixtral-8x7b-32768,llama-3.3-70b-versatile"
```

## Local Run

```powershell
pip install -r requirements.txt
streamlit run frontend_streamlit/streamlit_app.py
```

To use a separately hosted FastAPI backend instead of local Streamlit execution, set `CAMPUSOS_API_URL` to the backend URL.
