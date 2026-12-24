from fastapi import FastAPI

app = FastAPI()

@app.get("/health")
def get_health():
    return {"status": "ok"}

@app.post("/errors/division")
def trigger_division_error():
    total = 10
    count = 0
    return {"average": total / count}
