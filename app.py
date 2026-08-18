"""
app.py — Chorus Service Agreement PDF renderer (FastAPI).

POST /render with header  X-PDF-Secret: <PDF_SERVICE_SECRET>
Body: {
  "payload": { ...acroform field values... },
  "customer_signature": "<base64 png | typed name>", "customer_sig_method": "drawn|typed",
  "rep_signature": "...", "rep_sig_method": "drawn|typed",
  "customer_date": "08/18/2026", "rep_date": "08/18/2026"
}
Returns: { "pdf_base64": "..." }

GET /health -> {"ok": true}   (for uptime pings)
"""
import os
import base64
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any

from agreement_layout import build_agreement_pdf

app = FastAPI(title="Chorus Agreement Renderer")
SECRET = os.environ.get("PDF_SERVICE_SECRET", "")


class RenderReq(BaseModel):
    payload: Dict[str, Any]
    customer_signature: Optional[str] = None
    customer_sig_method: Optional[str] = None
    rep_signature: Optional[str] = None
    rep_sig_method: Optional[str] = None
    customer_date: Optional[str] = None
    rep_date: Optional[str] = None


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/render")
def render(req: RenderReq, x_pdf_secret: str = Header(default="")):
    if not SECRET or x_pdf_secret != SECRET:
        raise HTTPException(status_code=401, detail="unauthorized")
    try:
        pdf = build_agreement_pdf(
            fields=req.payload,
            customer_signature=req.customer_signature,
            customer_sig_method=req.customer_sig_method,
            rep_signature=req.rep_signature,
            rep_sig_method=req.rep_sig_method,
            customer_date=req.customer_date,
            rep_date=req.rep_date,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"render failed: {e}")
    return {"pdf_base64": base64.b64encode(pdf).decode()}
