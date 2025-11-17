# Backend-Python (Signal Engine)

1. create .env from .env.example and fill values.
2. python -m venv venv
3. source venv/bin/activate
4. pip install -r requirements.txt
5. Run dev server:
   uvicorn app:app --reload --port 8001
6. Manual generation:
   POST http://localhost:8001/generate
7. Scheduled runs will run every SCHEDULE_MINUTES (default 15)
