"""
Script 100% em Python para empacotar o aplicativo LATOX WoundHeal em:
- Windows: LATOX_WoundHeal.exe (e LATOX_WoundHeal-Windows.exe com --release)
- macOS:   LATOX_WoundHeal.app (e LATOX_WoundHeal-macOS.zip com --release)
- Linux:   LATOX_WoundHeal     (e LATOX_WoundHeal-Linux.tar.gz com --release)

Uso:
    python build_exe.py
    python build_exe.py --release
"""

from __future__ import annotations

import argparse
import ctypes
import os
import shutil
import stat
import subprocess
import sys
import tarfile
from pathlib import Path

from PIL import Image


def atualizar_cache_icones_windows() -> None:
    """Notifica o Windows Explorer para atualizar imediatamente o ícone do .exe."""
    if sys.platform == "win32":
        try:
            SHCNE_ASSOCCHANGED = 0x08000000
            SHCNF_IDLIST = 0x0000
            ctypes.windll.shell32.SHChangeNotify(SHCNE_ASSOCCHANGED, SHCNF_IDLIST, None, None)
        except Exception:
            pass


def garantir_icone_macos(pasta_projeto: Path) -> Path:
    """Gera assets/latox_icon.icns a partir do PNG isolado da cobra para o app do macOS."""
    icns_path = pasta_projeto / "assets" / "latox_icon.icns"
    png_path = pasta_projeto / "assets" / "latox_snake_icon.png"
    if not icns_path.is_file() and png_path.is_file():
        img = Image.open(png_path).convert("RGBA")
        img.save(icns_path, format="ICNS")
    return icns_path if icns_path.is_file() else png_path


def preparar_destino_windows(pasta_dist: Path) -> Path:
    caminho_exe = pasta_dist / "LATOX_WoundHeal.exe"
    caminho_bak = pasta_dist / "LATOX_WoundHeal.anterior.bak"

    if caminho_bak.is_file():
        try:
            caminho_bak.unlink()
        except OSError:
            pass

    if caminho_exe.is_file():
        try:
            caminho_exe.unlink()
        except PermissionError:
            print("Nota: LATOX_WoundHeal.exe está aberto. Movendo binário em uso para backup temporário...")
            if caminho_bak.is_file():
                caminho_bak = pasta_dist / f"LATOX_WoundHeal.{os.getpid()}.bak"
            os.replace(caminho_exe, caminho_bak)

    return caminho_exe


