import os
import requests

RUSENDER_API_URL = "https://rusender.ru"


def send_mail(to_email: str, subject: str, text_body: str):
    from_email = os.getenv("EMAIL")
    api_key = os.getenv("RUSENDER_API_KEY")  # токен API-ключа из кабинета RuSender

    payload = {
        "mail": {
            "to": {"email": to_email},
            "from": {"email": from_email, "name": "nsucontrolweeks"},
            "subject": subject,
            "text": text_body,
        }
    }

    response = requests.post(
        RUSENDER_API_URL,
        headers={
            "X-Api-Key": api_key,
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=15,
    )
    response.raise_for_status()