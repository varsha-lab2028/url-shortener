from fastapi import FastAPI

app = FastAPI(title="URL Shortener")

@app.get("/hello/{name}")
def hello(name: str):
    return {"message": f"Hello, {name}"}