def empacotar_release_linux(pasta_projeto: Path, pasta_dist: Path, pasta_release: Path) -> Path:
    bin_linux = pasta_dist / "LATOX_WoundHeal"
    if not bin_linux.is_file():
        raise FileNotFoundError(f"Binário Linux não encontrado em {bin_linux}")

    os.chmod(bin_linux, os.stat(bin_linux).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    pasta_stage = pasta_dist / "stage_linux" / "LATOX_WoundHeal"
    if pasta_stage.parent.exists():
        shutil.rmtree(pasta_stage.parent)
    pasta_stage.mkdir(parents=True, exist_ok=True)

    shutil.copy2(bin_linux, pasta_stage / "LATOX_WoundHeal")
    icone_png = pasta_projeto / "assets" / "latox_snake_icon.png"
    if icone_png.is_file():
        shutil.copy2(icone_png, pasta_stage / "latox_icon.png")

    desktop_txt = (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=LATOX WoundHeal\n"
        "Comment=Análise Automatizada de Migração Celular\n"
        "Exec=./LATOX_WoundHeal\n"
        "Icon=latox_icon.png\n"
        "Terminal=false\n"
        "Categories=Science;Biology;\n"
    )
    (pasta_stage / "LATOX_WoundHeal.desktop").write_text(desktop_txt, encoding="utf-8")

    leia_me = (
        "LATOX WoundHeal (Linux)\n"
        "=======================\n\n"
        "Para executar:\n"
        "1. Extraia esta pasta em qualquer diretório.\n"
        "2. Dê dois cliques em 'LATOX_WoundHeal' ou execute no terminal:\n"
        "   chmod +x ./LATOX_WoundHeal && ./LATOX_WoundHeal\n"
    )
    (pasta_stage / "LEIA-ME.txt").write_text(leia_me, encoding="utf-8")

    arquivo_tar = pasta_release / "LATOX_WoundHeal-Linux.tar.gz"
    with tarfile.open(arquivo_tar, "w:gz") as tar:
        tar.add(pasta_stage, arcname="LATOX_WoundHeal")
    shutil.rmtree(pasta_stage.parent, ignore_errors=True)
    return arquivo_tar


def compilar_executavel(modo_release: bool = False) -> None:
    pasta_projeto = Path(__file__).resolve().parent
    os.chdir(pasta_projeto)

    pasta_dist = pasta_projeto / "dist"
    pasta_dist.mkdir(parents=True, exist_ok=True)
    pasta_release = pasta_dist / "release"
    if modo_release:
        pasta_release.mkdir(parents=True, exist_ok=True)

    separador_dados = ";" if sys.platform == "win32" else ":"

    comando = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        "--name",
        "LATOX_WoundHeal",
        "--add-data",
        f"assets{separador_dados}assets",
        "--exclude-module",
        "matplotlib",
        "--exclude-module",
        "scipy",
        "--exclude-module",
        "tkinter",
    ]

    if sys.platform == "win32":
        caminho_exe = preparar_destino_windows(pasta_dist)
        icone = pasta_projeto / "assets" / "latox_icon.ico"
        comando.extend(["--onefile", "--icon", str(icone), "app_desktop.py"])
        print("Iniciando compilação do executável Windows (LATOX_WoundHeal.exe)...")
        subprocess.check_call(comando)
        atualizar_cache_icones_windows()
        print(f"\nConcluído com sucesso! Executável gerado em:\n  {caminho_exe}")
        if modo_release:
            destino_rel = pasta_release / "LATOX_WoundHeal-Windows.exe"
            shutil.copy2(caminho_exe, destino_rel)
            print(f"Artefato de release copiado para:\n  {destino_rel}")

    elif sys.platform == "darwin":
        icone_mac = garantir_icone_macos(pasta_projeto)
        comando.extend(
            [
                "--onedir",
                "--icon",
                str(icone_mac),
                "--osx-bundle-identifier",
                "br.latox.woundheal",
                "app_desktop.py",
            ]
        )
        print("Iniciando compilação do pacote macOS (LATOX_WoundHeal.app)...")
        subprocess.check_call(comando)
        app_bundle = pasta_dist / "LATOX_WoundHeal.app"
        print(f"\nConcluído com sucesso! Aplicativo macOS gerado em:\n  {app_bundle}")
        if modo_release:
            zip_mac = pasta_release / "LATOX_WoundHeal-macOS.zip"
            if zip_mac.exists():
                zip_mac.unlink()
            subprocess.check_call(
                ["ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", str(app_bundle), str(zip_mac)]
            )
            print(f"Artefato de release macOS gerado em:\n  {zip_mac}")

    else:
        icone_linux = pasta_projeto / "assets" / "latox_snake_icon.png"
        comando.extend(["--onefile", "--icon", str(icone_linux), "app_desktop.py"])
        print("Iniciando compilação do executável Linux (LATOX_WoundHeal)...")
        subprocess.check_call(comando)
        bin_linux = pasta_dist / "LATOX_WoundHeal"
        print(f"\nConcluído com sucesso! Executável Linux gerado em:\n  {bin_linux}")
        if modo_release:
            tar_linux = empacotar_release_linux(pasta_projeto, pasta_dist, pasta_release)
            print(f"Artefato de release Linux gerado em:\n  {tar_linux}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compila o LATOX WoundHeal Desktop.")
    parser.add_argument(
        "--release",
        action="store_true",
        help="Gera também o pacote nomeado para upload no GitHub Releases em dist/release/.",
    )
    args = parser.parse_args()
    compilar_executavel(modo_release=args.release)
