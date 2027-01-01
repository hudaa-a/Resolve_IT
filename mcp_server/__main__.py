"""Lance le serveur MCP : python -m mcp_server"""

import logging
import os
from urllib.parse import urlparse

from core.config import MCP_URL
from mcp_server.serveur import mcp


class _MasquerJeton(logging.Filter):
    """Empêche d'écrire un jeton dans le journal, même s'il apparaît dans un message."""

    def filter(self, record: logging.LogRecord) -> bool:
        texte = record.getMessage()
        if "Bearer " in texte or "eyJ" in texte:
            record.msg = "[jeton masqué]"
            record.args = ()
        return True


def _port() -> int:
    url = os.getenv("MCP_URL", MCP_URL)
    port = urlparse(url).port
    return port or 8001


def main() -> None:
    logging.getLogger().addFilter(_MasquerJeton())
    mcp.run(transport="http", host="127.0.0.1", port=_port(), show_banner=False)


if __name__ == "__main__":
    main()
