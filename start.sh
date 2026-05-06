#!/bin/bash
# Start the Autonomous Data Analyst

set -e
cd "$(dirname "$0")"

# Load env
if [ -f .env ]; then export $(cat .env | grep -v '#' | xargs); fi

echo "🧠 Starting Autonomous Data Analyst..."

# Backend
echo "📡 Starting backend on http://localhost:8000 ..."
cd backend
../venv/bin/python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
cd ..

sleep 2

# Frontend
echo "🌐 Starting frontend on http://localhost:3000 ..."
cd frontend
python3 -m http.server 3000 &
FRONTEND_PID=$!
cd ..

echo ""
echo "✅ DataMind AI is running!"
echo "   Frontend: http://localhost:3000"
echo "   Backend:  http://localhost:8000"
echo "   API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop all services."

trap "echo ''; echo 'Stopping...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
wait
