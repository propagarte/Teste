#!/usr/bin/env bash
# Gera o APK arm64 assinado com a chave de teste, sem Android Studio.
# Precisa de: Godot 4.8 (GODOT=caminho), modelos de exportação 4.8 instalados, Java 17+, apksigner e adb (pacotes do Ubuntu).
set -euo pipefail
aqui="$(cd "$(dirname "$0")/.." && pwd)"
godot="${GODOT:-godot}"
sdk="$aqui/saida/sdk"
apk="$aqui/saida/DroneRush.apk"
# o Godot só confere se estas pastas existem; o APK sai do modelo pronto, sem compilar nada
mkdir -p "$sdk/platform-tools" "$sdk/build-tools/36.1.0" "$sdk/platforms/android-36" "$sdk/cmdline-tools/latest"
ln -sf "$(command -v adb)" "$sdk/platform-tools/adb"
ln -sf "$(command -v apksigner)" "$sdk/build-tools/36.1.0/apksigner"
java_home="$(dirname "$(dirname "$(readlink -f "$(command -v java)")")")"
chave="$aqui/ferramentas/teste.keystore"
[ -f "$chave" ] || keytool -genkeypair -keystore "$chave" -storepass android -keypass android -alias androiddebugkey \
	-dname "CN=Android Debug,O=Android,C=US" -keyalg RSA -keysize 2048 -validity 10000 -storetype PKCS12
cfg="${XDG_CONFIG_HOME:-$HOME/.config}/godot"
mkdir -p "$cfg"
ver="$("$godot" --version | cut -d. -f1,2)"
python3 - "$cfg/editor_settings-$ver.tres" "$java_home" "$sdk" "$chave" <<'P'
import sys, os, re
arq, java, sdk, chave = sys.argv[1:]
t = open(arq).read() if os.path.exists(arq) else '[gd_resource type="EditorSettings" format=3]\n\n[resource]\n'
for k, v in {"export/android/java_sdk_path": java, "export/android/android_sdk_path": sdk, "export/android/debug_keystore": chave,
             "export/android/debug_keystore_user": "androiddebugkey", "export/android/debug_keystore_pass": "android"}.items():
    t = re.sub(r'(?m)^%s = .*\n' % re.escape(k), '', t)
    t = t.rstrip("\n") + '\n%s = "%s"\n' % (k, v)
open(arq, "w").write(t)
P
export GODOT_ANDROID_KEYSTORE_RELEASE_PATH="$chave" GODOT_ANDROID_KEYSTORE_RELEASE_USER=androiddebugkey GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD=android
rm -f "$apk"
# com TELA="xvfb-run -a" (ou numa máquina com monitor, TELA=env) o Godot tem placa de vídeo e já inclui os shaders prontos no APK
if [ -n "${TELA:-}" ]; then
	$TELA "$godot" --rendering-method mobile --path "$aqui/jogo" --export-release Android "$apk"
else
	"$godot" --headless --path "$aqui/jogo" --export-release Android "$apk"
fi
apksigner verify --verbose "$apk" 2>/dev/null | head -5
ls -la "$apk"
