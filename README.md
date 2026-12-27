<div align="center">

# InsureSense

**English** &nbsp; / &nbsp; [Tiếng Việt](README.vi.md)

**A health coverage review API for synthetic Vietnamese banking data**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-JSON_API-008675?style=flat-square&logo=fastapi&logoColor=white)](api.py)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-Logistic_regression-CC7629?style=flat-square&logo=scikitlearn&logoColor=white)](train.py)
[![SQLite](https://img.shields.io/badge/SQLite-Batch_reports-285D86?style=flat-square&logo=sqlite&logoColor=white)](summary.sql)

[Run the API](#run-the-api) &nbsp; · &nbsp; [Project explainer](docs/PROJECT.md) &nbsp; · &nbsp; [Example request](examples/history.json) &nbsp; · &nbsp; [Evaluation](#evaluation)

</div>

## Project description

InsureSense is a **Python backend for exploring health insurance comparisons** with fictional Vietnamese banking data. It identifies likely healthcare debits, checks the coverage a customer reports and estimates whether they might request a plan comparison. It does not sell insurance or choose a policy.

### Research behind the project

In their [2020 article on digital bancassurance in Vietnam](https://thitruongtaichinhtiente.vn/xu-huong-so-hoa-hoat-dong-bancassurance-khuyen-nghi-cho-viet-nam-28483.html), **Phạm Xuân Hòe and Lê Phú Lộc** proposed using big data and machine learning to help banks suggest suitable health and life insurance products. They described how hospital bills, family circumstances, tuition payments and savings could inform those suggestions.

InsureSense explores one part of that proposal. It classifies payment descriptions and uses four app activity signals to estimate interest in **health insurance comparisons**. Family information, tuition and savings do not enter the interest model. Life insurance and product selection are outside this prototype.

## One payment, three outcomes

A customer pays **403,000 VND** at a hospital. They might be paying for a relative or waiting for reimbursement. A debit alone cannot tell the bank whether they have insurance.

![The same payment leads to compare when the customer reports no coverage, confirm when coverage is unknown and blocked when consent is withdrawn.](docs/review-en.gif)

[Animated architecture](docs/architecture.gif) · [Trace this example through both models](docs/PROJECT.md)

## What the API answers

| Question | How InsureSense answers it |
| --- | --- |
| Was this likely a healthcare payment? | A text classifier reads Vietnamese merchant descriptions, including accented and unaccented terms. |
| Does the customer match the example scenario? | The customer consented, reported no coverage and made at least one likely healthcare payment in the prior 90 days. |
| Might they request a comparison within 30 days? | A second model uses app sessions, comparison views, a saved comparison and days since the last visit. Medical spending never enters this score. |

The included simulation contains **15,000 customers** and **149,904 debits**. In the 2,000-person demo cohort, **111** profiles meet all three scenario conditions.

![Of 2,000 demo profiles, 1,547 consented, 231 reported no coverage and 111 had a likely healthcare debit.](docs/cohort-en.png)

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

![Payment classification precision is 96.0% and recall is 85.3%. Comparison interest precision is 36.1% and recall is 70.9%.](docs/performance-en.png)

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
