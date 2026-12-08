from collections.abc import Mapping
from pathlib import Path

from dify_plugin import Endpoint
from werkzeug import Request, Response


class WebConvoAI(Endpoint):
    def _invoke(self, r: Request, values: Mapping, settings: Mapping) -> Response:
        filename = values.get("file")
        if not filename or filename.startswith(".") or Path(filename).name != filename:
            return Response("File not found", status=404)

        asset = Path(__file__).parent / "web" / "release" / filename
        content_types = {
            ".html": "text/html",
            ".js": "application/javascript",
            ".css": "text/css",
            ".svg": "image/svg+xml",
        }
        mimetype = content_types.get(asset.suffix)
        if mimetype is None or not asset.is_file():
            return Response("File not found", status=404)
        return Response(asset.read_bytes(), mimetype=mimetype)
