# Summary & Quiz AI

A Streamlit web app that turns `.pdf` or `.txt` study notes into a concise revision summary, a practice quiz (with an answer key), or both using Gemini (`gemini-helium`).

## Features
- Upload `.pdf` or `.txt` files (warns if the extracted text is under 100 words).
- Choose **Summary**, **Quiz**, or both, with a customizable quiz question count (default: `10`).
- Renders multi-line LaTeX math cleanly on the page.
- Download results as:
  - **`.md`** — raw Markdown + LaTeX
  - **`.txt`** — locally converted Unicode plain text (no extra API call)
  - **`.html`** — standalone styled page rendered with `marked.js` and KaTeX
- Stores generated output in `st.session_state` so switching download formats keeps your result visible.

## Run Locally
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Create a `.env` file in this folder with your API key:
   ```env
   GEMINI_API_KEY=your_api_key_here
   ```
3. Start the app:
   ```bash
   streamlit run app.py
   ```

## Deploy on Streamlit Community Cloud
1. Push this folder to a GitHub repository.
2. Create a new app on [Streamlit Community Cloud](https://share.streamlit.io/) pointing to `app.py`.
3. In **Settings → Secrets**, add:
   ```toml
   GEMINI_API_KEY = "your_api_key_here"
   ```
