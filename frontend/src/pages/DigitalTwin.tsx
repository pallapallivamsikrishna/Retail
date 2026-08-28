import { useEffect, useState } from "react";
import api from "../services/api";

interface TwinProduct {
  product_id: number;
  product_name: string;
  sku: string;
  stock_quantity: number;
  recorded_sales_quantity: number;
  price: number;
  baseline_daily_demand?: number;
  projected_daily_demand?: number;
  stockout_days?: number | null;
  projected_revenue_for_period?: number;
  stockout_risk?: string;
}

interface SimulationResult {
  scenario: string;
  increase_percent: number;
  days: number;
  affected_products: number;
  projected_revenue: number;
  products: TwinProduct[];
  assumption: string;
}

function DigitalTwin() {
  const [state, setState] = useState<TwinProduct[]>([]);
  const [increasePercent, setIncreasePercent] = useState("30");
  const [days, setDays] = useState("7");
  const [scenario, setScenario] = useState("demand_increase");
  const [delayDays, setDelayDays] = useState("3");
  const [discountPercent, setDiscountPercent] = useState("10");
  const [priceChangePercent, setPriceChangePercent] = useState("10");
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [result, setResult] = useState<SimulationResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/digital-twin/state")
      .then((response) => setState(response.data.products))
      .catch(() => setError("Could not load the current store state."));
  }, []);

  const runSimulation = async () => {
    setLoading(true);
    setError("");
    try {
      const response = await api.post(scenario === "demand_increase" ? "/digital-twin/simulate" : "/digital-twin/scenario", {
        scenario,
        increase_percent: Number(increasePercent),
        days: Number(days),
        delay_days: Number(delayDays),
        discount_percent: Number(discountPercent),
        price_change_percent: Number(priceChangePercent),
      });
      setResult(response.data);
    } catch {
      setError("Simulation failed. Check that the backend is running.");
    } finally {
      setLoading(false);
    }
  };

  const askTwin = async () => {
    if (!question.trim()) return;
    setError("");
    try {
      const response = await api.post("/digital-twin/ask", { question });
      setAnswer(response.data.answer);
      setResult(response.data.result);
    } catch {
      setError("The Twin assistant could not answer right now.");
    }
  };

  return (
    <main>
      <h1>Retail Digital Twin</h1>
      <p>Current store state and demand impact simulation</p>

      {error && <p style={{ color: "#b91c1c" }}>{error}</p>}

      <section style={styles.grid}>
        <div className="card">
          <strong>Products</strong>
          <div style={styles.metric}>{state.length}</div>
        </div>
        <div className="card">
          <strong>Units in stock</strong>
          <div style={styles.metric}>
            {state.reduce((total, product) => total + product.stock_quantity, 0)}
          </div>
        </div>
        <div className="card">
          <strong>Recorded sales</strong>
          <div style={styles.metric}>
            {state.reduce((total, product) => total + product.recorded_sales_quantity, 0)}
          </div>
        </div>
      </section>

      <section className="card" style={{ marginTop: "24px" }}>
        <h2>What-if simulation</h2>
        <div style={styles.form}>
          <label>
            Scenario
            <select value={scenario} onChange={(event) => setScenario(event.target.value)}>
              <option value="demand_increase">Demand increase</option>
              <option value="supplier_delay">Supplier delay</option>
              <option value="promotion">Promotion</option>
              <option value="price_change">Price change</option>
            </select>
          </label>
          <label>
            Demand increase (%)
            <input
              type="number"
              min="0"
              value={increasePercent}
              onChange={(event) => setIncreasePercent(event.target.value)}
            />
          </label>
          <label>
            Simulation days
            <input
              type="number"
              min="1"
              value={days}
              onChange={(event) => setDays(event.target.value)}
            />
          </label>
          {scenario === "supplier_delay" && <label>Delay days<input type="number" min="0" value={delayDays} onChange={(event) => setDelayDays(event.target.value)} /></label>}
          {scenario === "promotion" && <label>Discount (%)<input type="number" min="0" max="100" value={discountPercent} onChange={(event) => setDiscountPercent(event.target.value)} /></label>}
          {scenario === "price_change" && <label>Price change (%)<input type="number" value={priceChangePercent} onChange={(event) => setPriceChangePercent(event.target.value)} /></label>}
          <button onClick={runSimulation} disabled={loading}>
            {loading ? "Running..." : "Run simulation"}
          </button>
        </div>
      </section>

      <section className="card" style={{ marginTop: "24px" }}>
        <h2>Ask the Twin</h2>
        <div style={styles.form}>
          <input
            style={{ flex: 1, minWidth: "240px" }}
            placeholder="What happens if demand increases?"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
          />
          <button onClick={askTwin}>Ask</button>
        </div>
        {answer && <p>{answer}</p>}
      </section>

      {result && (
        <section className="card" style={{ marginTop: "24px" }}>
          <h2>Simulation result</h2>
          <p>
            {result.increase_percent}% demand increase over {result.days} days
          </p>
          <p>Affected products: {result.affected_products}</p>
          <p>Projected revenue: ₹{result.projected_revenue}</p>

          <div style={{ overflowX: "auto" }}>
            <table style={styles.table}>
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Stock</th>
                  <th>Projected daily demand</th>
                  <th>Stock-out days</th>
                  <th>Risk</th>
                </tr>
              </thead>
              <tbody>
                {result.products.map((product) => (
                  <tr key={product.product_id}>
                    <td>{product.product_name}</td>
                    <td>{product.stock_quantity}</td>
                    <td>{product.projected_daily_demand ?? "-"}</td>
                    <td>{product.stockout_days ?? "No data"}</td>
                    <td style={{ color: product.stockout_risk === "HIGH" ? "#b91c1c" : "#166534" }}>
                      {product.stockout_risk}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <small>{result.assumption}</small>
        </section>
      )}
    </main>
  );
}

const styles = {
  grid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
    gap: "16px",
  },
  metric: {
    fontSize: "30px",
    marginTop: "8px",
  },
  form: {
    display: "flex",
    flexWrap: "wrap" as const,
    alignItems: "end",
    gap: "16px",
  },
  table: {
    width: "100%",
    borderCollapse: "collapse" as const,
    margin: "16px 0",
  },
};

export default DigitalTwin;
