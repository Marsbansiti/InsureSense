<div align="center">

# InsureSense

**A health coverage review API for synthetic Vietnamese banking data**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-JSON_API-008675?style=flat-square&logo=fastapi&logoColor=white)](api.py)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-Logistic_regression-CC7629?style=flat-square&logo=scikitlearn&logoColor=white)](train.py)
[![SQLite](https://img.shields.io/badge/SQLite-Batch_reports-285D86?style=flat-square&logo=sqlite&logoColor=white)](summary.sql)

[Run the API](#run-the-api) &nbsp; · &nbsp; [Project explainer](docs/PROJECT.md) &nbsp; · &nbsp; [Example request](examples/history.json) &nbsp; · &nbsp; [Evaluation](#evaluation)

</div>

A customer pays **403,000 VND** at a hospital. Does that mean they have no insurance? They could be paying for a relative or waiting for reimbursement. InsureSense asks for coverage separately and uses two independent models to interpret the payment and estimate interest in comparing plans.

![Animated architecture showing a consent check, separate payment and interest models, and the JSON response for a three-debit history](docs/architecture.gif)

> [!NOTE]
> This backend works with fictional records. It never sends marketing messages, sets insurance prices or decides who can obtain coverage. [Read the worked example](docs/PROJECT.md).

## What the API answers

| Question | How InsureSense answers it |
| --- | --- |
| Was this likely a healthcare payment? | A text classifier reads Vietnamese merchant descriptions, including accented and unaccented terms. |
| Does the customer match the example scenario? | The customer consented, reported no coverage and made at least one likely healthcare payment in the prior 90 days. |
| Might they request a comparison within 30 days? | A second model uses app sessions, comparison views, a saved comparison and days since the last visit. Medical spending never enters this score. |

The included simulation contains **15,000 customers** and **149,904 debits**. In the 2,000-person demo cohort, **111** profiles meet all three scenario conditions.

## Run the API

The trained [JSON weights](models/weights.json) are included. You can start the service without generating data or installing scikit-learn.

**Windows PowerShell** · Python 3.12

```powershell
git clone https://github.com/Marsbansiti/InsureSense.git
cd InsureSense
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8000
```

<details>
<summary><strong>macOS or Linux</strong></summary>

```bash
git clone https://github.com/Marsbansiti/InsureSense.git
cd InsureSense
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

</details>

<details>
<summary><strong>Docker</strong></summary>

From the repository root, build and run the inference service.

```bash
docker build -t insuresense .
docker run --rm -p 127.0.0.1:8000:8000 insuresense
```

</details>

Open a second terminal in the repository folder. On Windows, run the example with `curl.exe`. On macOS or Linux, use `curl`.

```powershell
curl.exe http://127.0.0.1:8000/health
curl.exe -H "Content-Type: application/json" --data-binary "@examples/history.json" http://127.0.0.1:8000/review/history
```

### Read the response

Of the three [sample debits](examples/history.json), one is too old and one is a bookstore payment. Only the hospital payment contributes to the estimate. Below is the response with decimals rounded.

```json
{
  "action": "compare",
  "probability": 0.7544,
  "priority": true,
  "contributions": [0.6091, 1.1103, 0.9121, 0.4761],
  "reviewed_debits": 2,
  "likely_payments": 1,
  "estimated_vnd": 403000,
  "matches_scenario": true
}
```

**Try changing the payment amount.** The total changes while the 75.4% interest estimate stays the same. Change coverage to `unknown` and the service asks for confirmation. Set consent to `false` and both models pause.

| Method | Path | Output |
| --- | --- | --- |
| GET | `/health` | Service status and loaded models |
| POST | `/review` | Coverage route and optional [single debit](examples/review.json) classification |
| POST | `/review/history` | Review of up to 500 debits and the scenario match |
| GET | `/openapi.json` | Machine-readable schema |

[Request fields and validation rules →](docs/PROJECT.md)

## Evaluation

Cutoffs were selected on validation data and evaluated on a later synthetic cohort.

| Classifier | Test records | ROC AUC | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Healthcare payment | 19,222 | 0.987 | 96.0% | 85.3% | 0.904 |
| Comparison request | 995 | 0.815 | 36.1% | 70.9% | 0.479 |

**The main limitation is false positives.** The interest model flagged 310 customers, and only 112 requested a comparison. The scores illustrate an ML workflow on simulated behaviour. They cannot establish performance at a real bank.

[Inspect the metrics](reports/metrics.json) · [Understand the errors](docs/PROJECT.md)

## Reproduce the pipeline

Use the same Python 3.12 environment. On Windows, run these commands from the project root. On macOS or Linux, replace `.\.venv\Scripts\python.exe` with `.venv/bin/python`.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe simulate.py
.\.venv\Scripts\python.exe train.py
.\.venv\Scripts\python.exe batch.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The generator writes local compressed CSVs. Training replaces the JSON weights and metrics. The batch job creates `reports/demo_predictions.csv` and `reports/matches.csv`. Restart the API after retraining.

| Follow the code | Files |
| --- | --- |
| Generate data and split by time | [simulate.py](simulate.py) · [cohorts.py](cohorts.py) |
| Fit, select cutoffs and measure errors | [train.py](train.py) · [evaluation.py](evaluation.py) |
| Validate and score requests | [schemas.py](schemas.py) · [api.py](api.py) · [scoring.py](scoring.py) |
| Aggregate 90-day histories | [batch.py](batch.py) · [summary.sql](summary.sql) |
| Check model behaviour and API boundaries | [19 tests](tests/) |

> [!IMPORTANT]
> Run locally with synthetic inputs only. This learning service has no authentication or independent consent verification.
