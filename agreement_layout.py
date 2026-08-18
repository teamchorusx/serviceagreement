"""
agreement_layout.py — renders the signed Chorus Service Agreement.

Strategy: the uploaded agreement PDF is a fillable AcroForm. We fill its
text/checkbox fields with the submitted values, then overlay the drawn-signature
images (or typed names) and dates onto the page-5 signature lines. This fills the
REAL document, so output is pixel-identical to the template — no layout rebuild.

The blank template ships alongside this file as agreement_template.pdf.
"""
import io
import os
import base64
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "agreement_template.pdf")
FONT = os.path.join(HERE, "IBMPlexMono-Regular.ttf")
PAGE_H = 792.0

try:
    pdfmetrics.registerFont(TTFont("PlexMono", FONT))
    _FONT = "PlexMono"
except Exception:
    _FONT = "Courier"

# Text fields that are checkboxes in the AcroForm (value "Yes"/"" -> /Yes//Off)
CHECKBOX_FIELDS = {
    "cond_factory_paint", "cond_repaint", "cond_ppf", "cond_wrap",
    "cond_prior_coating", "cond_damage", "photo_condition_consent",
    "photo_marketing_consent", "svc_wash", "svc_decon", "svc_correction",
    "svc_panel_prep", "svc_body_coating", "svc_windshield", "svc_wheels",
    "svc_other",
}

# Page-5 signature stamp anchors (bottom-origin PDF coords). x0, baseline_y, max_w, max_h
SIG_ANCHORS = {
    "customer": {"page": 4, "x": 60, "y": 162, "w": 240, "h": 34, "date_x": 340, "date_y": 150.7},
    "chorus_rep": {"page": 4, "x": 60, "y": 115, "w": 240, "h": 34, "date_x": 340, "date_y": 104.7},
}


def _as_checkbox(v):
    if isinstance(v, bool):
        return "/Yes" if v else "/Off"
    if str(v).strip().lower() in ("yes", "true", "1", "on", "x", "checked"):
        return "/Yes"
    return "/Off"


def _decode_png(data_uri_or_b64):
    """Accept a data URI or bare base64 -> raw PNG bytes."""
    s = data_uri_or_b64
    if "," in s and s.strip().startswith("data:"):
        s = s.split(",", 1)[1]
    return base64.b64decode(s)


def build_agreement_pdf(fields,
                        customer_signature=None, customer_sig_method=None,
                        rep_signature=None, rep_sig_method=None,
                        customer_date=None, rep_date=None):
    """
    fields: dict of AcroForm field name -> value (text fields as strings,
            checkbox fields as bool/"Yes"). Missing fields are left blank.
    *_signature: base64 PNG (method 'drawn') or a plain name string (method 'typed').
    Returns: bytes of the finished PDF.
    """
    reader = PdfReader(TEMPLATE)
    writer = PdfWriter()
    writer.append(reader)

    # --- 1) fill AcroForm fields page by page ---
    text_values = {}
    checkbox_values = {}
    for k, v in (fields or {}).items():
        if k in CHECKBOX_FIELDS:
            checkbox_values[k] = _as_checkbox(v)
        else:
            text_values[k] = "" if v is None else str(v)

    for page in writer.pages:
        if page.get("/Annots"):
            if text_values:
                writer.update_page_form_field_values(page, text_values)
            if checkbox_values:
                writer.update_page_form_field_values(page, checkbox_values)

    # keep field values visible in all viewers
    try:
        writer.set_need_appearances_writer(True)
    except Exception:
        pass

    # --- 2) overlay signatures + dates onto page 5 ---
    overlay_targets = {}  # page_index -> list of draw ops

    def _add(role, sig, method, date_str):
        if not sig and not date_str:
            return
        a = SIG_ANCHORS[role]
        overlay_targets.setdefault(a["page"], []).append((a, sig, method, date_str))

    _add("customer", customer_signature, customer_sig_method, customer_date)
    _add("chorus_rep", rep_signature, rep_sig_method, rep_date)

    if overlay_targets:
        base = io.BytesIO()
        writer.write(base)
        base.seek(0)
        r2 = PdfReader(base)
        w2 = PdfWriter()
        w2.append(r2)
        for pidx, ops in overlay_targets.items():
            page = w2.pages[pidx]
            pw = float(page.mediabox.width)
            ph = float(page.mediabox.height)
            buf = io.BytesIO()
            c = canvas.Canvas(buf, pagesize=(pw, ph))
            for (a, sig, method, date_str) in ops:
                if sig and (method or "").lower() == "drawn":
                    try:
                        img = io.BytesIO(_decode_png(sig))
                        from reportlab.lib.utils import ImageReader
                        ir = ImageReader(img)
                        iw, ih = ir.getSize()
                        scale = min(a["w"] / iw, a["h"] / ih)
                        c.drawImage(ir, a["x"], a["y"], width=iw * scale,
                                    height=ih * scale, mask="auto",
                                    preserveAspectRatio=True)
                    except Exception:
                        pass
                elif sig:  # typed
                    c.setFont(_FONT, 13)
                    c.setFillColorRGB(0.067, 0.067, 0.067)
                    c.drawString(a["x"], a["y"] + 6, str(sig))
                if date_str:
                    c.setFont(_FONT, 9)
                    c.setFillColorRGB(0.067, 0.067, 0.067)
                    c.drawString(a["date_x"], a["date_y"], str(date_str))
            c.save()
            buf.seek(0)
            page.merge_page(PdfReader(buf).pages[0])
        try:
            w2.set_need_appearances_writer(True)
        except Exception:
            pass
        out = io.BytesIO()
        w2.write(out)
        return out.getvalue()

    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()
