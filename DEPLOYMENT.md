# Deployment guide

## Local run

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # Windows PowerShell: Copy-Item .env.example .env
streamlit run app.py
```

## Docker

```bash
docker build -t policy-contract-rag .
docker run --rm -p 8501:8501 --env-file .env policy-contract-rag
```

Open `http://localhost:8501`.

## Public GitHub repository

1. Create a new repository on GitHub and set visibility to **Public** (only after confirming there are no private documents or secrets in the project).
2. From this project folder run:

```bash
git init
git add .
git status --short
git commit -m "Build citation-grounded policy RAG app"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/policy-contract-rag.git
git push -u origin main
```

3. Replace `YOUR_USERNAME` with your GitHub username. The public repository URL will be `https://github.com/YOUR_USERNAME/policy-contract-rag`.
4. Verify the repository opens in a private/incognito browser window.

Do not claim a public GitHub URL until the repository has actually been created and verified. Never commit `.env`, private PDFs, tokens, or credentials.

## Streamlit Community Cloud (optional)

- Push the project to a public GitHub repository.
- Create a Streamlit Community Cloud app and select `app.py` as the entry point.
- Configure non-secret settings in the platform settings or environment. If secrets are required in future, use the platform's secrets manager, never source code.
- The embedding model downloads on first startup, so initial deployment can take longer and requires sufficient memory.
- Do not upload confidential company or employee documents to a public demo.
