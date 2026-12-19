<#
  AtlanYuey 字体安装程序。双击 install.bat 运行，按提示选择：
    1. 地区（可多选或全部）  2. 黑体 / 圆体  3. 是否安装可变字体  4. 装给所有用户还是当前用户
  字体包里只有一种可选的问题会自动跳过。

  也可以带参数直接安装，不再询问：
    powershell -ExecutionPolicy Bypass -File install-atlanyuey-fonts.ps1 `
      -Regions SC,TC -Families Sans,R -Variable no -Scope all
  -Regions  SC TC HK JP KR 或 all      -Families  Sans（黑体）R（圆体）或 all
  -Variable yes / no                   -Scope     all（所有用户）/ user（当前用户）
  -DryRun   只列出将要安装的字体，不安装

  装过旧版本的话，建议先在 设置 → 个性化 → 字体 里卸载旧版本并重启。
#>
param([string]$Regions = '', [string]$Families = '', [string]$Variable = '', [string]$Scope = '',
      [switch]$DryRun, [switch]$NoPause)
$ErrorActionPreference = 'Stop'

function Exit-Script($code) {
    if (-not $NoPause) { Read-Host '按回车键退出' | Out-Null }
    exit $code
}

$RegionOrder = @('SC', 'TC', 'HK', 'JP', 'KR')
$RegionName = @{ SC = '简体中文'; TC = '繁体中文（台湾）'; HK = '繁体中文（香港）'; JP = '日文'; KR = '韩文' }
$FamilyName = @{ Sans = '黑体 AtlanYuey Sans'; R = '圆体 AtlanYuey Sans R' }

# 找出包里的字体：AtlanYueySans[R]<SC|TC|HK|JP|KR>[Variable][-字重].ttf
$fonts = @()
foreach ($f in Get-ChildItem -Path $PSScriptRoot -Recurse -File -Include 'AtlanYuey*.ttf', 'AtlanYuey*.otf') {
    if ($f.BaseName -cmatch '^AtlanYueySans(R?)(SC|TC|HK|JP|KR)(Variable)?(-|$)') {
        $fonts += [pscustomobject]@{
            File     = $f
            Family   = $(if ($Matches[1]) { 'R' } else { 'Sans' })
            Region   = $Matches[2]
            Variable = [bool]$Matches[3]
        }
    }
}
if ($fonts.Count -eq 0) { Write-Host '这个文件夹里没有 AtlanYuey 字体文件。' -ForegroundColor Red; Exit-Script 1 }
$haveRegions = @($RegionOrder | Where-Object { $r = $_; @($fonts | Where-Object { $_.Region -eq $r }).Count -gt 0 })
$haveFamilies = @('Sans', 'R' | Where-Object { $fm = $_; @($fonts | Where-Object { $_.Family -eq $fm }).Count -gt 0 })

function Split-Answer($text) { @(($text -split '[\s,，、;；]+') | Where-Object { $_ -ne '' }) }

Write-Host ''
Write-Host '==== AtlanYuey 字体安装 ====' -ForegroundColor Cyan
Write-Host ''

# 1. 地区
if ($Regions -eq '') {
    if ($haveRegions.Count -eq 1) {
        $Regions = $haveRegions[0]
    } else {
        $default = if ($haveRegions -contains 'SC') { 'SC' } else { 'all' }
        while ($true) {
            Write-Host '选择地区（可多选，用空格隔开，例如 1 5；直接回车 = ' -NoNewline
            Write-Host $(if ($default -eq 'SC') { '1' } else { '0' }) -NoNewline
            Write-Host '）：'
            for ($i = 0; $i -lt $haveRegions.Count; $i++) {
                $r = $haveRegions[$i]
                $note = if ($r -eq 'SC') { '（推荐：繁体字、日文假名也能显示）' } elseif ($r -eq 'KR') { '（只有这个版本有韩文字母）' } else { '' }
                Write-Host ("  {0}. {1}{2}" -f ($i + 1), $RegionName[$r], $note)
            }
            Write-Host '  0. 全部'
            $ans = Split-Answer (Read-Host '>')
            if ($ans.Count -eq 0) { $Regions = $default; break }
            if ($ans -contains '0') { $Regions = 'all'; break }
            $picked = @()
            $bad = $false
            foreach ($a in $ans) {
                $n = 0
                if ([int]::TryParse($a, [ref]$n) -and $n -ge 1 -and $n -le $haveRegions.Count) { $picked += $haveRegions[$n - 1] }
                else { $bad = $true }
            }
            if (-not $bad -and $picked.Count -gt 0) { $Regions = ($picked | Select-Object -Unique) -join ','; break }
            Write-Host '输入有误，请重新选择。' -ForegroundColor Yellow
        }
        Write-Host ''
    }
}
$wantRegions = if ($Regions -eq 'all') { $haveRegions } else { @(Split-Answer $Regions | ForEach-Object { $_.ToUpper() }) }

# 2. 黑体 / 圆体
if ($Families -eq '') {
    if ($haveFamilies.Count -eq 1) {
        $Families = $haveFamilies[0]
    } else {
        while ($true) {
            Write-Host '选择字体（直接回车 = 1）：'
            Write-Host '  1. 黑体和圆体'
            Write-Host '  2. 只装黑体 AtlanYuey Sans'
            Write-Host '  3. 只装圆体 AtlanYuey Sans R'
            $a = (Read-Host '>').Trim()
            if ($a -eq '' -or $a -eq '1') { $Families = 'all'; break }
            if ($a -eq '2') { $Families = 'Sans'; break }
            if ($a -eq '3') { $Families = 'R'; break }
            Write-Host '输入有误，请重新选择。' -ForegroundColor Yellow
        }
        Write-Host ''
    }
}
$wantFamilies = if ($Families -eq 'all') { $haveFamilies } else { @(Split-Answer $Families) }

# 3. 可变字体
$chosen = @($fonts | Where-Object { ($wantRegions -contains $_.Region) -and ($wantFamilies -contains $_.Family) })
if ($Variable -eq '') {
    if (@($chosen | Where-Object { $_.Variable }).Count -eq 0) {
        $Variable = 'no'
    } else {
        Write-Host '是否同时安装可变字体？一般不需要：日常使用、Office、字幕用静态字体就够了，'
        Write-Host '可变字体主要用于网页和设计软件。（y = 安装，直接回车 = 不安装）'
        $a = (Read-Host '>').Trim().ToLower()
        $Variable = if ($a -eq 'y' -or $a -eq 'yes' -or $a -eq '是') { 'yes' } else { 'no' }
        Write-Host ''
    }
}
if ($Variable -ne 'yes') { $chosen = @($chosen | Where-Object { -not $_.Variable }) }
if ($chosen.Count -eq 0) { Write-Host '没有符合所选条件的字体。' -ForegroundColor Red; Exit-Script 1 }

# 4. 装给谁
if ($Scope -eq '') {
    while ($true) {
        Write-Host '安装给谁（直接回车 = 1）：'
        Write-Host '  1. 所有用户（推荐：所有程序都能看到，也是替换系统字体的前提；会弹出管理员权限确认）'
        Write-Host '  2. 只给当前用户（不需要管理员；少数老程序、以管理员身份运行的程序看不到）'
        $a = (Read-Host '>').Trim()
        if ($a -eq '' -or $a -eq '1') { $Scope = 'all'; break }
        if ($a -eq '2') { $Scope = 'user'; break }
        Write-Host '输入有误，请重新选择。' -ForegroundColor Yellow
    }
    Write-Host ''
}

$mb = [math]::Round((($chosen | ForEach-Object { $_.File.Length }) | Measure-Object -Sum).Sum / 1MB)
$regionText = ($RegionOrder | Where-Object { $wantRegions -contains $_ } | ForEach-Object { $RegionName[$_] }) -join '、'
$familyText = ('Sans', 'R' | Where-Object { $wantFamilies -contains $_ } | ForEach-Object { $FamilyName[$_] }) -join '、'
Write-Host "将安装：$regionText；$familyText；$(if ($Variable -eq 'yes') { '含可变字体' } else { '只装静态字体' })；" -NoNewline
Write-Host "$(if ($Scope -eq 'all') { '所有用户' } else { '当前用户' })"
Write-Host "共 $($chosen.Count) 个字体文件，约 $mb MB。"

if ($DryRun) {
    $chosen | ForEach-Object { Write-Host "  $($_.File.Name)" }
    exit 0
}

# 所有用户：需要管理员权限，带着已选的选项重新启动自己
if ($Scope -eq 'all') {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    if (-not (New-Object Security.Principal.WindowsPrincipal $id).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        Write-Host '正在请求管理员权限……' -ForegroundColor Yellow
        $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"",
                     '-Regions', ($wantRegions -join ','), '-Families', ($wantFamilies -join ','),
                     '-Variable', $Variable, '-Scope', 'all')
        try {
            Start-Process -FilePath 'powershell.exe' -Verb RunAs -ArgumentList $argList | Out-Null
        } catch { Write-Host '没有获得管理员权限，未做任何修改。' -ForegroundColor Red; Exit-Script 1 }
        Write-Host '已在新窗口里继续安装，这个窗口可以关闭。'
        exit 0
    }
    $dir = Join-Path $env:windir 'Fonts'
    $key = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts'
} else {
    $dir = Join-Path $env:LOCALAPPDATA 'Microsoft\Windows\Fonts'
    $key = 'HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts'
}

Add-Type -Namespace AYI -Name Native -MemberDefinition @'
[DllImport("gdi32.dll", CharSet = CharSet.Unicode)]
public static extern int AddFontResourceW(string lpFileName);
[DllImport("user32.dll", CharSet = CharSet.Unicode)]
public static extern System.IntPtr SendMessageTimeoutW(System.IntPtr hWnd, uint Msg, System.UIntPtr wParam,
    System.IntPtr lParam, uint fuFlags, uint uTimeout, out System.UIntPtr lpdwResult);
'@

New-Item -ItemType Directory -Force -Path $dir | Out-Null
if (-not (Test-Path $key)) { New-Item -Path $key -Force | Out-Null }

Write-Host ''
$ok = 0
foreach ($item in $chosen) {
    $f = $item.File
    $target = Join-Path $dir $f.Name
    try {
        Copy-Item -LiteralPath $f.FullName -Destination $target -Force
    } catch {
        Write-Host "  无法覆盖（文件正在使用）  $($f.Name)：请关闭正在使用它的程序，或卸载旧版本并重启后再试" -ForegroundColor Red
        continue
    }
    $kind = if ($f.Extension -ieq '.otf') { 'OpenType' } else { 'TrueType' }
    $value = if ($Scope -eq 'all') { $f.Name } else { $target }
    New-ItemProperty -Path $key -Name "$($f.BaseName) ($kind)" -Value $value -PropertyType String -Force | Out-Null
    [void][AYI.Native]::AddFontResourceW($target)
    Write-Host "  已安装  $($f.Name)"
    $ok++
}
$r = [UIntPtr]::Zero
[void][AYI.Native]::SendMessageTimeoutW([IntPtr]0xffff, 0x001D, [UIntPtr]::Zero, [IntPtr]::Zero, 2, 5000, [ref]$r)
Write-Host ''
Write-Host "完成：安装了 $ok / $($chosen.Count) 个字体。已经打开的程序需要重开才能看到新字体。" -ForegroundColor Green
Exit-Script 0
