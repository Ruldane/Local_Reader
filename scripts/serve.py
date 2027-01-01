"""Run one server of this PC until the program that started it closes the line, or disappears.

Use: python serve.py reader.main:create_app 4400
"""

import os
import sys
from threading import Thread

import uvicorn


def main(application: str, port: str) -> None:
    config = uvicorn.Config(
        application,
        factory=True,
        host="127.0.0.1",  # this PC only
        port=int(port),
        access_log=False,
        timeout_graceful_shutdown=3,
    )
    server = uvicorn.Server(config)

    # A program started later must not share this line: on Windows both would wait for ever.
    line = os.dup(0)
    os.dup2(os.open(os.devnull, os.O_RDONLY), 0)

    def wait_for_the_end() -> None:
        while os.read(line, 1024):
            pass
        server.should_exit = True

    Thread(target=wait_for_the_end, daemon=True).start()
    server.run()
    sys.exit(0 if server.started else 1)


if __name__ == "__main__":
    main(*sys.argv[1:])
