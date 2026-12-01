#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCAFFOLD="$(mktemp -d)"
trap 'rm -rf "$SCAFFOLD"' EXIT
flutter create --platforms=android --project-name media_market --org com.mediamarket --no-pub "$SCAFFOLD/scaffold"
cp "$SCAFFOLD/scaffold/android/gradle/wrapper/gradle-wrapper.jar" "$ROOT/android_app/android/gradle/wrapper/"
cp "$SCAFFOLD/scaffold/android/gradlew" "$ROOT/android_app/android/gradlew"
cp "$SCAFFOLD/scaffold/android/gradlew.bat" "$ROOT/android_app/android/gradlew.bat"
chmod +x "$ROOT/android_app/android/gradlew"
