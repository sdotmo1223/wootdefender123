# The account gate (2026-12-11)

The re-signed build plays stock rules, and it made a new guest account. The owner opened
it, saw level 1, and asked where the progress went. This note records the cause, the
evidence, and the choice that follows.

## 1. The lost progress was the account, not the save

Android will not install an APK with a new signing key over the old one. The modded build
therefore needed an uninstall first, and the uninstall dropped the **local** app data.
Cloud progress was never touched; it lives on the server under the Google account.

A re-signed APK also cannot use Google sign-in. The OAuth Android client is registered to
the package name plus the **Play signing SHA-1**. Logcat on the modded build:

```
E/Auth: This android application is not registered to use OAuth2.0 ... SHA-1 certificate fingerprint
I/Unity: [FirebaseManager] Login By Type: firebase_auth_type_google
I/Unity: FirebaseEvent firebase_authed, failed ... GoogleSignIn+SignInException
I/Unity: [FirebaseManager] Login By Type: firebase_auth_type_guest
I/Unity: AuthGuest succeed: C71aYFB2PVdt2gkNQ6CTEzGL4gx2
```

So the modded build ran on a blank guest account. That is why the level was 1.

## 2. Restore, and the evidence that it worked

| step | command | result |
|---|---|---|
| uninstall the modded build | `adb uninstall com.cyberjoy.x3` | `Success` |
| install the Play-signed splits | `adb install-multiple -i com.android.vending apk/*.apk` | `Success` |
| version and installer | `dumpsys package com.cyberjoy.x3` | `8.2.0`, `installerPackageName=com.android.vending` |
| sign-in | logcat | `AuthGoogle succeed: <owner> (<uid>)` — live values in the log file |
| cloud save | logcat | `loadFromStore succeed: 4`, save blob with `version=538` |

The account and its cloud save are back. The guest account (`C71aYFB2...`) is gone.

## 3. What the client can do without a new signature

A runtime Lua channel exists in the shipped payload:

* `hotfix.lua` exports a global `RunCode` that takes JSON with `codeStr` and runs it
  (`loadstring`), or replaces a function by source (`upvaluejoin`, `debug.setupvalue`).
* `Client.lua` has `C.checkRunCode(key)`, which runs a code string taken from the
  `csvCodeRunner` config for keys like `beforePlayer`.
* `GMTools.lua` reads `persistentDataPath/gm_set.json` at load, and `GMTools.loadLuaContent(path)`
  reads a file and runs it with `loadstring`.
* `UIManager.openGM()` toggles `GMPanel`, which can open a Lua file dialog.

None of these is reachable from a released build:

| channel | who can feed it |
|---|---|
| `RunCode` | server push only; no caller in the client |
| `checkRunCode` | strings inside the config bundle, fixed at build time |
| `GMTools.loadLuaContent` | `BattleInLayoutPanel` (battle layout editor) and the GM file dialog |
| `openGM` | defined in `UIManager.lua`, **no caller in Lua and no reference in any `.dex` or `.so`** |

So the safe route (keep the Play signature, keep the account) has no entry point on this
phone. Only a changed APK can alter the Elite panel.

## 4. The choice

| route | account | Elite reveal |
|---|---|---|
| Play build (installed now) | owner's account, progress back | impossible: one card is drawn at the tap |
| re-signed build | guest only, empty profile | possible after the Lua patch (build-chain steps 2-4) |
| root or Frida | owner's account | possible, but the phone (SM-S918U) is not rooted |

**Superseded 2026-12-11.** A fifth Lua sink was found: `ClientExtSaveData.initSourceData`
reads `<persistentDataPath>/<firebaseId>.bin`, decodes it and calls `loadstring`. The
folder is adb-writable. The codec is unsolved, and a live write needs the owner's explicit
yes. Route, evidence and fences: `handoff/HANDOFF-2026-12-11-LIVE-ROUTE.md` §0-§2.
This section stays for the record; it is not the last word.

## 5. If the mod is wanted later

Build and test it on the guest build, on a spare device or with the owner's consent that
the profile is temporary. The work itself is unchanged: decompile
`BattleChoiceTurnTablePanel.lua`, apply the draw-then-apply change, recompile with the
game's LuaJIT version, splice the module and fix the manifest offsets, then repack with
the chain that is now proven (see `docs/flip-all-2026-12-11.md`).
