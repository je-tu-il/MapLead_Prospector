# -*- coding: utf-8 -*-
"""
Serveur MapLead Prospector - B2B Lead Scraping & Audit Server avec Gestion de Comptes (Payload JWT)
Port: 8083
"""
import http.server
import socketserver
import os
import sys
import json
import urllib.parse

sys.stdout.reconfigure(encoding='utf-8')

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from auth_engine import AuthEngine, handle_auth_routes, get_authenticated_user

PORT = 8083
DIRECTORY = BASE_DIR
auth_engine = AuthEngine(os.path.join(BASE_DIR, "accounts.db"))

class MapLeadHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "healthy", "service": "MapLead_Prospector", "port": PORT, "auth": "enabled"}).encode("utf-8"))
            return
        
        if parsed.path == "/api/auth/me":
            ok, user_payload = get_authenticated_user(self, auth_engine)
            if not ok:
                self.send_response(401)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": user_payload}).encode("utf-8"))
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "user": user_payload}).encode("utf-8"))
            return

        return super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
        try:
            payload = json.loads(body)
        except Exception:
            payload = {}

        # 1. Routes d'authentification (register, login, upgrade)
        if handle_auth_routes(self, parsed, payload, auth_engine):
            return

        # 2. Recherche de leads B2B avec quota
        if parsed.path == "/api/leads/search":
            auth_header = self.headers.get("Authorization", "")
            user_info = None
            if "Bearer " in auth_header:
                ok, user_payload = get_authenticated_user(self, auth_engine)
                if ok:
                    user_info = user_payload
                    auth_engine.deduct_credits(user_payload["sub"], amount=1)

            query = payload.get("query", "Restaurateurs Paris")
            # Simulation rsultats B2B
            results = [
                {"name": f"Entreprise {query} #{i}", "phone": f"01 4{i} 55 66 77", "rating": 4.2, "website": "absent", "opportunity_score": 88}
                for i in range(1, 6)
            ]
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({
                "success": True,
                "leads": results,
                "user_authenticated": user_info is not None,
                "remaining_credits": user_info["credits"] - 1 if user_info else None
            }).encode("utf-8"))
            return

        self.send_response(404)
        self.end_headers()

class ThreadedServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True

if __name__ == '__main__':
    with ThreadedServer(("", PORT), MapLeadHandler) as httpd:
        print(f"MapLead Prospector avec Auth démarré sur http://localhost:{PORT}")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            httpd.server_close()
