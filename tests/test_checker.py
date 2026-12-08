import asyncio

import httpx

from checker import check_answer
from main import app


def post_json(path, payload):
    async def request():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.post(path, json=payload)

    return asyncio.run(request())


def test_supported_partial_and_unsupported_examples():
    reference = "Customers may return unused items within 30 days of purchase with a receipt. Refunds go to the original payment method."
    results = check_answer(
        reference,
        "Customers may return unused items within 30 days of purchase with a receipt. "
        "Customers can return opened electronics within 30 days. "
        "Customers receive free replacements for damaged purchases. "
        "The product contains antioxidants and minerals.",
    )
    assert [r.verdict for r in results] == [
        "supported", "partially_supported", "unsupported", "off_topic"
    ]
    assert results[0].evidence
    assert results[0].coverage == 1.0


def test_explicit_contradiction_and_api_response():
    response = post_json("/check", {
        "reference": "Refunds are available within 30 days.",
        "answer": "Refunds are not available within 30 days.",
    })
    assert response.status_code == 200
    body = response.json()
    assert body["overall_verdict"] == "contradicted"
    assert body["claims"][0]["verdict"] == "contradicted"
    assert body["claim_count"] == 1


def test_empty_input_is_rejected():
    response = post_json("/check", {"reference": "policy", "answer": " "})
    assert response.status_code == 422


def test_missing_required_facts_are_reported():
    response = post_json("/check", {
        "reference": "Customers can cancel within one hour. Refunds go to the original payment method.",
        "answer": "Customers can cancel within one hour.",
        "required_facts": ["Refunds go to the original payment method"],
    })
    assert response.status_code == 200
    assert response.json()["missing_required_facts"] == ["Refunds go to the original payment method"]


def test_health_route():
    response = asyncio.run(_get("/health"))
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def _get(path):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.get(path)
