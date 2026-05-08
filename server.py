import http.server
import socketserver
import importlib
import os
import urllib.parse

# IMPORTANT: Render provides its own PORT
PORT = int(os.environ.get("PORT", 8000))

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class Handler(http.server.BaseHTTPRequestHandler):

    def do_GET(self):

        # Static files
        if self.path.startswith("/static/"):
            file_path = os.path.join(BASE_DIR, self.path.lstrip("/"))

            if os.path.exists(file_path):

                self.send_response(200)

                if file_path.endswith(".png"):
                    self.send_header("Content-Type", "image/png")

                elif file_path.endswith(".jpg") or file_path.endswith(".jpeg"):
                    self.send_header("Content-Type", "image/jpeg")

                elif file_path.endswith(".css"):
                    self.send_header("Content-Type", "text/css")

                elif file_path.endswith(".js"):
                    self.send_header("Content-Type", "application/javascript")

                else:
                    self.send_header("Content-Type", "application/octet-stream")

                self.end_headers()

                with open(file_path, "rb") as f:
                    self.wfile.write(f.read())

            else:
                self.send_error(404)

            return

        # All other requests go to index.py
        try:
            import index
            importlib.reload(index)

            content = index.handle(self)

            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()

            self.wfile.write(content.encode("utf-8"))

        except Exception as e:
            self.send_response(500)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()

            self.wfile.write(str(e).encode("utf-8"))

    def do_POST(self):

        try:
            length = int(self.headers.get('Content-Length', 0))

            post_data = self.rfile.read(length).decode()

            post_data = urllib.parse.parse_qs(post_data)

            import index
            importlib.reload(index)

            response = index.handle(self, post_data)

            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()

            self.wfile.write(response.encode("utf-8"))

        except Exception as e:
            self.send_response(500)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()

            self.wfile.write(str(e).encode("utf-8"))


if __name__ == "__main__":

    print(f"Server running on port {PORT}")

    with socketserver.TCPServer(("0.0.0.0", PORT), Handler) as httpd:
        httpd.serve_forever()