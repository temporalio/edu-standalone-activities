import asyncio
from datetime import timedelta

from temporalio.client import Client
from temporalio.common import RetryPolicy

from activities import EmailRequest, send_email


async def start(client, job_id, to, template, **kw):
    return await client.start_activity(
        send_email,
        args=[EmailRequest(to=to, template=template)],
        id=job_id,
        task_queue="email",
        start_to_close_timeout=timedelta(seconds=10),
        **kw,
    )


async def main():
    client = await Client.connect("localhost:7299")
    sent = [
        ("welcome-email-u_1041", "lin@example.com", "welcome"),
        ("reset-email-u_1042", "sam@example.com", "password_reset"),
        ("welcome-email-u_1043", "priya@example.com", "welcome"),
        ("reset-email-u_1044", "omar@example.com", "password_reset"),
        ("welcome-email-u_1045", "jo@example.com", "welcome"),
        ("reset-email-u_1049", "kai@example.com", "password_reset"),
        ("welcome-email-u_1050", "mei@example.com", "welcome"),
        ("reset-email-u_1051", "noor@example.com", "password_reset"),
    ]
    for job_id, to, template in sent:
        h = await start(client, job_id, to, template)
        await h.result()
        await asyncio.sleep(0.4)
    # The provider returns 503 for this address, so Temporal keeps retrying with backoff.
    await start(client, "reset-email-u_1046", "amy@example.com", "password_reset",
                retry_policy=RetryPolicy(initial_interval=timedelta(seconds=2), backoff_coefficient=2.0))
    # Gives up after three attempts, so it shows as Failed.
    failed = await start(client, "reset-email-u_1047", "grace@example.com", "password_reset",
                         retry_policy=RetryPolicy(initial_interval=timedelta(seconds=1), maximum_attempts=3))
    # Scheduled for an hour after sign-up with a start delay.
    await start(client, "setup-reminder-u_1048", "lee@example.com", "finish_setup", start_delay=timedelta(hours=1))
    try:
        await failed.result()
    except Exception as e:
        print("reset-email-u_1047 failed as planned:", type(e).__name__)


asyncio.run(main())
