"""A synthetic statement and an offline reader for its labelled text format."""
from io import BytesIO
import re

from pypdf import PdfReader
from reportlab.pdfgen.canvas import Canvas

from models import LoanOffer


def sample_pdf():
    buf = BytesIO()
    pdf = Canvas(buf, pagesize=(595, 842))
    pdf.setTitle("LoanLens | Synthetic Key Facts Statement")
    pdf.setFillColorRGB(.06, .23, .25)
    pdf.rect(0, 682, 595, 160, fill=1, stroke=0)
    pdf.setFillColorRGB(1, 1, 1)
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(44, 790, "LoanLens AI     /     DEMO")
    pdf.setFont("Helvetica-Bold", 26)
    pdf.drawString(44, 730, "Key Facts Statement")
    pdf.setFillColorRGB(.06, .23, .25)
    pdf.setFont("Helvetica", 12)
    pdf.drawString(44, 640, "Fictional example for testing only. All amounts in Indian rupees.")
    for i, line in enumerate([
        "Lender: Sample Finance", "Principal: 100000", "Annual rate: 10.5%",
        "Tenure months: 12", "Processing fee: 5000", "GST: 900",
        "Late payment: INR 350 per missed instalment", "Prepayment: 2% of outstanding principal",
        "Documents: Identity proof, Address proof, Income statement",
        "Clause: Processing fee and GST are deducted before disbursal.",
    ]):
        y = 580 - 46 * i
        pdf.setStrokeColorRGB(.82, .88, .88)
        pdf.line(44, y - 15, 551, y - 15)
        pdf.drawString(44, y, line)
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(44, 65, "SAMPLE ONLY    /    No lender affiliation or credit offer")
    pdf.save()
    return buf.getvalue()


def read_local(data):
    if len(data) > 5_000_000 or not data.startswith(b"%PDF"):
        raise ValueError("Invalid PDF")
    reader = PdfReader(BytesIO(data))
    if reader.is_encrypted or len(reader.pages) > 6:
        raise ValueError("Unsupported statement")
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    def field(label):
        match = re.search(r"^" + label + r":[ \t]*(.+)$", text, re.I | re.M)
        return match.group(1).strip() if match else None

    terms = dict(principal=field("Principal"), annual_rate=(field("Annual rate") or "").rstrip("%"),
                 tenure_months=field("Tenure months"), processing_fee=field("Processing fee"),
                 gst=field("GST"))
    if not all(terms.values()):
        raise ValueError("Unrecognised layout")
    return LoanOffer(**terms, lender=field("Lender"), late_payment_charge=field("Late payment"),
                     prepayment_charge=field("Prepayment"), source_clause=field("Clause"),
                     required_docs=[s.strip() for s in (field("Documents") or "").split(",") if s.strip()],
                     red_flags=["Check the upfront deductions and any early repayment charge."])
