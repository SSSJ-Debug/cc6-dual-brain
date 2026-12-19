#!/bin/bash
# Build the patched LDY-B5 XiaoZhi client (小猫同学) without Gradle.
#
# Run from the root of LDY-B5_XiaoZhi_Client (after `git apply cc6-xiaomao.patch`).
# Requirements: JDK 11+ (17 recommended), Android SDK with:
#   $SDK/android.jar   (API 27+)
#   $SDK/r8.jar        (R8 9.x)
#   $SDK/bin/aapt2     (or $SDK/aapt2)
#
# Usage:
#   SDK=/path/to/sdk bash build.sh
#   OUT=/tmp/mybuild VER=V1.0.2-R2-cc6 bash build.sh
set -e

PROJ=${PROJ:-$PWD}
SDK=${SDK:-$HOME/android-sdk}
OUT=${OUT:-/tmp/cc6-xiaomao-build}
VER=${VER:-V1.0.2-R2-cc6}
JAVA=${JAVA:-java}
JAVAC=${JAVAC:-javac}
JAR=${JAR:-jar}
JARSIGNER=${JARSIGNER:-jarsigner}

AJ=${ANDROID_JAR:-$SDK/android.jar}
R8=${R8_JAR:-$SDK/r8.jar}
AAPT2=${AAPT2:-$SDK/bin/aapt2}
[ -x "$AAPT2" ] || AAPT2=${AAPT2:-$SDK/aapt2}
[ -f "$AJ" ] || { echo "android.jar not found: $AJ" >&2; exit 1; }
[ -f "$R8" ] || { echo "r8.jar not found: $R8" >&2; exit 1; }
[ -x "$AAPT2" ] || { echo "aapt2 not found: $AAPT2" >&2; exit 1; }
[ -f "$PROJ/libs/orgjson.jar" ] || { echo "libs/orgjson.jar missing" >&2; exit 1; }

cd "$PROJ"
rm -rf "$OUT"
mkdir -p "$OUT/classes" "$OUT/dex" "$OUT/gen" "$OUT/stage/lib/armeabi-v7a"

echo "== [1/6] aapt2 compile/link =="
"$AAPT2" compile --dir res -o "$OUT/res.zip"
"$AAPT2" link -I "$AJ" --manifest AndroidManifest.xml -A assets \
  --java "$OUT/gen" -o "$OUT/base.apk" "$OUT/res.zip"

echo "== [2/6] javac =="
CP="$AJ:$(ls libs/*.jar | tr '\n' ':')"
"$JAVAC" -source 8 -target 8 -encoding UTF-8 -nowarn -Xlint:-options \
  -cp "$CP" -d "$OUT/classes" $(find src -name "*.java") $(find "$OUT/gen" -name "R.java")

echo "== [3/6] jar =="
(cd "$OUT/classes" && "$JAR" cf "$OUT/app-classes.jar" .)

echo "== [4/6] d8 =="
# orgjson is compile-time only (Android provides org.json at runtime)
LIBS=$(ls libs/*.jar | grep -v 'orgjson.jar' | tr '\n' ' ')
"$JAVA" -cp "$R8" com.android.tools.r8.D8 --release --min-api 21 \
  --lib "$AJ" --lib libs/orgjson.jar --output "$OUT/dex" \
  "$OUT/app-classes.jar" $LIBS 2>&1 | grep -viE "^Warning|was not found|desugar" || true
[ -f "$OUT/dex/classes.dex" ] || { echo "d8 failed" >&2; exit 1; }

echo "== [5/6] package =="
cp "$OUT/dex/classes.dex" "$OUT/stage/classes.dex"
cp jniLibs/armeabi-v7a/*.so "$OUT/stage/lib/armeabi-v7a/"
cp "$OUT/base.apk" "$OUT/unsigned.apk"
python3 - "$OUT/unsigned.apk" "$OUT/stage" <<'PYEOF'
import sys, os, zipfile
apk, stage = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(apk, "a", zipfile.ZIP_DEFLATED) as z:
    for dp, dn, fn in os.walk(stage):
        for f in sorted(fn):
            full = os.path.join(dp, f)
            z.write(full, os.path.relpath(full, stage))
PYEOF

echo "== [6/6] sign =="
OUTAPK="$OUT/xiaomao.apk"
cp "$OUT/unsigned.apk" "$OUTAPK"
"$JARSIGNER" -keystore "${KEYSTORE:-$PROJ/debug.keystore}" \
  -storepass android -keypass android \
  -sigalg SHA256withRSA -digestalg SHA-256 "$OUTAPK" androiddebugkey >/dev/null
unzip -l "$OUTAPK" | grep -q "META-INF/.*\.RSA" || { echo "signing failed" >&2; exit 1; }

ls -la "$OUTAPK"
echo "OK -> $OUTAPK"
