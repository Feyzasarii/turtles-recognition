#!/bin/bash
# TurtleID Sistemi — Backend + Frontend tek komutla başlat
ROOT="$(cd "$(dirname "$0")" && pwd)"

echo "🐢 TurtleID Sistemi başlatılıyor..."

# Backend (FastAPI)
source "$ROOT/venv/bin/activate"
echo "▶ Backend başlatılıyor (port 8000)..."
uvicorn server:app --host 127.0.0.1 --port 8000 &
BACKEND_PID=$!

# Frontend (Vite)
echo "▶ Frontend başlatılıyor (port 5173)..."
cd "$ROOT/frontend" && npm run dev &
FRONTEND_PID=$!

echo ""
echo "✅ Her iki sunucu da çalışıyor:"
echo "   Backend  → http://localhost:8000"
echo "   Frontend → http://localhost:5173"
echo ""
echo "Durdurmak için Ctrl+C"

# İkisini birlikte kapat
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; echo 'Sunucular durduruldu.'" EXIT
wait
