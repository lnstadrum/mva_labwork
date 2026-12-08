#!/usr/bin/env python3
"""Serves the images of the current folder and its subfolders over HTTP.

Usage: python3 serve_images.py [port]

Run it in the folder containing your images, then copy-paste the printed URLs
into the `src` attributes of the <img> tags.
"""
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote

EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}
ADDRESS = "127.0.0.1"  # reachable from this computer only
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8000


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        # Allow any web page, including the ones opened from the disk, to use the images in WebGL
        self.send_header("Access-Control-Allow-Origin", "*")
        # Make the browser check for a newer version of an image when the page is reloaded
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()


# Find the images, skipping hidden files and folders
images = sorted(
    path for path in Path(".").rglob("*")
    if path.suffix.lower() in EXTENSIONS
    and path.is_file()
    and not any(part.startswith(".") for part in path.parts)
)

try:
    server = ThreadingHTTPServer((ADDRESS, PORT), Handler)
except OSError as error:
    sys.exit(f"Cannot use port {PORT}: {error}\nTry another one: python3 serve_images.py {PORT + 1}")

print(f"Found {len(images)} image(s):")
for path in images:
    print(f"http://{ADDRESS}:{PORT}/{quote(path.as_posix())}")
print("Serving the images, press Ctrl+C to stop.")

try:
    server.serve_forever()
except KeyboardInterrupt:
    print()
