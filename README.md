<div align="center">

# Grounded or Not

### A transparent, local-first checker for policy-grounded AI answers

Split an answer into claims, compare each claim with a reference document, and review the evidence in a clean browser interface or through a typed JSON API.

<br>

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)
![Uvicorn](https://img.shields.io/badge/Server-Uvicorn-4051B5)
![HTML5](https://img.shields.io/badge/UI-HTML5-E34F26?logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/Styles-CSS3-1572B6?logo=css3&logoColor=white)
![JavaScript](https://img.shields.io/badge/Client-Vanilla%20JavaScript-F7DF1E?logo=javascript&logoColor=222)
![Pytest](https://img.shields.io/badge/Tests-pytest-0A9EDC?logo=pytest&logoColor=white)

</div>

---

## Overview

Support assistants can sound certain while adding details a policy never stated. **Grounded or Not** is a small review tool that makes the gap visible: it compares an answer against its source, labels each sentence, and shows the closest reference text for a person to inspect.

The app runs locally and uses a deterministic text-matching baseline. It does not call a language model, require an API key, or send the policy and answer to an external service.

## What it does

- **Claim-level checks:** splits an answer into sentences and checks each separately.
- **Evidence alongside verdicts:** shows the closest reference sentence and term coverage for every claim.
- **Five verdicts:** supported, partially supported, unsupported, contradicted, and off topic.
- **Required-fact review:** optionally flags expected facts whose terms appear to be missing.
- **Try-it examples:** load mixed support, contradiction, and omission scenarios from the UI.
- **Two ways to use it:** a browser-based checker and a documented FastAPI endpoint.
- **No external model dependency:** predictable, inspectable rules run on your machine.

## Quick start

### Requirements

- Python 3.10 or newer
- Internet access only for installing the Python packages on first setup

### Install and run

**Windows PowerShell**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

Then open:

| Page | URL |
| --- | --- |
| Grounding checker | <http://127.0.0.1:8000> |
| Interactive API docs | <http://127.0.0.1:8000/docs> |
| Health check | <http://127.0.0.1:8000/health> |

## API example

Send a `POST` request to `/check`. `required_facts` is optional; each item should describe one expected fact.

```json
{
  "reference": "Customers may return unused items within 30 days with a receipt. Refunds go to the original payment method.",
  "answer": "Customers may return unused items within 30 days with a receipt. Refunds are issued as store credit.",
  "required_facts": [
    "Refunds go to the original payment method"
  ]
}
```

Example response:

```json
{
  "overall_verdict": "partially_supported",
  "claims": [
    {
      "claim": "Customers may return unused items within 30 days with a receipt.",
      "verdict": "supported",
      "evidence": [
        "Customers may return unused items within 30 days with a receipt."
      ],
      "coverage": 1.0,
      "explanation": "At least 75% of the specific terms match one reference sentence."
    },
    {
      "claim": "Refunds are issued as store credit.",
      "verdict": "partially_supported",
      "evidence": [
        "Refunds go to the original payment method."
      ],
      "coverage": 0.25,
      "explanation": "Some specific terms match the reference, while others are not grounded there."
    }
  ],
  "claim_count": 2,
  "missing_required_facts": [
    "Refunds go to the original payment method"
  ]
}
```

`coverage` is the fraction of distinct, non-stopword terms in the claim found in its closest reference sentence. Input limits: reference 50,000 characters, answer 10,000 characters, and up to 30 required facts of 500 characters each. Invalid or blank input returns HTTP `422`.

## Verdicts and matching rules

The checker splits at sentence punctuation, newlines, and semicolons. It removes a small set of common function words, then compares each answer claim against each reference sentence.

| Verdict | Current rule |
| --- | --- |
| `supported` | At least 75% of the claim's specific terms appear in one reference sentence. |
| `partially_supported` | At least 25%, but less than 75%, overlap. |
| `unsupported` | Some overlap exists, but less than 25%. |
| `off_topic` | No specific-term overlap exists. |
| `contradicted` | At least 70% overlap and one sentence has explicit negation that the other lacks. |

The overall verdict prioritizes contradiction, then unsupported, off topic, partial support, and full support. Required-fact checks use term presence with a 60% overlap threshold; they do not check whether a mentioned fact is stated correctly.

## Technology

| Layer | Technology |
| --- | --- |
| API and request validation | Python, FastAPI, Pydantic |
| ASGI server | Uvicorn |
| Browser UI | HTML, CSS, vanilla JavaScript |
| API contract | OpenAPI, Swagger UI |
| Tests | pytest, HTTPX ASGI transport |

There is no database, frontend build step, model provider, or runtime API key.

## Tests

```bash
python -m pytest -q
```

The tests cover supported, partially supported, and off-topic examples; explicit contradiction; omitted required facts; the health endpoint; and request validation.

## Project structure

```text
.
├── checker.py             # Claim splitting, matching, verdicts, required facts
├── main.py                # FastAPI app, validation, and routes
├── static/
│   ├── index.html         # Browser interface
│   ├── styles.css         # Responsive styling
│   └── app.js             # Examples, API calls, and report rendering
├── tests/
│   └── test_checker.py    # Checker examples and API tests
├── requirements.txt
└── README.md
```

## Known limitations

This is a transparent baseline, not a semantic entailment model. It can miss paraphrases, misunderstand negation scope, and over-credit shared words even when their relationship differs. It compares against individual sentences, so facts split across sentences may be missed. A matching sentence is a candidate for human review, not proof that the claim is true. Do not use the current score as an automatic decision for consequential customer outcomes.

**Next improvement:** build a small human-labeled evaluation set, measure false positives and false negatives, then tune the matching rules or compare them with a local entailment model. That makes threshold choices evidence-based.

## License

No license has been declared yet. Add a license before redistributing or reusing this project.
