import os
import smtplib
from email.message import EmailMessage
from email.utils import formataddr


SMTP_PORT = 465
SMTP_SERVER = "smtp.rusender.ru"


def send_mail(to_email: str, subject: str, text_body: str):
    login = os.getenv("EMAIL")
    password = os.getenv("SMTP_KEY")

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = formataddr(("nsucontrolweeks", login))
    msg["To"] = to_email

    msg.set_content(text_body)


    with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT, timeout=15) as server:
        server.login(login, password)
        server.send_message(msg)
