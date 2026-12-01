from dataclasses import dataclass

import httpx
from temporalio import activity

# The stand-in email provider from receiver.py.
PROVIDER_URL = "http://localhost:9099/send"


@dataclass
class EmailRequest:
    to: str
    template: str


@activity.defn
async def send_email(req: EmailRequest) -> int:
    async with httpx.AsyncClient() as http:
        response = await http.post(PROVIDER_URL, json={"to": req.to, "template": req.template}, timeout=5.0)
    response.raise_for_status()
    return response.status_code
