"""
Lanzador de Escritorio para NeuralChess AI
Inicia el servidor en segundo plano y abre el juego local en el navegador predeterminado.
"""

import sys
import json
import os
import time
import subprocess
import urllib.request
import webbrowser

PORT = 8000
URL = f"http://localhost:{PORT}/"
HEALTH_URL = f"http://127.0.0.1:{PORT}/health"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def is_server_running():
    try:
        with urllib.request.urlopen(HEALTH_URL, timeout=1) as resp:
            health = json.load(resp)
            return health.get("status") == "healthy" and health.get("service") == "neural-chess-ai"
    except (OSError, ValueError):
        return False

def start_server():
    if is_server_running():
        print("[+] El servidor ya se encuentra en ejecucion.")
        return True

    print("[*] Iniciando servidor de NeuralChess AI...")
    python_exe = sys.executable
    cmd = [python_exe, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(PORT)]
    proc = subprocess.Popen(cmd, cwd=BASE_DIR, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    # Esperar hasta que el servidor responda
    for _ in range(30):
        if is_server_running():
            print("[+] Servidor listo y respondiendo.")
            return True
        if proc.poll() is not None:
            break
        time.sleep(0.3)
    if proc.poll() is None:
        proc.terminate()
    print(f"[ERROR] El servidor de ajedrez no pudo iniciar en {URL}.")
    return False

if __name__ == "__main__":
    if not start_server():
        sys.exit(1)
    if not webbrowser.open(URL, new=2):
        print(f"[ERROR] No se pudo abrir el navegador. Abre {URL}.")
        sys.exit(1)
    print(f"[+] NeuralChess AI está listo en {URL}.")
