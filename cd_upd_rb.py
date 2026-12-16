"""Actualiza chromedriver.exe a la ultima version Stable de Chrome for Testing (Windows)."""

import glob
import io
import os
import re
import shutil
import stat
import subprocess
import time
import zipfile

import requests

# Configuracion
API_URL = (
    "https://googlechromelabs.github.io/chrome-for-testing/"
    "last-known-good-versions-with-downloads.json"
)

DRIVER_PATH = os.path.join(
    os.getcwd(),
    "drivers", "win", "chrome", "chromedriver.exe"
)

# Detectar arquitectura real de Windows
is_64bits = (
    os.environ.get("PROCESSOR_ARCHITEW6432") == "AMD64"
    or os.environ.get("PROCESSOR_ARCHITECTURE") == "AMD64"
)

PLATFORM = "win64" if is_64bits else "win32"


def get_installed_version():

    if not os.path.isfile(DRIVER_PATH):
        return None

    try:
        result = subprocess.run(
            [DRIVER_PATH, "--version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True
        )

        match = re.search(r"(\d+\.\d+\.\d+\.\d+)", result.stdout)

        return match.group(1) if match else None

    except Exception:
        return None


def kill_chromedriver():
    subprocess.run(
        ["taskkill", "/F", "/IM", "chromedriver.exe", "/T"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    time.sleep(1)


def remove_installed_driver():
    # Limpiar restos de ejecuciones anteriores
    for old in glob.glob(DRIVER_PATH + ".old*"):
        try:
            os.chmod(old, stat.S_IWRITE)
            os.remove(old)
        except OSError:
            pass

    if not os.path.exists(DRIVER_PATH):
        return

    try:
        os.chmod(DRIVER_PATH, stat.S_IWRITE)
        os.remove(DRIVER_PATH)
    except OSError:
        # Si no se puede borrar (en uso), Windows si permite renombrar
        os.rename(DRIVER_PATH, DRIVER_PATH + ".old" + str(int(time.time())))


def update_chromedriver():

    print("Consultando Chrome Stable...")

    # Obtener informacion del canal Stable
    response = requests.get(API_URL, timeout=30)
    response.raise_for_status()
    data = response.json()

    stable = data["channels"]["Stable"]
    latest_version = stable["version"]

    # Obtener descarga de la plataforma
    driver_info = next(
        item for item in stable["downloads"]["chromedriver"]
        if item["platform"] == PLATFORM
    )

    download_url = driver_info["url"]

    # Comprobar version instalada
    installed_version = get_installed_version()

    print("Canal: Stable")
    print("Plataforma:", PLATFORM)
    print("Instalado:", installed_version or "No encontrado")
    print("Disponible:", latest_version)

    # Evitar descarga innecesaria
    if installed_version == latest_version:
        print("ChromeDriver ya esta actualizado.")
        return False

    print("Descargando ChromeDriver...")

    # Crear directorio destino
    os.makedirs(os.path.dirname(DRIVER_PATH), exist_ok=True)

    # Descargar el zip en memoria (sin tocar el disco)
    r = requests.get(download_url, timeout=120)
    r.raise_for_status()
    zip_bytes = io.BytesIO(r.content)

    # Quitar la version instalada
    kill_chromedriver()
    remove_installed_driver()

    # Extraer el nuevo directo a su destino final
    with zipfile.ZipFile(zip_bytes) as archive:
        member = next(
            name for name in archive.namelist()
            if name.endswith("chromedriver.exe")
        )
        with archive.open(member) as source, open(DRIVER_PATH, "wb") as dest:
            shutil.copyfileobj(source, dest)

    print("ChromeDriver actualizado correctamente.")
    print("Version instalada:", latest_version)
    print("Ubicacion:", DRIVER_PATH)

    return True


if __name__ == "__main__":
    update_chromedriver()
