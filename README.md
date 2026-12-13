# LIFEWEAVE
AI-powered personal assistance platform: assistant chat (text + voice, English/Telugu/Hindi), document understanding, daily planner, user-approved memory, expense organizer.

## Run the backend (Windows, VS Code terminal)
    cd backend
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    uvicorn app.main:app --reload --port 8000
API docs: http://localhost:8000/docs

## Run the frontend
    cd frontend
    npm install
    npm run dev
Open http://localhost:5173 in Chrome.

## PostgreSQL
Create a database `lifeweave`, then set in backend/.env:
    DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/lifeweave
Tables are created automatically on first start.

## Optional
- PyTorch intent model: set USE_TRANSFORMER=1 in backend/.env (needs ~1 GB download; slow on 8 GB RAM).
- Image OCR: install Tesseract for Windows with Telugu (tel) and Hindi (hin) language data.
