"""
Lanzador de Escritorio para NeuralChess AI
Inicia el servidor en segundo plano y abre la aplicación en una ventana nativa independiente
utilizando Microsoft Edge o Google Chrome en modo App (sin barra de direcciones ni pestañas).
"""

import sys
import os
import time
import subprocess
import urllib.request
import webbrowser
import shutil

PORT = 8000
URL = f"http://localhost:{PORT}"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def is_server_running():
    try:
        with urllib.request.urlopen(f"{URL}/health", timeout=1) as resp:
            return resp.status == 200
    except Exception:
        return False

def start_server():
    if is_server_running():
        print("[+] El servidor ya se encuentra en ejecucion.")
        return None

    print("[*] Iniciando servidor de NeuralChess AI...")
    python_exe = sys.executable
    cmd = [python_exe, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(PORT)]
    proc = subprocess.Popen(cmd, cwd=BASE_DIR, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    # Esperar hasta que el servidor responda
    for _ in range(30):
        if is_server_running():
            print("[+] Servidor listo y respondiendo.")
            return proc
        time.sleep(0.3)
    return proc

def open_window_app():
    # Buscar Microsoft Edge o Google Chrome para abrir en modo aplicación nativa
    edge_paths = [
        os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%LocalAppData%\Microsoft\Edge\Application\msedge.exe")
    ]
    chrome_paths = [
        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe")
    ]

    browser_exe = None
    for p in edge_paths + chrome_paths:
        if os.path.exists(p):
            browser_exe = p
            break

    if browser_exe:
        print(f"[+] Abriendo en modo ventana de escritorio con {os.path.basename(browser_exe)}...")
        subprocess.Popen([browser_exe, f"--app={URL}", "--window-size=1200,850"])
    else:
        print("[+] Abriendo en el navegador predeterminado...")
        webbrowser.open(URL)

if __name__ == "__main__":
    start_server()
    open_window_app()
    print("[*] ¡NeuralChess AI esta abierto y listo para jugar!")
