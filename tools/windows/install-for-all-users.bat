@echo off
rem Install the AtlanYuey static fonts for all users (recommended; asks for administrator rights)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install-atlanyuey-fonts.ps1" -AllUsers %*
