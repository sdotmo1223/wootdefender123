# Save schema — NOT OBTAINABLE from this machine, and here is exactly why

Requested: shared_prefs dump, .db table list, or `sqlite3 .schema`.
**None exists, and none can be produced without changing the device state.**

## What was tried / checked
| probe | result |
|---|---|
| `find` for `*.db`, `shared_prefs`, `*.xml` under all project dirs | 0 files |
| `adb devices` | **empty list** — no phone attached to this PC right now |
| manifest `android:debuggable` | **`false`** (line 158 of review/05) → `adb shell run-as` is impossible |
| app data dir `/data/data/com.cyberjoy.x3` | requires root; device is a US S918U, bootloader locked, no `su` (README) |

So a save dump needs one of: a rooted device, an emulator with the game
installed, or `android:allowBackup` extraction via adb backup — note the
manifest **does** set `allowBackup=true`, which is the least invasive route
(still a device action, not done here).

## What the APK says about persistence (static, verified)
- `lib/arm64-v8a/libsqlite3.so` is shipped → a SQLite path exists somewhere in the Unity layer.
- `extractNativeLibs` is **true** in the manifest, so native libs are unpacked to the app dir.
- Payment permission `com.android.vending.BILLING` is declared; no receipt-validation code appears in the decoded modules.
- 23 native libs total: libFirebaseCppAnalytics.so, libFirebaseCppApp-14_1_0.so, libFirebaseCppAppCheck.so, libFirebaseCppAuth.so, libFirebaseCppCrashlytics.so, libFirebaseCppFirestore.so, libFramework.so, lib_burst_generated.so, libapplovin-native-crash-reporter.so, libcrashlytics-common.so, libcrashlytics-handler.so, libcrashlytics-trampoline.so, libcrashlytics.so, libdatastore_shared_counter.so, libfmod.so, libfmodstudio.so, libil2cpp.so, libmain.so, libnative-googlesignin.so, libresonanceaudio.so, libsqlite3.so, libtolua.so, libunity.so

A stock Unity Android build writes player state to
`/data/data/<pkg>/shared_prefs/<pkg>.v2.playerprefs.xml` (PlayerPrefs) and any
SQLite DB to `/data/data/<pkg>/databases/`. **That path is inference from the
engine, not an observed dump** — do not treat it as the schema.

## To actually get it (unchanged, read-only-ish, for the reviewer)
```bash
# rooted device or emulator with the app installed
adb root
adb shell ls -l /data/data/com.cyberjoy.x3/
adb shell cat /data/data/com.cyberjoy.x3/shared_prefs/*.xml
adb shell 'sqlite3 /data/data/com.cyberjoy.x3/databases/*.db .schema'
adb pull /data/data/com.cyberjoy.x3/databases/ ./db/
# non-root alternative (manifest has allowBackup=true):
adb backup -f rogue.ab -noapk com.cyberjoy.x3   # then abe / adb-backup-extractor
```
