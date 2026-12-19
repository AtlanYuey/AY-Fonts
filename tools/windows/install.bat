@echo off
rem AtlanYuey font installer: asks which fonts to install, then installs them
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install-atlanyuey-fonts.ps1" %*
