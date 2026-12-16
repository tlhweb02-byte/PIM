# rako.im 乔丹场景图上传工具：一键安装运行环境（Python 3 + Pillow），走国内镜像
# - 没有 Python：从 npmmirror（国内镜像）下载官方安装包，失败再从 python.org 下载；
#   核对 SHA-256 和 Windows 数字签名（Python Software Foundation）后静默安装，只装给当前用户，不需要管理员权限；
# - pip 设为清华镜像（阿里云备用），用它安装 / 更新 Pillow（压缩表格里的图片用）。
# 用法：双击「安装运行环境.bat」；「上传乔丹场景图.bat」发现缺环境时也会自动调用本脚本。
# 参数 -Yes 不再询问；-DownloadOnly 只下载并校验安装包、不安装（测试用）。
param([switch]$Yes, [switch]$DownloadOnly)

# PowerShell 5.1 里 Stop 会把 pip 写到 stderr 的提示也当成错误中断，所以用 Continue，靠退出码判断
$ErrorActionPreference = "Continue"
$ProgressPreference = "SilentlyContinue"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$PyVersion = "3.13.17"
$PySha256 = "5da012101ba2e17113a9a1cd901e9ce1441086f2b7ecb5de06ec94163899a190"  # python.org 官方 python-3.13.17-amd64.exe
$PyUrls = @(
  "https://registry.npmmirror.com/-/binary/python/$PyVersion/python-$PyVersion-amd64.exe",
  "https://www.python.org/ftp/python/$PyVersion/python-$PyVersion-amd64.exe"
)
$PipMirrors = @(
  @{ Url = "https://pypi.tuna.tsinghua.edu.cn/simple"; Host = "pypi.tuna.tsinghua.edu.cn" },
  @{ Url = "https://mirrors.aliyun.com/pypi/simple/"; Host = "mirrors.aliyun.com" }
)

function Test-Python([string]$Exe, [string[]]$Pre = @()) {
  # 能真正运行 Python 3 才算有（微软商店那个 python.exe 占位程序不算）
  try {
    $out = & $Exe @Pre -c "import sys; print(sys.version_info[0])" 2>$null
    return ($LASTEXITCODE -eq 0 -and "$out".Trim() -eq "3")
  } catch { return $false }
}

function Find-Python {
  if (Get-Command py -ErrorAction SilentlyContinue) {
    if (Test-Python "py" @("-3")) { return @{ Exe = "py"; Pre = @("-3") } }
  }
  if (Get-Command python -ErrorAction SilentlyContinue) {
    if (Test-Python "python") { return @{ Exe = "python"; Pre = @() } }
  }
  $dirs = Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*" -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending
  foreach ($d in $dirs) {
    $exe = Join-Path $d.FullName "python.exe"
    if ((Test-Path $exe) -and (Test-Python $exe)) { return @{ Exe = $exe; Pre = @() } }
  }
  return $null
}

function Get-PythonInstaller {
  $file = Join-Path $env:TEMP "python-$PyVersion-amd64.exe"
  foreach ($url in $PyUrls) {
    Write-Host "  下载：$url"
    try {
      Invoke-WebRequest -Uri $url -OutFile $file -UseBasicParsing -TimeoutSec 600 -ErrorAction Stop
    } catch {
      Write-Host "  下载失败：$($_.Exception.Message)，换下一个地址" -ForegroundColor Yellow
      continue
    }
    $sha = (Get-FileHash $file -Algorithm SHA256).Hash.ToLower()
    if ($sha -ne $PySha256) {
      Write-Host "  文件校验不对（和 python.org 官方安装包不一致），不用它，换下一个地址" -ForegroundColor Yellow
      Remove-Item $file -Force -ErrorAction SilentlyContinue
      continue
    }
    $sig = Get-AuthenticodeSignature $file
    if ($sig.Status -ne "Valid" -or $sig.SignerCertificate.Subject -notmatch "Python Software Foundation") {
      Write-Host "  数字签名不对，不用它" -ForegroundColor Yellow
      Remove-Item $file -Force -ErrorAction SilentlyContinue
      continue
    }
    Write-Host "  已下载并核对：SHA-256 与官方一致，数字签名 Python Software Foundation" -ForegroundColor Green
    return $file
  }
  throw "Python 安装包下载失败，请检查网络后重试，或到 https://www.python.org/downloads/ 手动下载安装（勾选 Add python.exe to PATH）。"
}

trap { Write-Host "`n出错：$($_.Exception.Message)" -ForegroundColor Red; exit 1 }
Write-Host "== rako.im 乔丹场景图上传工具：安装运行环境 ==`n"
$py = Find-Python
if ($DownloadOnly) {
  $file = Get-PythonInstaller
  Remove-Item $file -Force
  Write-Host "只下载校验，没有安装。"
  exit 0
}

if (-not $py) {
  Write-Host "没找到 Python 3，将从国内镜像下载 Python $PyVersion（约 30MB）并安装到当前用户（不需要管理员权限）。"
  if (-not $Yes) {
    $answer = Read-Host "继续吗？输入 Y 回车继续"
    if ($answer -notmatch "^[Yy]") { Write-Host "已取消。"; exit 1 }
  }
  $file = Get-PythonInstaller
  Write-Host "  正在安装 Python $PyVersion（约 1～2 分钟）……"
  $installArgs = "/quiet InstallAllUsers=0 PrependPath=1 Include_launcher=1 InstallLauncherAllUsers=0 Include_test=0 Include_doc=0 SimpleInstall=1"
  $p = Start-Process -FilePath $file -ArgumentList $installArgs -Wait -PassThru -ErrorAction Stop
  Remove-Item $file -Force -ErrorAction SilentlyContinue
  if ($p.ExitCode -ne 0) { throw "Python 安装失败（代码 $($p.ExitCode)）。" }
  $py = Find-Python
  if (-not $py) { throw "Python 装好了但找不到，请重新打开这个窗口再试。" }
  Write-Host "  Python 安装完成。" -ForegroundColor Green
} else {
  $ver = & $py.Exe @($py.Pre) -c "import sys; print('%d.%d.%d' % sys.version_info[:3])"
  Write-Host "已有 Python $ver"
}

# pip 走国内镜像（写进当前用户的 pip 配置，以后 pip install 都走这里）
$mirror = $PipMirrors[0]
& $py.Exe @($py.Pre) -m pip config set global.index-url $mirror.Url 2>$null | Out-Null
& $py.Exe @($py.Pre) -m pip config set global.trusted-host $mirror.Host 2>$null | Out-Null
Write-Host "pip 已设为清华镜像：$($mirror.Url)"

$hasPil = $false
& $py.Exe @($py.Pre) -c "import PIL" 2>$null
if ($LASTEXITCODE -eq 0) { $hasPil = $true; Write-Host "已有 Pillow" }
if (-not $hasPil) {
  foreach ($m in $PipMirrors) {
    Write-Host "安装 Pillow（$($m.Url)）……"
    & $py.Exe @($py.Pre) -m pip install --user --disable-pip-version-check --quiet pillow -i $m.Url --trusted-host $m.Host
    if ($LASTEXITCODE -eq 0) { $hasPil = $true; break }
    Write-Host "  这个镜像没装上，换下一个" -ForegroundColor Yellow
  }
  if ($hasPil) { Write-Host "Pillow 安装完成。" -ForegroundColor Green }
  else { Write-Host "Pillow 没装上：工具照样能用，只是不压缩表格里的图片。" -ForegroundColor Yellow }
}
Write-Host "`n运行环境就绪：把运营表拖到「上传乔丹场景图.bat」上即可。" -ForegroundColor Green
exit 0
