import uvicorn
from godin_app.main import app   # o from godin_app.main import app si renombraste

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000, reload=True)
