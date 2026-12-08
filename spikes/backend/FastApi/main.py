import os

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI

load_dotenv()
app = FastAPI()


@app.get("/")
async def root():
    return {"message": "Hello World"}

@app.get("/ping")
async def ping():
    return {"status": "ok"}

if __name__ == "__main__":
    port = int(os.getenv("PORT", 1212))
    uvicorn.run("main:app", host="127.0.0.1", port=port, reload=True)