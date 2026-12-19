@echo off
rem Install the AtlanYuey static fonts for the current user only (no administrator rights needed)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install-atlanyuey-fonts.ps1" %*
