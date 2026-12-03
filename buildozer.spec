[app]
title = Photo Calc
package.name = photocalc
package.domain = org.example
source.dir = .
source.include_exts = py
version = 0.1
requirements = python3==3.11.5,hostpython3==3.11.5,kivy==2.3.0,pillow,requests,urllib3,idna,charset-normalizer,certifi,pyjnius,android
p4a.branch = v2024.01.21
android.ndk = 25b
orientation = landscape
fullscreen = 0
android.permissions = CAMERA,INTERNET
android.api = 33
android.minapi = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 1
