#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCAFFOLD="$(mktemp -d)"
trap 'rm -rf "$SCAFFOLD"' EXIT
flutter create --platforms=android --project-name media_market --org com.mediamarket --no-pub "$SCAFFOLD/scaffold"
cp "$SCAFFOLD/scaffold/android/gradle/wrapper/gradle-wrapper.jar" "$ROOT/android_app/android/gradle/wrapper/"
cp "$SCAFFOLD/scaffold/android/gradle/wrapper/gradle-wrapper.properties" "$ROOT/android_app/android/gradle/wrapper/"
cp "$SCAFFOLD/scaffold/android/gradlew" "$ROOT/android_app/android/gradlew"
cp "$SCAFFOLD/scaffold/android/gradlew.bat" "$ROOT/android_app/android/gradlew.bat"
# Keep the checked-in app IDs and sources, but use the plugin/repository setup
# and Gradle versions generated for the Flutter SDK selected by CI.
cp "$SCAFFOLD/scaffold/android/settings.gradle" "$ROOT/android_app/android/settings.gradle"
cp "$SCAFFOLD/scaffold/android/build.gradle" "$ROOT/android_app/android/build.gradle"
cp "$SCAFFOLD/scaffold/android/gradle.properties" "$ROOT/android_app/android/gradle.properties"
chmod +x "$ROOT/android_app/android/gradlew"
