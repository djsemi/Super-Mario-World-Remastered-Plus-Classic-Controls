![Super Mario World Remastered Plus Classic Controls](branding/banner.png)

# Super Mario World Remastered Plus — Classic Controls

An unofficial patch for BTFighter's **v1.1 No Touch UI Android build**, focused on Nintendo-style handheld controls and Android Back navigation.

**Classic Controls: A-button spin jump and Android edge-swipe behavior were confirmed on a Retroid Pocket 6 in v1.1.1.** Version 1.1.2 adds the custom icon, title-screen subtitle, and final app name. Other device configurations are welcome to report their results.

## What changes

- **Custom icon and title-screen “Classic Controls” subtitle**, using the supplied pixel-art branding.
- **A (east face button) → spin jump** for player one, with the Retroid set to Nintendo button layout.
- **B (south face button) → regular jump**. Player setup also uses these mappings instead of assigning both face buttons to regular jump.
- An inward **Android Back edge swipe opens the existing pause menu** during a level or on the world map, instead of allowing Godot to exit. Repeated Back gestures keep it paused; select Resume to continue.
- Back is ignored during transitions/cutscenes that prohibit pausing and outside gameplay. This patch does not add a new launcher or remapping menu.

Physical button labels depend on the handheld's Android controller-layout setting. On an Xbox layout, the same east face button is labelled B.

## Install

[**Download the v1.1.2 APK**](https://github.com/djsemi/Super-Mario-World-Remastered-Plus-Classic-Controls/releases/download/v1.1.2/SMW-Classic-Controls.apk) · [Release notes](https://github.com/djsemi/Super-Mario-World-Remastered-Plus-Classic-Controls/releases/tag/v1.1.2)

Version 1.1.2 uses the same Classic Controls package and release signing key as v1.1.1, so it installs as an update and retains your Classic Controls saves. The custom title-screen badge follows the original logo and disappears during player setup.

It appears as **Super Mario World Remastered+ CC** and installs alongside the original app. Keep the original installation while testing. The test package has its own internal saves, and may ask you to select your own original Super Mario World ROM again. No ROM is supplied here.

## Validation and additional testing

The maintainer confirmed that A-button spin jump works and an edge swipe no longer kills/restarts the game on the Retroid Pocket 6. The GitHub Actions build also passed 14 structural checks and 13 Godot runtime checks. This does not certify every device or gameplay scenario.

Additional useful checks:

1. Normal jump, spin jump from the ground, and running while jumping.
2. Controls after using player/controller setup.
3. An inward edge swipe during a level: pause menu opens, then Resume continues the same level.
4. A second edge swipe while paused: remains paused.
5. Back on the world map and during transitions.

For an issue, include the APK version, device, Android version, controller-layout setting, what you pressed, and what happened.

## Build from the original APK

Requires Python 3, ImageMagick, a JDK with `keytool`, and Android SDK Build Tools (`zipalign`, `apksigner`). No Python packages are required.

```sh
python3 tools/download_input.py
python3 tools/build_patch.py
zipalign -f -p 4 output/SMW-Classic-Controls-unsigned.apk output/SMW-Classic-Controls-aligned.apk

# Create this key once, and retain it privately for future compatible updates.
keytool -genkeypair -keystore test.jks -storetype JKS -alias smw-test \
  -keyalg RSA -keysize 2048 -validity 3650 -dname "CN=SMW Local Test"

apksigner sign --ks test.jks --ks-key-alias smw-test \
  --out output/SMW-Classic-Controls.apk output/SMW-Classic-Controls-aligned.apk
apksigner verify --verbose output/SMW-Classic-Controls.apk
zipalign -c -p 4 output/SMW-Classic-Controls.apk
python3 tools/verify_patch.py
```

Only publish the signed `SMW-Classic-Controls.apk`; unsigned/aligned APKs are intermediate files. Builds signed with different keys cannot update one another in place. Repository CI uses a temporary test key and produces a separately downloadable test artifact; retain one private release key for published updates.

## How it works

The patch edits Godot's binary project settings, redirects the controller-assignment input resources, and adds the small `HandheldFix.gd` autoload. It changes the Android package ID to `com.example.supermarioworldremasteredtest` for separate testing. The original Android engine libraries, DEX, assets, and gameplay scripts are preserved. The build script accepts only the exact upstream APK hash documented in `tools/download_input.py`.

`tools/verify_patch.py` decodes the packaged input settings, checks the patch autoload and resource redirects, and compares unrelated APK entries with the original. These structural checks do not prove gameplay or physical-controller behavior; see `docs/verification.json` for the initial build's results.

## Credits

- [BTFighter / Super-Mario-World-Remastered-Plus](https://github.com/BTFighter/Super-Mario-World-Remastered-Plus): base v1.1 APK and source.
- [JHDev2006 / Super-Mario-World-Remastered-Public](https://github.com/JHDev2006/Super-Mario-World-Remastered-Public): upstream Godot remake.
- The supplied source license credits Douglas Thompson (2023); its ISC notice is retained in `LICENSE`.

This fork retains the upstream game source and adds the handheld patch and build scripts. The original README is preserved in [docs/UPSTREAM_README.md](docs/UPSTREAM_README.md). It is an unofficial community modification, not an official Nintendo release. Existing upstream and third-party assets retain their original ownership and notices.
