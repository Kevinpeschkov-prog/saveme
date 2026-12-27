[app]
title = SaveMe
package.name = saveme
package.domain = io.github.kevinpeschkovprog
source.dir = .
source.include_exts = py
version = 0.1
requirements = python3,kivy==2.3.1,plyer,pyjnius
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,VIBRATE,POST_NOTIFICATIONS,SEND_SMS,ACCESS_FINE_LOCATION,ACCESS_COARSE_LOCATION
android.api = 34
android.minapi = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = True
p4a.branch = develop

[buildozer]
log_level = 2
