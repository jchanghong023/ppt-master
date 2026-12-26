& {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'

    $missing = @()
    $git = Get-Command git -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $git) {
        $missing += '未找到 Git。请先安装 Git：https://git-scm.com/download/win'
    }
    if (-not (Get-Command omp -CommandType Application,ExternalScript -ErrorAction SilentlyContinue)) {
        $missing += '未找到 OMP。请先安装 OMP：https://omp.sh/'
    }
    if ($missing) { throw ($missing -join [Environment]::NewLine) }

    $agent = $env:PI_CODING_AGENT_DIR
    if (-not $agent) {
        $config = $env:PI_CONFIG_DIR
        if (-not $config) { $config = Join-Path $HOME '.omp' }
        $agent = Join-Path $config 'agent'
    }
    $skills = Join-Path $agent 'skills'
    $target = Join-Path $skills 'ppt-master'
    $work = Join-Path $agent ([IO.Path]::GetRandomFileName())
    $repo = Join-Path $work 'repo'
    $skill = Join-Path $repo 'skills\ppt-master'
    $backup = "$work.old"
    $tls = [Net.ServicePointManager]::SecurityProtocol
    try {
        Write-Host '[1/3] 正在获取 PPT Master...'
        [void][IO.Directory]::CreateDirectory($work)
        & $git.Source -c core.longpaths=true clone --quiet --depth 1 --branch main https://github.com/jchanghong023/ppt-master.git $repo
        if ($LASTEXITCODE -ne 0) { throw '下载 PPT Master 失败，请检查 GitHub 连接。' }

        Write-Host '[2/3] 正在准备独立的 Python 环境...'
        $version = '3.13.17'
        $sha256 = 'dce409744b088f94c6e37ba41f8100c384c27e029e843237364c602d30d475e5'
        $archive = Join-Path $work 'python.zip'
        [Net.ServicePointManager]::SecurityProtocol = $tls -bor [Net.SecurityProtocolType]::Tls12
        Invoke-WebRequest -UseBasicParsing -Uri "https://api.nuget.org/v3-flatcontainer/python/$version/python.$version.nupkg" -OutFile $archive
        # Get-FileHash can be unavailable under Windows PowerShell's default script policy.
        $hasher = [Security.Cryptography.SHA256]::Create()
        $stream = [IO.File]::OpenRead($archive)
        try {
            $digest = [BitConverter]::ToString($hasher.ComputeHash($stream)).Replace('-', '')
        } finally {
            $stream.Dispose()
            $hasher.Dispose()
        }
        if ($digest -ne $sha256) {
            throw 'Python 安装包校验失败。'
        }
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        [IO.Compression.ZipFile]::ExtractToDirectory($archive, (Join-Path $work 'runtime'))
        [IO.Directory]::Move((Join-Path $work 'runtime\tools'), (Join-Path $skill '.python'))
        $python = Join-Path $skill '.python\python.exe'

        Write-Host '[3/3] 正在安装并检查 Python 依赖...'
        & $python -I -m pip --isolated --disable-pip-version-check install --quiet --no-warn-script-location --no-compile --only-binary=:all: -r (Join-Path $skill 'requirements.txt')
        if ($LASTEXITCODE -ne 0) { throw '安装 Python 依赖失败，请检查上方的 pip 提示。' }
        & $python -I -m pip --isolated check
        if ($LASTEXITCODE -ne 0) { throw 'Python 依赖检查失败。' }
        & $python -Es (Join-Path $skill 'scripts\attribution_guard.py')
        if ($LASTEXITCODE -ne 0) { throw 'PPT Master 检查失败。' }

        # Keep the old skill outside the staging tree until the new directory is in place.
        [void][IO.Directory]::CreateDirectory($skills)
        $replace = [IO.Directory]::Exists($target)
        if ($replace) { [IO.Directory]::Move($target, $backup) }
        try {
            [IO.Directory]::Move($skill, $target)
        } catch {
            if ($replace) { [IO.Directory]::Move($backup, $target) }
            throw
        }
        if ($replace) {
            # Directory.Delete removes directory links without traversing their targets.
            try { [IO.Directory]::Delete($backup, $true) }
            catch { Write-Warning "旧版目录未能清理：$backup" }
        }
        Write-Host "安装完成：$target"
        Write-Host '重启 OMP 后输入：/skill:ppt-master 把 report.pdf 做成可编辑的 PPT'
    } finally {
        [Net.ServicePointManager]::SecurityProtocol = $tls
        if (Test-Path -LiteralPath $work) {
            Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction Continue
        }
    }
}
