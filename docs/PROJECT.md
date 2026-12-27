# Inside InsureSense

**English** · [Tiếng Việt](PROJECT.vi.md)

[Overview](../README.md) · [Example history](../examples/history.json) · [Model weights](../models/weights.json) · [Test metrics](../reports/metrics.json)

**Why can two customers pay the same hospital bill and receive different responses?** A person might be paying for a parent, waiting for reimbursement or covering a copayment. A debit describes a transaction. The customer supplies their coverage status separately.

InsureSense is a Python exercise in combining a text classifier, a behavioural model and explicit rules. It uses fictional data. It never sends an invitation, recommends a specific insurer, sets premiums or makes underwriting decisions.

### From research to prototype

Phạm Xuân Hòe and Lê Phú Lộc explored how banks could use machine learning and big data to suggest health and life insurance based on family circumstances, medical bills, school fees and savings. Their [article in Tạp chí Thị trường Tài chính Tiền tệ](https://thitruongtaichinhtiente.vn/xu-huong-so-hoa-hoat-dong-bancassurance-khuyen-nghi-cho-viet-nam-28483.html), published on 11 August 2020, describes a proposal. InsureSense implements a smaller experiment using synthetic payments and app activity. It does not select policies, model life insurance or use family details, tuition or savings in the interest score.

![Consent gates two separate models. Payment descriptions determine likely healthcare spending and app activity determines comparison interest.](architecture.gif)

## 01  ·  Follow a request

Send [history.json](../examples/history.json) to `POST /review/history`. The review date is 1 April 2026. The 90-day window begins on 1 January and ends on 31 March, inclusive.

| Debit | Description | Amount | What happens |
| --- | --- | ---: | --- |
| 27 Mar | QR BV đa khoa Mây Vàng | 403,000 VND | The classifier flags a likely healthcare payment. |
| 30 Mar | POS Nhà sách Đồi Trăng | 115,000 VND | The bookstore debit is in range and falls below the payment cutoff. |
| 31 Dec | QR Bệnh viện Mây Vàng | 890,000 VND | The API discards this debit before classification. |

The API reviews **two** debits and finds **one** likely healthcare payment. It returns `estimated_vnd = 403000`. This total is the sum of flagged debits. Actual out-of-pocket cost remains unknown.

The customer reports no coverage and has consented. The API therefore returns `action = compare`. Combining that route with at least one likely payment makes `matches_scenario` true. The interest score has no role in that flag.

### Try three changes

| Edit the example | Expected result |
| --- | --- |
| Change 403000 to 800000 | Estimated spending changes. The interest score stays at 75.4%. |
| Change coverage to `unknown` | The payment summary remains available with consent. The action becomes `confirm` and the interest score is null. |
| Set consent to `false` | The action becomes `blocked`. Both probabilities and any spending summary are withheld. |

## 02  ·  Trace the decision rules

[schemas.py](../schemas.py) validates inputs. [scoring.py](../scoring.py) applies the consent rule before choosing a coverage route. For valid consented requests, payment analysis is independent of whether an interest score is available.

| Consent | Reported coverage | Action | Interest score |
| --- | --- | --- | --- |
| No | Any | `blocked` | Withheld |
| Yes | Missing or `unknown` | `confirm` | Withheld |
| Yes | `private` or `employer` | `covered` | Withheld |
| Yes | `public` (BHYT only) | `supplement` | Available |
| Yes | `none` | `compare` | Available |

`none` means the customer explicitly reported no cover. It is never inferred from a missing premium, a medical payment or a blank field. In this exercise, consent is one Boolean supplied by the caller. A real service would need to verify the caller and the scope, age and revocation status of the permission.

## 03  ·  Understand the two models

### Payment classification

The input is a short Vietnamese transaction description. The tokenizer normalizes accents and case, then extracts individual words and neighbouring word pairs. For example, `Nhà thuốc` yields `nha`, `thuoc` and `nha thuoc`. The training vocabulary keeps terms seen in at least three training records. Each term contributes at most once per description.

A logistic regression converts those indicators to a probability. The bundled model flags scores of approximately **0.3062** or higher. A pharmacy may also sell cosmetics. Ambiguous shop names remain a measurable source of errors.

### Comparison interest

The target is whether a customer requests a comparison within 30 days after a standard simulated invitation. The four features describe app activity before the invitation. Medical amounts, merchant descriptions, payment counts, identifiers and coverage status are excluded from the feature vector.

| Feature in response order | Example input | Contribution to log-odds |
| --- | ---: | ---: |
| App sessions in 90 days | 28 | +0.6091 |
| Comparison views in 90 days, transformed with log(1 + views) | 8 | +1.1103 |
| Saved a comparison in 90 days | 1 | +0.9121 |
| Days since last app visit | 1 | +0.4761 |

The scaler subtracts the training mean and divides by the training standard deviation for each feature. Multiplying each result by its coefficient gives the four values in `contributions`. The intercept is approximately −1.9855.

```python
from math import exp

log_odds = -1.9855 + 0.6091 + 1.1103 + 0.9121 + 0.4761
probability = 1 / (1 + exp(-log_odds))
print(f"{probability:.1%}")  # 75.4%
```

`priority` is true when the score reaches the validation cutoff of about 0.1903. When no score is available, the flag defaults to false. This threshold is an experimental reporting choice. A customer can match the original scenario below the threshold.

## 04  ·  Reproduce the experiment

[simulate.py](../simulate.py) uses seed 42 to generate 15,000 customer snapshots and 149,904 fictional debits. Payment categories can be ambiguous. The generator simulates comparison requests from prior app behaviour and random noise. Historical customers outside the invitation group have missing outcomes, which stay missing.

[cohorts.py](../cohorts.py) selects consented customers, keeps debits from the preceding 90 days and limits interest modelling to the two eligible coverage routes. Customer IDs and fictional merchant suffixes are distinct across cohorts.

| Snapshot | Purpose | Customers | Consented debits | Interest cohort |
| --- | --- | ---: | ---: | ---: |
| 1 Apr 2025 | Learn vocabulary, scaling and coefficients | 8,000 | 61,356 | 3,211 |
| 1 Aug 2025 | Choose cutoffs by maximum F1 | 2,500 | 19,034 | 1,030 |
| 1 Dec 2025 | Measure performance | 2,500 | 19,222 | 995 |
| 1 Apr 2026 | Score without outcome labels | 2,000 | 15,419 | 831 |

[train.py](../train.py) exports weights to JSON and checks inference against scikit-learn. [evaluation.py](../evaluation.py) calculates the cutoff, classification errors, and calibration by probability band. The running API needs no training data. Restart it after replacing the weights.

[batch.py](../batch.py) uses an in-memory SQLite database. The [left join](../summary.sql) keeps customers with zero matching payments. An opt-out produces missing totals so that withheld information is distinguishable from a zero. The batch program writes two local CSVs.

| Generated file | Contents |
| --- | --- |
| `reports/demo_predictions.csv` | All 2,000 fictional demo profiles and their routes |
| `reports/matches.csv` | The 111 consented profiles with self-reported no coverage and at least one likely healthcare debit |

## 05  ·  Read the mistakes

| Test result | Healthcare debit | Comparison request |
| --- | ---: | ---: |
| Correct positive | 1,772 | 112 |
| Incorrect positive | 73 | 198 |
| Missed positive | 305 | 46 |
| Correct negative | 17,072 | 639 |
| Brier error | 0.0178 | 0.1085 |
| Brier error using only training prevalence | 0.0993 | 0.1336 |

Of the 310 customers flagged by the interest model, **198 did not request a comparison**. The model helps illustrate ranking and threshold trade-offs, but its predictions are too uncertain to treat as proof of customer intent. The experiment also lacks an uninvited control group, so it cannot measure the effect of sending an invitation.

The generator was revised after an early test exposed overly simple merchant labels. These development results measure recovery of simulated patterns. They provide no estimate of performance in a real Vietnamese bank.

## 06  ·  API contract

Use `Content-Type: application/json`. All bodies require a Boolean `consent`. If the customer consents and reports `none` or `public`, supply all four integer activity fields. Additional keys and invalid types return HTTP 422.

| Field | Valid input |
| --- | --- |
| `sessions`, `days` | 0–90 |
| `views` | 0–30 |
| `saved` | 0 or 1 |
| `description` | 1–120 characters, optional for a single review |
| `as_of`, `date_posted` | ISO calendar date such as 2026-04-01 |
| `debits` | 0–500 objects for a history review |
| `reference` | Unique within a request, 1–32 ASCII letters, digits, underscores or hyphens |
| `vnd` | Positive integer, maximum 1,000,000,000,000 |

For a history review each debit needs `reference`, `date_posted`, `description` and `vnd`. Duplicate references fail validation. The service ignores same-day, future and out-of-window debits. A consented empty history returns zero payments.

**Deployment boundary.** This unauthenticated teaching service is intended for localhost and synthetic inputs. Never send actual bank records. A real deployment requires independent validation, access controls, data protection review, error analysis across customer groups and ongoing monitoring.
