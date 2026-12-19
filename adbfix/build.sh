#!/bin/bash
# Build ADB急救 (com.cc6.adbfix) without Gradle.
#
# Requirements:
#   - android.jar (API 21+; tested with API 27 jar)
#   - aapt2
#   - D8: either a `d8` binary, or R8 jar (D8_JAR=/path/to/r8.jar) run with java
#   - JDK tools: javac, jar, keytool, and apksigner (or jarsigner as fallback)
#
# Environment overrides (all optional if SDK has the usual layout):
#   SDK=/path/to/android-sdk      (platforms/android-*/android.jar, build-tools/*/...)
#   ANDROID_JAR=... AAPT2=... D8=... D8_JAR=... APKSIGNER=... KEYSTORE=...
set -e
cd "$(dirname "$0")"

SDK=${SDK:-$HOME/Android/Sdk}
if [ -z "$ANDROID_JAR" ]; then
  ANDROID_JAR=$(ls "$SDK"/platforms/android-*/android.jar 2>/dev/null | sort -V | head -1)
fi
[ -z "$AAPT2" ] && AAPT2=$(ls "$SDK"/build-tools/*/aapt2 2>/dev/null | sort -V | tail -1)
[ -z "$D8" ] && D8=$(ls "$SDK"/build-tools/*/d8 2>/dev/null | sort -V | tail -1)
[ -z "$DX" ] && DX=$(ls "$SDK"/build-tools/*/dx 2>/dev/null | sort -V | tail -1)
[ -z "$APKSIGNER" ] && APKSIGNER=$(ls "$SDK"/build-tools/*/apksigner 2>/dev/null | sort -V | tail -1)

: "${ANDROID_JAR:?android.jar not found; set ANDROID_JAR}"
: "${AAPT2:?aapt2 not found; set AAPT2}"

B=${OUT:-/tmp/cc6-adbfix-build}
rm -rf "$B"
mkdir -p "$B/classes" "$B/dex"

echo "== javac =="
javac -source 8 -target 8 -encoding UTF-8 -nowarn -Xlint:-options \
  -cp "$ANDROID_JAR" -d "$B/classes" MainActivity.java

echo "== dex =="
if [ -n "$D8" ]; then
  "$D8" --release --min-api 21 --lib "$ANDROID_JAR" --output "$B/dex" "$B"/classes/com/cc6/adbfix/*.class
elif [ -n "$D8_JAR" ]; then
  java -cp "$D8_JAR" com.android.tools.r8.D8 --release --min-api 21 --lib "$ANDROID_JAR" \
    --output "$B/dex" "$B"/classes/com/cc6/adbfix/*.class
elif [ -n "$DX" ]; then
  "$DX" --dex --output="$B/dex/classes.dex" "$B/classes"
else
  echo "no d8/dx found; set D8, D8_JAR or DX" >&2; exit 1
fi
[ -f "$B/dex/classes.dex" ] || { echo "dex failed" >&2; exit 1; }

echo "== aapt2 link =="
"$AAPT2" link -I "$ANDROID_JAR" --manifest AndroidManifest.xml -o "$B/base.apk"

echo "== package =="
cp "$B/base.apk" "$B/unsigned.apk"
(cd "$B/dex" && zip -q "$B/unsigned.apk" classes.dex)

echo "== sign =="
KS=${KEYSTORE:-$B/debug.keystore}
if [ ! -f "$KS" ]; then
  keytool -genkeypair -keystore "$KS" -alias cc6 -storepass android -keypass android \
    -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=CC6 Debug, O=CC6, C=CN" >/dev/null 2>&1
fi
if [ -n "$APKSIGNER" ]; then
  "$APKSIGNER" sign --ks "$KS" --ks-pass pass:android --key-pass pass:android \
    --out "$B/adbfix.apk" "$B/unsigned.apk"
  "$APKSIGNER" verify "$B/adbfix.apk"
else
  cp "$B/unsigned.apk" "$B/adbfix.apk"
  jarsigner -keystore "$KS" -storepass android -keypass android \
    -sigalg SHA256withRSA -digestalg SHA-256 "$B/adbfix.apk" cc6 >/dev/null
  unzip -l "$B/adbfix.apk" | grep -q "META-INF/.*\.RSA" || { echo "signing failed" >&2; exit 1; }
fi
ls -la "$B/adbfix.apk"
echo "OK -> $B/adbfix.apk"
