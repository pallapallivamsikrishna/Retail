import json
import os
from urllib.request import Request, urlopen

from sqlalchemy.orm import Session

from .service import get_twin_state, simulate_demand_increase
from .scenarios import run_scenario
from .scenario_models import ScenarioRequest


def _context(db: Session) -> str:
    state = get_twin_state(db)
    lines = [
        "AUTHORIZED RETAIL TWIN CONTEXT",
        "Products and current inventory:",
    ]
    for product in state:
        lines.append(
            f"{product['product_name']} (id {product['product_id']}): "
            f"stock {product['stock_quantity']}, recorded sales {product['recorded_sales_quantity']}, "
            f"average daily demand {product['average_daily_demand']}, price {product['price']}."
        )
    return "\n".join(lines)


def _retrieval(db: Session, question: str) -> tuple[str, dict]:
    lowered = question.lower()
    if "delay" in lowered or "late" in lowered:
        result = run_scenario(db, ScenarioRequest(scenario="supplier_delay", delay_days=3))
        return "Supplier delay scenario result:\n" + json.dumps(result), result
    if "promotion" in lowered or "discount" in lowered:
        result = run_scenario(db, ScenarioRequest(scenario="promotion", discount_percent=10))
        return "Promotion scenario result:\n" + json.dumps(result), result
    if "price" in lowered:
        result = run_scenario(db, ScenarioRequest(scenario="price_change", price_change_percent=10))
        return "Price-change scenario result:\n" + json.dumps(result), result
    result = simulate_demand_increase(db, 30, 7)
    return "Demand-increase scenario result:\n" + json.dumps(result), result


def _ollama_answer(question: str, context: str) -> str | None:
    base_url = os.getenv("LLM_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
    model = os.getenv("LLM_MODEL", "")
    if os.getenv("LLM_PROVIDER", "disabled") != "ollama" or not model:
        return None

    prompt = (
        "Answer only from the authorized context. Do not invent values. "
        "Explain the result briefly for a retail manager.\n\n"
        f"QUESTION:\n{question}\n\nCONTEXT:\n{context[:12000]}"
    )
    request = Request(
        f"{base_url}/api/generate",
        data=json.dumps({"model": model, "prompt": prompt, "stream": False}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=30) as response:
            answer = json.loads(response.read().decode()).get("response", "").strip()
            return answer or None
    except Exception:
        return None


def answer_question(db: Session, question: str) -> dict:
    retrieved_context, result = _retrieval(db, question)
    context = _context(db) + "\n\n" + retrieved_context
    answer = _ollama_answer(question, context)
    if not answer:
        product_results = result.get("products", [])
        high_risk = [item["product_name"] for item in product_results if item.get("stockout_risk") == "HIGH"]
        answer = (
            f"Based on the Twin simulation, {len(high_risk)} product(s) have high stock-out risk. "
            f"Affected products: {', '.join(high_risk) if high_risk else 'none'}."
        )
    return {"answer": answer, "sources": ["postgresql:products", "postgresql:inventory", "postgresql:sales"], "result": result}
