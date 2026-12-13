
import time
import logging

from functools import wraps


logger = logging.getLogger(__name__)


def timed_node(node_name, function):

    @wraps(function)
    def wrapper(state):

        start = time.perf_counter()

        status = "success"

        try:

            return function(state)

        except Exception:

            status = "error"

            raise

        finally:

            latency_ms = (
                time.perf_counter() - start
            ) * 1000

            logger.info(

                "Node=%s | status=%s | latency_ms=%.2f",

                node_name,

                status,

                latency_ms
            )

    return wrapper
