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
# and Gradle versions generated for the Flutter SDK selected by CI. Flutter may
# generate either Groovy or Kotlin DSL project scripts depending on its version.
copy_gradle_script() {
  local name="$1"
  local source="$SCAFFOLD/scaffold/android/$name.gradle"
  local target="$ROOT/android_app/android/$name.gradle"
  if [[ -f "$source" ]]; then
    cp "$source" "$target"
    rm -f "$ROOT/android_app/android/$name.gradle.kts"
  elif [[ -f "$SCAFFOLD/scaffold/android/$name.gradle.kts" ]]; then
    cp "$SCAFFOLD/scaffold/android/$name.gradle.kts" "$ROOT/android_app/android/$name.gradle.kts"
    rm -f "$target"
  else
    echo "Flutter scaffold is missing $name Gradle settings" >&2
    find "$SCAFFOLD/scaffold/android" -maxdepth 2 -type f -print >&2
    return 1
  fi
}
copy_gradle_script settings
copy_gradle_script build
cp "$SCAFFOLD/scaffold/android/gradle.properties" "$ROOT/android_app/android/gradle.properties"
chmod +x "$ROOT/android_app/android/gradlew"
