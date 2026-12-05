"""
llm.py  --  the ONLY place that talks to the language model.

Every agent calls call_llm(messages) instead of creating its own client. Centralising
it gives one spot for settings (config.py), logging, a timeout and retry with
back-off, so a temporary failure does not crash the whole workflow.
"""
import time

from openai import OpenAI

from config import (
    BASE_URL,
    API_KEY,
    MODEL,
    MAX_RETRIES,
    TIMEOUT
)

from logger import logger


# One shared client. `timeout` limits how long we wait for the server.
client = OpenAI(
    base_url=BASE_URL,
    api_key=API_KEY,
    timeout=TIMEOUT
)


def call_llm(messages):
    """Send `messages` to the model and return the reply text.

    Retries up to MAX_RETRIES times, waiting 2 s, 4 s, ... between attempts
    (linear back-off). If every attempt fails it raises RuntimeError.
    Note: the OpenAI library also retries silently on its own (2 extra tries), so
    one failed attempt can take longer than TIMEOUT.
    """

    for attempt in range(
        1,
        MAX_RETRIES + 1
    ):

        try:

            logger.info(
                f"LLM request attempt {attempt}"
            )

            response = (
                client
                .chat
                .completions
                .create(
                    model=MODEL,
                    messages=messages
                )
            )

            logger.info(
                "LLM request successful"
            )

            # Return just the text of the first choice.
            return (
                response
                .choices[0]
                .message
                .content
            )

        except Exception as e:

            logger.error(
                f"LLM request failed: {e}"
            )

            # Out of attempts: give up with a clear error.
            if attempt == MAX_RETRIES:

                logger.error(
                    "Maximum retry limit reached"
                )

                raise RuntimeError(
                    "LLM request failed after "
                    f"{MAX_RETRIES} attempts."
                )

            # Wait longer after each failure before trying again.
            wait_time = attempt * 2

            logger.info(
                f"Retrying in {wait_time} seconds"
            )

            time.sleep(
                wait_time
            )
