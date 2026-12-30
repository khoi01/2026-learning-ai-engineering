# Check Git, GitHub Desktop and Docker Desktop on Windows.
# Install anything that is missing, then confirm Docker can run.

param(
    [switch]$CheckOnly,
    [switch]$Check
)

if ($Check) { $CheckOnly = $true }

$ErrorActionPreference = "Continue"
$script:Missing = $false
$script:NeedReboot = $false

function Write-Ok($Message) { Write-Host "  OK     $Message" }
function Write-Wait($Message) { Write-Host "  WAIT   $Message" }
function Write-Missing($Message) {
    Write-Host "  MISSING $Message"
    $script:Missing = $true
}

function Refresh-Path {
    $machine = [System.Environment]::GetEnvironmentVariable("Path", "Machine")
    $user = [System.Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$machine;$user"
}

function Test-Command($Name) {
    return [bool](Get-Command $Name -ErrorAction SilentlyContinue)
}

function Test-Admin {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Get-GitHubDesktopPath {
    $candidates = @(
        (Join-Path $env:LOCALAPPDATA "GitHubDesktop\GitHubDesktop.exe"),
        (Join-Path $env:ProgramFiles "GitHub Desktop\GitHubDesktop.exe"),
        (Join-Path ${env:ProgramFiles(x86)} "GitHub Desktop\GitHubDesktop.exe")
    )
    foreach ($path in $candidates) {
        if ($path -and (Test-Path $path)) { return $path }
    }
    return $null
}

function Get-DockerDesktopPath {
    $candidates = @(
        (Join-Path $env:ProgramFiles "Docker\Docker\Docker Desktop.exe"),
        (Join-Path $env:LOCALAPPDATA "Docker\Docker Desktop.exe")
    )
    foreach ($path in $candidates) {
        if ($path -and (Test-Path $path)) { return $path }
    }
    return $null
}

function Test-DockerEngine {
    if (-not (Test-Command "docker")) { return $false }
    docker info 1>$null 2>$null
    return ($LASTEXITCODE -eq 0)
}

function Test-DockerCompose {
    if (-not (Test-Command "docker")) { return $false }
    docker compose version 1>$null 2>$null
    return ($LASTEXITCODE -eq 0)
}

function Test-Winget {
    return (Test-Command "winget")
}

function Install-WingetPackage($Id, $Name) {
    if (-not (Test-Winget)) {
        Write-Missing "winget is not available, so $Name cannot be installed from this script. Install App Installer from the Microsoft Store, then run this script again."
        return $false
    }
    Write-Host "Installing $Name."
    winget install -e --id $Id --accept-package-agreements --accept-source-agreements
    Refresh-Path
    return $true
}

function Ensure-Git {
    Refresh-Path
    if (Test-Command "git") {
        Write-Ok ("Git " + ((git --version) -replace "^git version ", ""))
        return
    }
    if ($CheckOnly) {
        Write-Missing "Git is not installed."
        return
    }
    Install-WingetPackage "Git.Git" "Git" | Out-Null
    Refresh-Path
    if (Test-Command "git") {
        Write-Ok ("Git " + ((git --version) -replace "^git version ", ""))
        return
    }
    $gitExe = "C:\Program Files\Git\cmd\git.exe"
    if (Test-Path $gitExe) {
        $env:Path = "C:\Program Files\Git\cmd;$env:Path"
        Write-Ok ("Git " + ((& $gitExe --version) -replace "^git version ", ""))
        return
    }
    Write-Missing "Git is still missing. Close this window, open a new one, and run the script again."
}

function Ensure-GitHubDesktop {
    if (Get-GitHubDesktopPath) {
        Write-Ok "GitHub Desktop"
        return
    }
    if ($CheckOnly) {
        Write-Missing "GitHub Desktop is not installed."
        return
    }
    Install-WingetPackage "GitHub.GitHubDesktop" "GitHub Desktop" | Out-Null
    if (Get-GitHubDesktopPath) {
        Write-Ok "GitHub Desktop installed"
        return
    }
    Write-Missing "GitHub Desktop is still missing. Close this window, open a new one, and run the script again."
}

function Test-WslReady {
    if (-not (Test-Command "wsl")) { return $false }
    wsl --status 1>$null 2>$null
    return ($LASTEXITCODE -eq 0)
}

function Ensure-Wsl {
    if (Test-WslReady) {
        Write-Ok "WSL"
        return $true
    }
    if ($CheckOnly) {
        Write-Missing "WSL is not ready. Docker Desktop needs WSL 2."
        return $false
    }
    if (-not (Test-Admin)) {
        Write-Missing "WSL needs an Administrator window. Right-click PowerShell, choose Run as administrator, then run this script again."
        return $false
    }
    Write-Host "Installing WSL 2. Windows may ask you to restart."
    wsl --install --no-distribution
    $script:NeedReboot = $true
    if (Test-WslReady) {
        Write-Ok "WSL"
        return $true
    }
    Write-Missing "WSL install started. Restart Windows, then run this script again."
    return $false
}

function Start-DockerDesktop {
    $path = Get-DockerDesktopPath
    if ($path) {
        Start-Process $path | Out-Null
    }
}

function Wait-DockerEngine {
    for ($i = 0; $i -lt 60; $i++) {
        if (Test-DockerEngine) { return $true }
        Start-Sleep -Seconds 2
    }
    return $false
}

function Ensure-Docker {
    Refresh-Path
    $desktop = Get-DockerDesktopPath
    $hasDocker = (Test-Command "docker") -or $desktop

    if (-not $hasDocker) {
        if ($CheckOnly) {
            Write-Missing "Docker Desktop is not installed."
            return
        }
        Ensure-Wsl | Out-Null
        Install-WingetPackage "Docker.DockerDesktop" "Docker Desktop" | Out-Null
        Refresh-Path
        $desktop = Get-DockerDesktopPath
        $hasDocker = (Test-Command "docker") -or $desktop
    } else {
        Ensure-Wsl | Out-Null
    }

    if ($desktop) {
        Write-Ok "Docker Desktop"
    } elseif (Test-Command "docker") {
        Write-Ok "Docker command"
    } else {
        Write-Missing "Docker Desktop is still missing. Restart Windows if the installer asked, then run this script again."
        $script:NeedReboot = $true
        return
    }

    if (Test-DockerEngine) {
        Write-Ok "Docker engine is running"
    } else {
        if ($CheckOnly) {
            Write-Missing "Docker Desktop is installed but not running. Open Docker Desktop, then run this script again."
            return
        }
        Write-Host "Starting Docker Desktop. Accept the license if Windows asks."
        Start-DockerDesktop
        if (Wait-DockerEngine) {
            Write-Ok "Docker engine is running"
        } else {
            Write-Missing "Docker Desktop did not become ready. Open Docker Desktop, wait until it says it is running, then run this script again."
            $script:NeedReboot = $true
            return
        }
    }

    if (Test-DockerCompose) {
        $compose = (docker compose version) -replace "^Docker Compose version ", ""
        Write-Ok "Docker Compose $compose"
    } else {
        Write-Missing "Docker Compose is missing. Open Docker Desktop and wait for it to finish starting."
    }
}

Write-Host "Checking this PC for Git, GitHub Desktop and Docker Desktop."
if ($CheckOnly) {
    Write-Host "Check only. Nothing will be installed."
}
Write-Host ""

Ensure-Git
Ensure-GitHubDesktop
Ensure-Docker

Write-Host ""
if (-not $script:Missing) {
    Write-Host "This PC is ready. From the project folder run:"
    Write-Host "  docker compose up --build -d"
    Write-Host "Then open http://localhost:5000"
    exit 0
}

if ($CheckOnly) {
    Write-Host "Some tools are missing. Run this to install them:"
    Write-Host "  powershell -ExecutionPolicy Bypass -File scripts\setup-windows.ps1"
} else {
    Write-Host "Setup is not finished yet. Fix the MISSING items above, then run this script again."
    if ($script:NeedReboot) {
        Write-Host "If Windows or Docker asked for a restart, restart the PC first."
    }
}
exit 1
