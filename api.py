"""Stateless inference for synthetic banking examples. No database or UI required."""

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from schemas import Decision, Scenario, History, HistoryReview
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


@app.post("/review/history", response_model=HistoryReview)
def history(profile: History):
    """Apply the prior 90-day window and count only likely healthcare debits."""
    result = review(MODEL, profile.model_dump(exclude={"debits"}))
    if not profile.consent:
        return HistoryReview(
            **result,
            reviewed_debits=None,
            likely_payments=None,
            estimated_vnd=None,
            matches_scenario=None
        )
    in_window = [d for d in profile.debits if 1 <= (profile.as_of - d.date_posted).days <= 90]
    matches = [
        d
        for d in in_window
        if payment_probability(MODEL, d.description) >= MODEL["payment"]["threshold"]
    ]
    return HistoryReview(
        **result,
        reviewed_debits=len(in_window),
        likely_payments=len(matches),
        estimated_vnd=sum(d.vnd for d in matches),
        matches_scenario=result["action"] == "compare" and bool(matches)
    )
