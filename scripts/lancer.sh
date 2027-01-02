#!/usr/bin/env bash
# Démarre le serveur MCP, le backend et le frontend. Ctrl+C arrête uniquement ces processus.

set -euo pipefail

RACINE="$(cd "$(dirname "$0")/.." && pwd)"
MCP_PID=""
BACKEND_PID=""
FRONTEND_PID=""
DEJA_ARRETE=0

trouver_python() {
  if [[ -x "$RACINE/.venv/bin/python" ]]; then
    echo "$RACINE/.venv/bin/python"
  elif [[ -x "$RACINE/.venv/Scripts/python.exe" ]]; then
    echo "$RACINE/.venv/Scripts/python.exe"
  elif command -v python3 >/dev/null 2>&1; then
    echo "python3"
  else
    echo "python"
  fi
}

PYTHON="$(trouver_python)"

port_occupe() {
  local port="$1"
  "$PYTHON" - "$port" <<'PY'
import socket
import sys

port = int(sys.argv[1])
for famille, hote in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")):
    sock = socket.socket(famille, socket.SOCK_STREAM)
    sock.settimeout(0.3)
    try:
        sock.connect((hote, port))
        sys.exit(0)
    except OSError:
        pass
    finally:
        sock.close()
sys.exit(1)
PY
}

attendre_port() {
  local port="$1"
  local limite=$((SECONDS + 90))
  while (( SECONDS < limite )); do
    if port_occupe "$port"; then
      return 0
    fi
    sleep 0.3
  done
  return 1
}

tuer_arbre() {
  local pid="$1"
  [[ -n "$pid" ]] || return 0
  if command -v pgrep >/dev/null 2>&1; then
    local enfant
    for enfant in $(pgrep -P "$pid" || true); do
      tuer_arbre "$enfant"
    done
  fi
  if command -v taskkill >/dev/null 2>&1; then
    taskkill //PID "$pid" //T //F >/dev/null 2>&1 || true
  else
    kill "$pid" >/dev/null 2>&1 || true
  fi
}

nettoyer() {
  if [[ "$DEJA_ARRETE" -eq 1 ]]; then
    return
  fi
  DEJA_ARRETE=1
  echo "Arrêt des services lancés par ce script."
  tuer_arbre "$FRONTEND_PID"
  tuer_arbre "$BACKEND_PID"
  tuer_arbre "$MCP_PID"
  wait >/dev/null 2>&1 || true
}

trap nettoyer EXIT INT TERM

verifier_port() {
  local nom="$1"
  local port="$2"
  if port_occupe "$port"; then
    echo "Le port ${port} (${nom}) est déjà occupé. Arrêtez le programme qui l'utilise, puis relancez. Aucun processus n'a été arrêté."
    trap - EXIT INT TERM
    exit 1
  fi
}

verifier_port "MCP" 8001
verifier_port "backend" 8000
verifier_port "frontend" 5173

if ! command -v npm >/dev/null 2>&1; then
  echo "npm est introuvable. Installez Node.js, puis relancez."
  trap - EXIT INT TERM
  exit 1
fi
if [[ ! -d "$RACINE/frontend/node_modules" ]]; then
  echo "Les dépendances du frontend manquent. Dans frontend/, lancez npm install."
  trap - EXIT INT TERM
  exit 1
fi

echo "Démarrage du serveur MCP sur le port 8001…"
"$PYTHON" -m mcp_server &
MCP_PID=$!

echo "Démarrage du backend sur le port 8000…"
"$PYTHON" -m uvicorn backend.main:app --port 8000 &
BACKEND_PID=$!

echo "Démarrage du frontend sur le port 5173…"
(
  cd "$RACINE/frontend"
  npm run dev
) &
FRONTEND_PID=$!

if ! attendre_port 8001; then
  echo "Le MCP n'écoute pas le port 8001."
  exit 1
fi
if ! attendre_port 8000; then
  echo "Le backend n'écoute pas le port 8000."
  exit 1
fi
if ! attendre_port 5173; then
  echo "Le frontend n'écoute pas le port 5173."
  exit 1
fi

echo "ResolvIT est prêt."
echo "  MCP       http://127.0.0.1:8001/mcp"
echo "  Backend   http://127.0.0.1:8000"
echo "  Frontend  http://localhost:5173"
echo "Appuyez sur Ctrl+C pour tout arrêter."

while true; do
  if ! kill -0 "$MCP_PID" >/dev/null 2>&1; then
    echo "Le serveur MCP s'est arrêté tout seul. Arrêt des autres services lancés par ce script."
    exit 1
  fi
  if ! kill -0 "$BACKEND_PID" >/dev/null 2>&1; then
    echo "Le backend s'est arrêté tout seul. Arrêt des autres services lancés par ce script."
    exit 1
  fi
  if ! kill -0 "$FRONTEND_PID" >/dev/null 2>&1; then
    echo "Le frontend s'est arrêté tout seul. Arrêt des autres services lancés par ce script."
    exit 1
  fi
  sleep 0.4
done
