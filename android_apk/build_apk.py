# -*- coding: utf-8 -*-
"""
Compila e assina automaticamente o APK nativo `Interlagos_RaceMaster_3D.apk`
usando o JDK 17 + Android SDK (aapt2, javac, d8, zipalign, apksigner).
"""

import glob
import os
import shutil
import subprocess
import sys
import zipfile
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
APP_SRC = os.path.join(ROOT, "app")
OUT_APK = os.path.join(ROOT, "Turbo_Fury_3D.apk")

SDK = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT") or os.path.join(
    os.environ.get("LOCALAPPDATA", ""), "Android", "Sdk"
)
BUILD_TOOLS_DIR = sorted(glob.glob(os.path.join(SDK, "build-tools", "*")))[-1]
PLATFORM_JAR = sorted(glob.glob(os.path.join(SDK, "platforms", "android-*", "android.jar")))[-1]

AAPT2 = os.path.join(BUILD_TOOLS_DIR, "aapt2.exe")
D8 = os.path.join(BUILD_TOOLS_DIR, "d8.bat")
ZIPALIGN = os.path.join(BUILD_TOOLS_DIR, "zipalign.exe")
APKSIGNER = os.path.join(BUILD_TOOLS_DIR, "apksigner.bat")

JAVA_HOME = os.environ.get("JAVA_HOME", "")
JAVAC = os.path.join(JAVA_HOME, "bin", "javac.exe") if JAVA_HOME else "javac"
KEYTOOL = os.path.join(JAVA_HOME, "bin", "keytool.exe") if JAVA_HOME else "keytool"


def run(cmd, label):
    print(f"[BUILD] {label}...")
    res = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
    if res.returncode != 0:
        print("STDOUT:", res.stdout)
        print("STDERR:", res.stderr)
        sys.exit(res.returncode)
    if res.stdout.strip():
        print(res.stdout.strip())


def prepare_icons_and_assets():
    # 1. Ícones do app em todas as densidades Android
    icon_src = os.path.join(APP_SRC, "icons", "icon-512.png")
    base_icon = Image.open(icon_src).convert("RGBA")
    densities = [
        ("mipmap-mdpi", 48),
        ("mipmap-hdpi", 72),
        ("mipmap-xhdpi", 96),
        ("mipmap-xxhdpi", 144),
        ("mipmap-xxxhdpi", 192),
    ]
    for folder, px in densities:
        d = os.path.join(HERE, "res", folder)
        os.makedirs(d, exist_ok=True)
        resized = base_icon.resize((px, px), Image.Resampling.LANCZOS)
        resized.save(os.path.join(d, "ic_launcher.png"), "PNG")

    # 2. Copiar todo o Super App offline para assets/www/
    www_dst = os.path.join(HERE, "assets", "www")
    if os.path.exists(www_dst):
        shutil.rmtree(www_dst)
    os.makedirs(www_dst, exist_ok=True)

    for rel in ("index.html", "manifest.json", "shared_profile.js", "sw.js"):
        shutil.copy2(os.path.join(APP_SRC, rel), os.path.join(www_dst, rel))
    for sub in ("vendor", "icons", "modes", "assets"):
        shutil.copytree(os.path.join(APP_SRC, sub), os.path.join(www_dst, sub))

    print("[BUILD] Icons (5 densities) & assets/www/ synchronized.")


def main():
    print(f"Using Android SDK: {SDK}")
    print(f"Using Build-Tools: {BUILD_TOOLS_DIR}")
    print(f"Using Platform   : {PLATFORM_JAR}")

    prepare_icons_and_assets()

    build_dir = os.path.join(HERE, "build")
    if os.path.exists(build_dir):
        shutil.rmtree(build_dir)
    for sub in ("gen", "classes", "dex"):
        os.makedirs(os.path.join(build_dir, sub), exist_ok=True)

    res_zip = os.path.join(build_dir, "res.zip")
    unaligned_apk = os.path.join(build_dir, "unaligned.apk")
    aligned_apk = os.path.join(build_dir, "aligned.apk")
    keystore = os.path.join(HERE, "interlagos_release.keystore")

    # 1. Compilar recursos XML e ícones
    run([AAPT2, "compile", "--dir", "res", "-o", res_zip], "aapt2 compile resources")

    # 2. Linkar recursos + manifest + assets/www no APK base
    run([
        AAPT2, "link",
        "-I", PLATFORM_JAR,
        "--manifest", "AndroidManifest.xml",
        "-A", "assets",
        "-o", unaligned_apk,
        "--java", os.path.join(build_dir, "gen"),
        res_zip,
    ], "aapt2 link base APK")

    # 3. Compilar Java (R.java + MainActivity.java)
    java_files = glob.glob(os.path.join(build_dir, "gen", "**", "*.java"), recursive=True) + \
                 glob.glob(os.path.join(HERE, "src", "**", "*.java"), recursive=True)
    run([
        JAVAC, "--release", "11",
        "-classpath", PLATFORM_JAR,
        "-d", os.path.join(build_dir, "classes"),
        *java_files,
    ], "javac compile Android Java sources")

    # 4. Converter bytecode .class -> classes.dex com d8
    class_files = glob.glob(os.path.join(build_dir, "classes", "**", "*.class"), recursive=True)
    run([
        D8,
        "--min-api", "26",
        "--lib", PLATFORM_JAR,
        "--output", os.path.join(build_dir, "dex"),
        *class_files,
    ], "d8 dex compilation")

    # 5. Injetar classes.dex no APK
    dex_path = os.path.join(build_dir, "dex", "classes.dex")
    with zipfile.ZipFile(unaligned_apk, "a", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(dex_path, "classes.dex")
    print("[BUILD] Added classes.dex into APK.")

    # 6. Alinhar APK (4 bytes, obrigatório Android 11+)
    run([ZIPALIGN, "-f", "-p", "4", unaligned_apk, aligned_apk], "zipalign APK")

    # 7. Gerar keystore de assinatura RSA 2048 (caso não exista)
    if not os.path.exists(keystore):
        run([
            KEYTOOL, "-genkeypair", "-v",
            "-keystore", keystore,
            "-alias", "interlagos3d",
            "-keyalg", "RSA", "-keysize", "2048",
            "-validity", "10000",
            "-storepass", "interlagos3d",
            "-keypass", "interlagos3d",
            "-dname", "CN=Interlagos3D, OU=Games, O=Interlagos3D, L=SaoPaulo, ST=SP, C=BR",
        ], "keytool generate signing keystore")

    # 8. Assinar APK (V1 + V2 + V3 via apksigner)
    run([
        APKSIGNER, "sign",
        "--ks", keystore,
        "--ks-key-alias", "interlagos3d",
        "--ks-pass", "pass:interlagos3d",
        "--key-pass", "pass:interlagos3d",
        "--out", OUT_APK,
        aligned_apk,
    ], "apksigner sign final APK")

    size_mb = os.path.getsize(OUT_APK) / (1024 * 1024)
    print(f"\nSUCCESS! APK gerado em: {OUT_APK} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
