<#
  删除所有 AtlanYuey 开头的字体（旧版 AtlanYuey-Sans / AtlanYuey-Sans-N 与本项目各版本）。

  用法：双击同目录的 uninstall-atlanyuey-fonts.bat
        或 powershell -ExecutionPolicy Bypass -File uninstall-atlanyuey-fonts.ps1 [-Yes] [-NoPause]

  查找范围：
    所有用户  C:\Windows\Fonts                            + HKLM\...\Windows NT\CurrentVersion\Fonts
    当前用户  %LOCALAPPDATA%\Microsoft\Windows\Fonts      + HKCU\...\Windows NT\CurrentVersion\Fonts
  条件：注册表项名称以 AtlanYuey 开头，或字体文件名包含 AtlanYuey。
  先列出清单，确认后才删除。删除系统字体需要管理员权限，脚本会自动请求。
#>
param([switch]$Yes, [switch]$NoPause)
$ErrorActionPreference = 'Stop'
$Pattern = 'AtlanYuey'

Add-Type -Namespace AY -Name Native -MemberDefinition @'
[DllImport("gdi32.dll", CharSet = CharSet.Unicode)]
public static extern int RemoveFontResourceW(string lpFileName);
[DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
public static extern bool MoveFileExW(string lpExistingFileName, string lpNewFileName, int dwFlags);
[DllImport("user32.dll", CharSet = CharSet.Unicode)]
public static extern System.IntPtr SendMessageTimeoutW(System.IntPtr hWnd, uint Msg, System.UIntPtr wParam,
    System.IntPtr lParam, uint fuFlags, uint uTimeout, out System.UIntPtr lpdwResult);
'@

function Test-Admin {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    (New-Object Security.Principal.WindowsPrincipal $id).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Exit-Script($code) {
    if (-not $NoPause) { Read-Host '按回车键退出' | Out-Null }
    exit $code
}

$scopes = @(
    @{ Name = '所有用户'; System = $true;
       Key = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts'; Dir = Join-Path $env:windir 'Fonts' },
    @{ Name = '当前用户'; System = $false;
       Key = 'HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts';
       Dir = Join-Path $env:LOCALAPPDATA 'Microsoft\Windows\Fonts' }
)

# ---- 收集 -------------------------------------------------------------------
$items = New-Object System.Collections.Generic.List[object]
foreach ($s in $scopes) {
    $seen = @{}
    if (Test-Path $s.Key) {
        $props = Get-ItemProperty -Path $s.Key
        foreach ($p in $props.PSObject.Properties) {
            if ($p.Name -like 'PS*') { continue }
            $file = [string]$p.Value
            $leaf = Split-Path $file -Leaf
            if ($p.Name -like "$Pattern*" -or $leaf -like "*$Pattern*") {
                $path = if ([IO.Path]::IsPathRooted($file)) { $file } else { Join-Path $s.Dir $file }
                $items.Add([pscustomobject]@{ Scope = $s.Name; System = $s.System; Key = $s.Key;
                                              Value = $p.Name; Path = $path })
                $seen[$path.ToLower()] = $true
            }
        }
    }
    if (Test-Path $s.Dir) {
        Get-ChildItem -Path $s.Dir -File -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -like "*$Pattern*" -and -not $seen.ContainsKey($_.FullName.ToLower()) } |
            ForEach-Object {
                $items.Add([pscustomobject]@{ Scope = $s.Name; System = $s.System; Key = $null;
                                              Value = $null; Path = $_.FullName })
            }
    }
}

if ($items.Count -eq 0) {
    Write-Host '没有找到 AtlanYuey 开头的字体。' -ForegroundColor Green
    Exit-Script 0
}

Write-Host "找到 $($items.Count) 个 AtlanYuey 字体：" -ForegroundColor Cyan
$items | ForEach-Object {
    $name = if ($_.Value) { $_.Value } else { '（无注册表项）' }
    Write-Host ("  [{0}] {1}`n          {2}" -f $_.Scope, $name, $_.Path)
}

# ---- 权限 -------------------------------------------------------------------
if (($items | Where-Object System) -and -not (Test-Admin)) {
    Write-Host ''
    Write-Host '其中有安装给所有用户的字体，需要管理员权限，正在请求……' -ForegroundColor Yellow
    $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"")
    if ($Yes) { $argList += '-Yes' }
    try { Start-Process -FilePath 'powershell.exe' -ArgumentList $argList -Verb RunAs | Out-Null }
    catch { Write-Host '没有获得管理员权限，未做任何修改。' -ForegroundColor Red; Exit-Script 1 }
    exit 0
}

if (-not $Yes) {
    Write-Host ''
    $answer = Read-Host '确认删除以上全部字体？输入 Y 并回车确认'
    if ($answer -notmatch '^[Yy]') { Write-Host '已取消，未做任何修改。'; Exit-Script 0 }
}

# ---- 删除 -------------------------------------------------------------------
$pending = 0; $failed = 0
foreach ($it in $items) {
    for ($i = 0; $i -lt 4; $i++) { if ([AY.Native]::RemoveFontResourceW($it.Path) -eq 0) { break } }
    if ($it.Key) { Remove-ItemProperty -Path $it.Key -Name $it.Value -ErrorAction SilentlyContinue }
    if (Test-Path -LiteralPath $it.Path) {
        try {
            Remove-Item -LiteralPath $it.Path -Force
            Write-Host "  已删除  $($it.Path)"
        } catch {
            # 文件正被使用：重启时删除（需要管理员权限）
            if ((Test-Admin) -and [AY.Native]::MoveFileExW($it.Path, $null, 4)) {
                Write-Host "  重启后删除  $($it.Path)" -ForegroundColor Yellow
                $pending++
            } else {
                Write-Host "  无法删除（文件正在使用）  $($it.Path)" -ForegroundColor Red
                $failed++
            }
        }
    } else {
        Write-Host "  已移除注册表项  $($it.Value)"
    }
}

$r = [UIntPtr]::Zero
[void][AY.Native]::SendMessageTimeoutW([IntPtr]0xffff, 0x001D, [UIntPtr]::Zero, [IntPtr]::Zero, 2, 5000, [ref]$r)

Write-Host ''
if ($failed -gt 0) {
    Write-Host "有 $failed 个文件正在使用，未能删除：请关闭所有程序或重启后再运行一次。" -ForegroundColor Red
} elseif ($pending -gt 0) {
    Write-Host "完成。有 $pending 个文件正在使用，将在重启后删除。安装新字体前请先重启。" -ForegroundColor Yellow
} else {
    Write-Host '完成。建议重启电脑（或至少重开正在使用这些字体的程序）后再安装新字体。' -ForegroundColor Green
}
Exit-Script 0
