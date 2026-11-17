import os
import html as html_module
import httpx
from dotenv import load_dotenv

load_dotenv()

RESEND_API_KEY = os.getenv("RESEND_API_KEY")
RESEND_URL = "https://api.resend.com/emails"
FROM_ADDRESS = os.getenv("RESEND_FROM_ADDRESS", "onboarding@resend.dev")
FROM_NAME = os.getenv("RESEND_FROM_NAME", "AI Assistant")

def _e(v) -> str:
    if v is None:
        return ""
    return html_module.escape(str(v))

def send_lead_alert(clinic_email, lead_data):
    if not RESEND_API_KEY:
        print("❌ RESEND_API_KEY not set")
        return False

    name = _e(lead_data.get("name", "Unknown"))
    treatment = _e(lead_data.get("treatment") or "Not specified")
    contact = _e(lead_data.get("phone") or lead_data.get("email") or "")
    contact_type = "Phone" if lead_data.get("phone") else "Email"
    time = _e(lead_data.get("preferred_time", ""))
    urgency = _e(lead_data.get("patient_type", ""))
    created = _e(lead_data.get("created_at", ""))
    note = _e(lead_data.get("note", ""))

    # Truncate user-controlled parts of the subject to avoid header issues
    subj_name = (lead_data.get("name") or "Unknown")[:80]
    subj_treat = (lead_data.get("treatment") or "Not specified")[:80]
    subject = f"🦷 New Lead: {subj_name} - {subj_treat}"

    # Conditionally render the note row with safe wrapping
    note_html = ""
    if note:
        note_html = f'<tr><td style="padding:10px 0;color:#888;"><strong>Note</strong></td><td style="padding:10px 0;color:#111;font-style:italic;word-break:break-word;">{note}</td></tr>'

    html = f"""
    <div style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;max-width:560px;margin:0 auto;padding:0;background:#f4f4f4;">
      <div style="background:#1A1A1A;padding:24px 20px;text-align:center;border-radius:12px 12px 0 0;">
        <h2 style="color:#C0A060;margin:0;font-size:20px;font-weight:700;letter-spacing:0.3px;">New Patient Lead</h2>
        <p style="color:#888;margin:6px 0 0;font-size:12px;">Captured via AI Assistant</p>
      </div>
      <div style="background:#ffffff;padding:24px 20px;border-radius:0 0 12px 12px;border:1px solid #eaeaea;border-top:none;">
        <table style="width:100%;border-collapse:collapse;font-size:14px;color:#333;">
          <tr><td style="padding:10px 0;color:#888;width:110px;"><strong>Name</strong></td><td style="padding:10px 0;color:#111;font-weight:600;">{name}</td></tr>
          <tr><td style="padding:10px 0;color:#888;"><strong>Contact</strong></td><td style="padding:10px 0;color:#111;">{contact} <span style="color:#888;font-size:12px;">({contact_type})</span></td></tr>
          <tr><td style="padding:10px 0;color:#888;"><strong>Treatment</strong></td><td style="padding:10px 0;color:#111;">{treatment}</td></tr>
          <tr><td style="padding:10px 0;color:#888;"><strong>Timeframe</strong></td><td style="padding:10px 0;color:#111;">{time}</td></tr>
          <tr><td style="padding:10px 0;color:#888;"><strong>Source</strong></td><td style="padding:10px 0;color:#111;">{urgency}</td></tr>
          {note_html}
          <tr><td style="padding:10px 0;color:#888;"><strong>Received</strong></td><td style="padding:10px 0;color:#111;">{created}</td></tr>
        </table>
      </div>
    </div>
    """

    try:
        with httpx.Client(timeout=10.0) as client:
            r = client.post(
                RESEND_URL,
                headers={"Authorization": f"Bearer {RESEND_API_KEY}", "Content-Type": "application/json"},
                json={"from": f"{FROM_NAME} <{FROM_ADDRESS}>", "to": [clinic_email], "subject": subject, "html": html},
            )
        if r.status_code in (200, 201):
            print(f"✅ Lead email sent to {clinic_email}")
            return True
        print(f"❌ Resend failed: {r.status_code} {r.text[:200]}")
        return False
    except Exception as e:
        print(f"❌ Email send exception: {e}")
        return False