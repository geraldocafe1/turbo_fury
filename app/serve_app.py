# -*- coding: utf-8 -*-
"""
Lançador Local do Super App Multiplataforma (PC em modo Janela de App + Celular via Wi-Fi).
Serve a pasta `app/` com MIME types corretos para PWA (manifest.json, sw.js) e abre o app automaticamente.
"""

import http.server
import os
import shutil
import socket
import socketserver
import subprocess
import sys
import threading
import time
import webbrowser

PORT = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8080
APP_DIR = os.path.dirname(os.path.abspath(__file__))


def get_lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


class AppHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=APP_DIR, **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, format, *args):
        pass  # Mantém o terminal limpo


def launch_desktop_app_window(url: str) -> None:
    time.sleep(0.5)
    # Tenta abrir Edge ou Chrome no modo "--app=" (janela limpa de aplicativo sem barras do navegador!)
    candidates = [
        shutil.which("msedge"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        shutil.which("chrome"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for exe in candidates:
        if exe and os.path.exists(exe):
            try:
                subprocess.Popen([exe, f"--app={url}", "--window-size=1280,760"])
                return
            except Exception:
                pass
    webbrowser.open(url)


def main():
    socketserver.TCPServer.allow_reuse_address = True
    lan_ip = get_lan_ip()
    local_url = f"http://localhost:{PORT}/"
    lan_url = f"http://{lan_ip}:{PORT}/"

    print("=" * 64)
    print("  INTERLAGOS & RACE MASTER 3D — SUPER APP MULTIPLATAFORMA")
    print("=" * 64)
    print(f"  PC (App Desktop):  {local_url}")
    print(f"  Celular (Wi-Fi) :  {lan_url}")
    print("-" * 64)
    print("  • No celular (mesmo Wi-Fi), abra o link acima no Chrome/Safari")
    print("    e toque em 'Instalar App' / 'Adicionar à Tela de Início'.")
    print("  • Pressione CTRL+C aqui para encerrar o servidor.")
    print("=" * 64)

    if "--no-browser" not in sys.argv:
        threading.Thread(target=launch_desktop_app_window, args=(local_url,), daemon=True).start()

    with socketserver.TCPServer(("0.0.0.0", PORT), AppHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nApp encerrado.")


if __name__ == "__main__":
    main()
