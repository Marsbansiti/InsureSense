"""Stateless inference for synthetic banking examples. No database or UI required."""

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from schemas import Decision, Scenario
from scoring import load_model, review, payment_probability

app = FastAPI(title="InsureSense", version="1.0.0", docs_url=None, redoc_url=None)
MODEL = load_model()


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    # Avoid echoing the input payload in validation errors.
    return JSONResponse(
        status_code=422,
        content={
            "detail": [
                {"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()
            ]
        },
    )


@app.get("/health")
def health():
    return {"status": "ok", "models": sorted(MODEL)}


@app.post("/review", response_model=Decision)
def predict(scenario: Scenario):
    result = review(MODEL, scenario.model_dump())
    p = None
    if scenario.consent and scenario.description:
        p = payment_probability(MODEL, scenario.description)
    return Decision(
        **result,
        payment_probability=p,
        likely_healthcare=None if p is None else p >= MODEL["payment"]["threshold"]
    )
