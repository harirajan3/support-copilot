from fastapi import FastAPI

app = FastAPI(title="Support Copilot")


@app.get("/health")
def health():
    return {"status": "ok"}