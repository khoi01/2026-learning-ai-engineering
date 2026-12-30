#!/usr/bin/env bash
# Check Git, GitHub Desktop and Docker Desktop on a Mac.
# Install anything that is missing, then confirm Docker can run.

set -u

CHECK_ONLY=0
if [[ "${1:-}" == "--check" ]]; then
  CHECK_ONLY=1
fi

MISSING=0
NEED_REBOOT=0

say() { printf '%s\n' "$*"; }
ok() { printf '  OK     %s\n' "$*"; }
warn() { printf '  WAIT   %s\n' "$*"; }
fail() { printf '  MISSING %s\n' "$*"; MISSING=1; }

have_cmd() { command -v "$1" >/dev/null 2>&1; }

refresh_path() {
  if [[ -x /opt/homebrew/bin/brew ]]; then
    eval "$(/opt/homebrew/bin/brew shellenv)"
  elif [[ -x /usr/local/bin/brew ]]; then
    eval "$(/usr/local/bin/brew shellenv)"
  fi
}

brew_cmd() {
  refresh_path
  have_cmd brew
}

github_desktop_installed() {
  [[ -d "/Applications/GitHub Desktop.app" || -d "$HOME/Applications/GitHub Desktop.app" ]]
}

docker_desktop_installed() {
  [[ -d "/Applications/Docker.app" || -d "$HOME/Applications/Docker.app" ]]
}

docker_engine_ready() {
  have_cmd docker && docker info >/dev/null 2>&1
}

docker_compose_ready() {
  have_cmd docker && docker compose version >/dev/null 2>&1
}

ensure_homebrew() {
  if brew_cmd; then
    ok "Homebrew $(brew --version | head -n 1)"
    return 0
  fi
  if [[ "$CHECK_ONLY" -eq 1 ]]; then
    fail "Homebrew is not installed. Re-run without --check to install it."
    return 1
  fi
  say "Installing Homebrew. macOS may ask for your password."
  NONINTERACTIVE=1 /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  refresh_path
  if brew_cmd; then
    ok "Homebrew installed"
    return 0
  fi
  fail "Homebrew install did not finish. Open a new Terminal window and run this script again."
  return 1
}

ensure_git() {
  if have_cmd git && git --version >/dev/null 2>&1; then
    ok "Git $(git --version | awk '{print $3}')"
    return 0
  fi
  if [[ "$CHECK_ONLY" -eq 1 ]]; then
    fail "Git is not installed."
    return 1
  fi
  say "Installing Git."
  if ! xcode-select -p >/dev/null 2>&1; then
    say "Installing Apple Command Line Tools. Finish the macOS dialog, then run this script again."
    xcode-select --install >/dev/null 2>&1 || true
    fail "Git still needs the Command Line Tools install to finish."
    return 1
  fi
  if ensure_homebrew; then
    brew install git
  fi
  refresh_path
  if have_cmd git && git --version >/dev/null 2>&1; then
    ok "Git $(git --version | awk '{print $3}')"
    return 0
  fi
  fail "Git is still missing. Open a new Terminal window and run this script again."
  return 1
}

ensure_github_desktop() {
  if github_desktop_installed; then
    ok "GitHub Desktop"
    return 0
  fi
  if [[ "$CHECK_ONLY" -eq 1 ]]; then
    fail "GitHub Desktop is not installed."
    return 1
  fi
  if ! ensure_homebrew; then
    fail "GitHub Desktop needs Homebrew."
    return 1
  fi
  say "Installing GitHub Desktop."
  brew install --cask github
  if github_desktop_installed; then
    ok "GitHub Desktop installed"
    return 0
  fi
  fail "GitHub Desktop is still missing."
  return 1
}

start_docker_desktop() {
  if docker_desktop_installed; then
    open -a Docker >/dev/null 2>&1 || open "/Applications/Docker.app" >/dev/null 2>&1 || true
  fi
}

wait_for_docker() {
  local i
  for i in $(seq 1 60); do
    if docker_engine_ready; then
      return 0
    fi
    sleep 2
  done
  return 1
}

ensure_docker() {
  local installed=0
  if docker_desktop_installed || have_cmd docker; then
    installed=1
  fi

  if [[ "$installed" -eq 0 ]]; then
    if [[ "$CHECK_ONLY" -eq 1 ]]; then
      fail "Docker Desktop is not installed."
      return 1
    fi
    if ! ensure_homebrew; then
      fail "Docker Desktop needs Homebrew."
      return 1
    fi
    say "Installing Docker Desktop."
    brew install --cask docker
  fi

  if docker_desktop_installed; then
    ok "Docker Desktop"
  elif have_cmd docker; then
    ok "Docker command"
  else
    fail "Docker Desktop is still missing."
    return 1
  fi

  if docker_engine_ready; then
    ok "Docker engine is running"
  else
    if [[ "$CHECK_ONLY" -eq 1 ]]; then
      fail "Docker Desktop is installed but not running. Open Docker Desktop, then run this script again."
      return 1
    fi
    say "Starting Docker Desktop. Accept the license if macOS asks."
    start_docker_desktop
    if wait_for_docker; then
      ok "Docker engine is running"
    else
      fail "Docker Desktop did not become ready. Open Docker Desktop, wait until it says it is running, then run this script again."
      NEED_REBOOT=1
      return 1
    fi
  fi

  if docker_compose_ready; then
    ok "Docker Compose $(docker compose version --short 2>/dev/null || docker compose version | awk '{print $NF}')"
  else
    fail "Docker Compose is missing. Open Docker Desktop and wait for it to finish starting."
    return 1
  fi
}

say "Checking this Mac for Git, GitHub Desktop and Docker Desktop."
if [[ "$CHECK_ONLY" -eq 1 ]]; then
  say "Check only. Nothing will be installed."
fi
say ""

ensure_git || true
ensure_github_desktop || true
ensure_docker || true

say ""
if [[ "$MISSING" -eq 0 ]]; then
  say "This Mac is ready. From the project folder run:"
  say "  docker compose up --build -d"
  say "Then open http://localhost:5000"
  exit 0
fi

if [[ "$CHECK_ONLY" -eq 1 ]]; then
  say "Some tools are missing. Run this to install them:"
  say "  bash scripts/setup-macos.sh"
else
  say "Setup is not finished yet. Fix the MISSING items above, then run this script again."
  if [[ "$NEED_REBOOT" -eq 1 ]]; then
    say "If Docker asked for a restart, restart the Mac first."
  fi
fi
exit 1
