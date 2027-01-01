"""Print the contract of the HTTP routes. Used by `npm run contracts`, needs no database."""

import json
from pathlib import Path

from reader.main import create_app
from reader.settings import Settings

if __name__ == "__main__":
    nowhere = Path("/nowhere")
    app = create_app(Settings("", nowhere, nowhere, None, ("localhost",)))
    print(json.dumps(app.openapi()))
