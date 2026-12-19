<#
  安装本脚本所在目录（含子目录）里的 AtlanYuey*.ttf / .otf。
  默认只装静态字体；加 -IncludeVariable 连可变字体一起装。
  默认只给当前用户安装（不需要管理员）；加 -AllUsers 给所有用户安装（会请求管理员权限）。
  装过旧版本的话，建议先在 设置 → 个性化 → 字体 里卸载旧版本并重启。

  用法：双击 install-for-all-users.bat（推荐）或 install-for-current-user.bat
        或 powershell -ExecutionPolicy Bypass -File install-atlanyuey-fonts.ps1 [-AllUsers] [-IncludeVariable] [-NoPause]
#>
param([switch]$AllUsers, [switch]$IncludeVariable, [switch]$NoPause)
$ErrorActionPreference = 'Stop'

Add-Type -Namespace AYI -Name Native -MemberDefinition @'
[DllImport("gdi32.dll", CharSet = CharSet.Unicode)]
public static extern int AddFontResourceW(string lpFileName);
[DllImport("user32.dll", CharSet = CharSet.Unicode)]
public static extern System.IntPtr SendMessageTimeoutW(System.IntPtr hWnd, uint Msg, System.UIntPtr wParam,
    System.IntPtr lParam, uint fuFlags, uint uTimeout, out System.UIntPtr lpdwResult);
'@

function Exit-Script($code) {
    if (-not $NoPause) { Read-Host '按回车键退出' | Out-Null }
    exit $code
}

if ($AllUsers) {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    if (-not (New-Object Security.Principal.WindowsPrincipal $id).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        Write-Host '给所有用户安装需要管理员权限，正在请求……' -ForegroundColor Yellow
        try {
            $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"", '-AllUsers')
            if ($IncludeVariable) { $argList += '-IncludeVariable' }
            Start-Process -FilePath 'powershell.exe' -Verb RunAs -ArgumentList $argList | Out-Null
        } catch { Write-Host '没有获得管理员权限，未做任何修改。' -ForegroundColor Red; Exit-Script 1 }
        exit 0
    }
    $dir = Join-Path $env:windir 'Fonts'
    $key = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts'
} else {
    $dir = Join-Path $env:LOCALAPPDATA 'Microsoft\Windows\Fonts'
    $key = 'HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts'
}
New-Item -ItemType Directory -Force -Path $dir | Out-Null
if (-not (Test-Path $key)) { New-Item -Path $key -Force | Out-Null }

$files = @(Get-ChildItem -Path $PSScriptRoot -Recurse -File -Include 'AtlanYuey*.ttf', 'AtlanYuey*.otf')
if (-not $IncludeVariable) { $files = @($files | Where-Object { $_.BaseName -notmatch 'Variable' }) }
if ($files.Count -eq 0) { Write-Host '这个目录里没有 AtlanYuey 字体文件。' -ForegroundColor Red; Exit-Script 1 }

$ok = 0
foreach ($f in $files) {
    $target = Join-Path $dir $f.Name
    try {
        Copy-Item -LiteralPath $f.FullName -Destination $target -Force
    } catch {
        Write-Host "  无法覆盖（文件正在使用）  $($f.Name)：请关闭正在使用它的程序，或卸载旧版本并重启后再试" -ForegroundColor Red
        continue
    }
    $kind = if ($f.Extension -ieq '.otf') { 'OpenType' } else { 'TrueType' }
    $value = if ($AllUsers) { $f.Name } else { $target }
    New-ItemProperty -Path $key -Name "$($f.BaseName) ($kind)" -Value $value -PropertyType String -Force | Out-Null
    [void][AYI.Native]::AddFontResourceW($target)
    Write-Host "  已安装  $($f.Name)"
    $ok++
}
$r = [UIntPtr]::Zero
[void][AYI.Native]::SendMessageTimeoutW([IntPtr]0xffff, 0x001D, [UIntPtr]::Zero, [IntPtr]::Zero, 2, 5000, [ref]$r)
Write-Host ''
Write-Host "完成：安装了 $ok / $($files.Count) 个字体。已经打开的程序需要重开才能看到新字体。" -ForegroundColor Green
Exit-Script 0
