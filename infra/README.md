Infra run instructions (development):
1. Install Docker
2. From infra/ run: docker-compose up --build
3. Services:
   - FastAPI: http://localhost:8000
   - Streamlit UI: http://localhost:8501
   - Django Admin: http://localhost:8001/admin
4. To initialize Postgres schema: connect to the DB and run database/init.sql
