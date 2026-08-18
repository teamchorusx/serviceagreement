# Chorus Agreement PDF Renderer

Fills the real Ceramic Coating Service Agreement AcroForm and stamps signatures.
Output is pixel-identical to the template.

## Endpoints
- `GET /health` -> `{"ok": true}`
- `POST /render` (header `X-PDF-Secret: <secret>`) -> `{"pdf_base64": "..."}`

## Deploy free on Render
1. Push this folder to a GitHub repo.
2. Render -> New -> Web Service -> pick the repo. It auto-detects render.yaml.
3. Set env var PDF_SERVICE_SECRET to a long random string.
4. Deploy. Your URL is https://<name>.onrender.com
5. Store in Supabase secrets: PDF_SERVICE_URL=https://<name>.onrender.com and PDF_SERVICE_SECRET=<same secret>

Note: free tier sleeps after ~15 min idle; first call cold-starts ~30-50s.
Hit GET /health on a schedule to keep it warm if needed.

## Local run
    pip install -r requirements.txt
    PDF_SERVICE_SECRET=dev uvicorn app:app --reload
