import asyncio
import dataclasses

from temporalio.client import Client
from temporalio.converter import DataConverter, DefaultFailureConverter
from temporalio.worker import Worker

from activities import send_email


class NoStackTraceFailureConverter(DefaultFailureConverter):
    """Leaves stack traces out of failures so screenshots don't show local paths."""

    def to_failure(self, exception, payload_converter, failure):
        super().to_failure(exception, payload_converter, failure)
        f = failure
        while f is not None:
            f.stack_trace = ""
            f = f.cause if f.HasField("cause") else None


async def main():
    converter = dataclasses.replace(DataConverter.default, failure_converter_class=NoStackTraceFailureConverter)
    client = await Client.connect("localhost:7299", data_converter=converter)
    await Worker(client, task_queue="email", activities=[send_email]).run()


asyncio.run(main())
