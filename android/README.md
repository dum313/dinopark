# DinoPark Android

Use Android SDK 36, Build Tools 36.0.0 and a JDK such as the one in Android Studio. Set `ANDROID_HOME` and `JAVA_HOME` if their locations differ from the macOS defaults. Build the HTML in the repository root first. The shell script packages that offline file and verifies its bytes, the package alignment and the APK signature.

```sh
./android/build.sh
```

For a local build, use your own Android Studio debug keystore. A build with a different signing certificate cannot replace an installed official release. The signing key and its rotation history are private. They are never stored in this repository. The public release uses a dedicated key on Android 9 and newer. Rotation preserves upgrades from version 1.2. Older Android versions use the original signer.

## Maintainer release

Increase both the numeric version code and the dotted version name. Build with the matching signing lineage and test on an emulator. A normal source commit does not trigger installation. Only a stable GitHub Release with the correct metadata and signing certificate can be installed.

```sh
npm run build
VERSION_CODE=5 VERSION_NAME=2.1 PUBLISH=1 ./android/build.sh
```

Publish a stable tag matching the version name, for example `v2.1`, in `dum313/dinopark`. The Android release asset must be named `DinoPark.apk`, with its asset label set to `versionCode=5` in this example. Use `DinoPark.html` for the standalone browser version. Use a draft until the files and the release notes are ready. The updater checks the [GitHub release digest](https://docs.github.com/en/rest/releases/assets), version code and signing identity. Forks should change the repository identifier in Updates.java and use their own signing keys.

## Local test device

With the Google APIs arm64-v8a system image for API 36 on Apple Silicon, `./android/emulator.py start` creates a temporary network-isolated test device. Use the serial printed by the script for adb. Install the previous APK, grant no extra permissions for offline play, then install the new APK with `adb -s SERIAL install -r ДиноПарк.apk`. Verify the language, medals and offline animations. Remove only this temporary device with `./android/emulator.py remove`.
