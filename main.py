import uvicorn

from app.web import create_app

# clinic.db = persistent SQLite file; seed=True pre-loads the doctors on first start
app = create_app("clinic.db", seed=True)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
