#!/bin/bash
# Usage: ./android/build.sh [input.html [output.apk [icon.png]]]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
input="${1:-$here/../ДиноПарк.html}"
output="${2:-$here/../ДиноПарк.apk}"
icon="${3:-$here/icon.png}"
sdk="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-$HOME/Library/Android/sdk}}"
tools="$sdk/build-tools/36.0.0"
platform="$sdk/platforms/android-36/android.jar"
export JAVA_HOME="${JAVA_HOME:-/Applications/Android Studio.app/Contents/jbr/Contents/Home}"
export PATH="$JAVA_HOME/bin:$PATH"
keystore="${ANDROID_DEBUG_KEYSTORE:-$HOME/.android/debug.keystore}"
sign="${DINOPARK_SIGNING_DIR:-$HOME/.android/dinopark-release}"

if [[ ! -s "$input" || ! -s "$icon" || "$output" != *.apk ]]; then
    echo 'Нужны готовый HTML, путь к выходному APK и иконка PNG.' >&2
    exit 1
fi
for item in "$platform" "$tools/aapt2" "$JAVA_HOME/bin/javac" "$keystore"; do
    [[ -f "$item" ]] || { printf 'Не найден файл %s\n' "$item" >&2; exit 1; }
done
mkdir -p "$here/build"
work="$(mktemp -d "${TMPDIR:-/tmp}/dinopark.XXXXXX")"
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/assets" "$work/res/drawable-nodpi" "$work/classes" "$work/dex"
cp "$input" "$work/assets/index.html"
cp -R "$here/res/." "$work/res/"
cp "$icon" "$work/res/drawable-nodpi/icon.png"
"$tools/aapt2" compile --dir "$work/res" -o "$work/resources.zip"
"$tools/aapt2" link -I "$platform" --manifest "$here/AndroidManifest.xml" \
    --min-sdk-version 24 --target-sdk-version 36 \
    --version-code "${VERSION_CODE:-4}" --version-name "${VERSION_NAME:-2.0}" \
    -A "$work/assets" -o "$work/app.apk" "$work/resources.zip"
javac -encoding UTF-8 --release 8 -classpath "$platform" \
    -d "$work/classes" "$here"/java/ru/dinopark/kids/*.java
jar cf "$work/classes.jar" -C "$work/classes" .
"$tools/d8" --release --min-api 24 --lib "$platform" --output "$work/dex" "$work/classes.jar"
(cd "$work/dex" && zip -q "$work/app.apk" classes.dex)
"$tools/zipalign" -f 4 "$work/app.apk" "$work/aligned.apk"
# Use a private signing lineage for public releases. Forks build with their own key.
keys=(--ks "$keystore" --ks-key-alias androiddebugkey --ks-pass pass:android)
if [[ -d "$sign" ]]; then
    keys+=(--next-signer --ks "$sign/release.p12" --ks-key-alias dinopark
           --ks-pass "file:$sign/pass" --lineage "$sign/lineage" --rotation-min-sdk-version 28)
elif [[ "${PUBLISH:-0}" == 1 ]]; then
    echo 'Release signing directory is required' >&2
    exit 1
fi
"$tools/apksigner" sign "${keys[@]}" --v4-signing-enabled false --out "$work/signed.apk" "$work/aligned.apk"
"$tools/apksigner" verify --verbose "$work/signed.apk"
"$tools/zipalign" -c 4 "$work/signed.apk"
unzip -p "$work/signed.apk" assets/index.html | cmp - "$input"
mv "$work/signed.apk" "$output"
printf 'Готово: %s\n' "$output"
