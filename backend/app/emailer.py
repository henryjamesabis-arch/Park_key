"""Gmail e-mail codes. Never raises: a mail problem must not crash a request."""
import logging
import smtplib
from email.message import EmailMessage

from .config import settings

log = logging.getLogger("parkkeys.mail")

_TEXT = {
    "register": ("Your Park Keys verification code", "Verify your email", "Enter this code to finish creating your account."),
    "login": ("Your Park Keys login code", "Log in to Park Keys", "Enter this code to finish logging in."),
    "reset": ("Your Park Keys password reset code", "Reset your password",
              "Enter this code in the app to choose a new password. If you did not ask for it, ignore this email."),
}


def _html(code: str, title: str, line: str) -> str:
    return f"""<!doctype html><html><body style="margin:0;background:#f6e9b7;font-family:Segoe UI,Helvetica,Arial,sans-serif">
<table width="100%" cellspacing="0" cellpadding="0"><tr><td align="center" style="padding:32px 14px">
<table width="460" cellspacing="0" cellpadding="0" style="max-width:460px;width:100%;background:#ffffff;border:2px solid #14213d;border-radius:22px">
<tr><td style="padding:22px 28px 0;color:#14213d;font-weight:800;font-size:17px">Park Keys</td></tr>
<tr><td style="padding:18px 28px 0;color:#14213d;font-size:24px;font-weight:800">{title}</td></tr>
<tr><td style="padding:8px 28px 0;color:#53646a;font-size:14px;line-height:1.55">{line}</td></tr>
<tr><td align="center" style="padding:24px 28px"><div style="display:inline-block;background:#14213d;border-radius:16px;padding:14px 26px;color:#fcbf49;font-size:32px;font-weight:800;letter-spacing:10px">{code}</div></td></tr>
<tr><td style="padding:0 28px 24px;color:#53646a;font-size:12px">This code expires in 10 minutes. If you did not ask for it, ignore this email.</td></tr>
</table></td></tr></table></body></html>"""


def send_code_email(to: str, code: str, purpose: str) -> None:
    subject, title, line = _TEXT.get(purpose, _TEXT["register"])
    if not settings.SMTP_USER or not settings.SMTP_PASS:
        log.warning("SMTP not set. Code for %s (%s): %s", to, purpose, code)
        print(f"[Park Keys] SMTP not set. Code for {to} ({purpose}): {code}", flush=True)
        return
    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = f"{settings.MAIL_FROM_NAME} <{settings.SMTP_USER}>"
        msg["To"] = to
        msg.set_content(f"{title}\n\nYour code: {code}\n\n{line}\nIt expires in 10 minutes.")
        msg.add_alternative(_html(code, title, line), subtype="html")
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as s:
            s.login(settings.SMTP_USER, settings.SMTP_PASS)
            s.send_message(msg)
        log.info("Code email sent to %s", to)
    except Exception as e:  # noqa: BLE001
        log.error("EMAIL FAILED to %s: %s", to, e)
