import { Link, useNavigate } from "react-router-dom";

function Layout({ children }: any) {
  const navigate = useNavigate();
  const loggedIn = localStorage.getItem("loggedIn") === "true";
  const user = (() => {
    try {
      const raw = localStorage.getItem("user");
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  })();

  const logout = () => {
    localStorage.removeItem("loggedIn");
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    navigate("/login");
  };

  return (
    <div style={{ display: "flex", minHeight: "100vh" }}>

      <div
  style={{
    width: "260px",
    background: "#0f172a",
    color: "white",
    padding: "25px",
    boxShadow: "2px 0px 10px rgba(0,0,0,0.2)",
  }}
>
      <h2
  style={{
    fontSize: "28px",
    fontWeight: "bold",
    marginBottom: "20px",
  }}
>
  🛒 Smart Retail 
</h2>

        <nav
          style={{
            display: "flex",
            flexDirection: "column",
            gap: "15px",
            marginTop: "30px",
          }}
        >
          <Link to="/" style={link}>
            Dashboard
          </Link>

          <Link to="/products" style={link}>
            Products
          </Link>

          <Link to="/customers" style={link}>
            Customers
          </Link>

          <Link to="/inventory" style={link}>
            Inventory
          </Link>

          <Link to="/sales" style={link}>
            Sales
          </Link>

          <Link to="/digital-twin" style={link}>
            Digital Twin
          </Link>

          <Link to="/mongo-chatbot" style={link}>
            MongoDB Chatbot
          </Link>
        </nav>

        <div
          style={{
            marginTop: "auto",
            paddingTop: "20px",
            borderTop: "1px solid #1e293b",
          }}
        >
          {loggedIn ? (
            <>
              <p style={{ fontSize: "13px", marginBottom: "10px", color: "#94a3b8" }}>
                Signed in as {user?.name || user?.email || "User"}
              </p>
              <button
                onClick={logout}
                style={{
                  ...link,
                  width: "100%",
                  cursor: "pointer",
                  border: "none",
                  textAlign: "center",
                  background: "#ef4444",
                }}
              >
                Logout
              </button>
            </>
          ) : (
            <>
              <Link to="/login" style={{ ...link, display: "block", textAlign: "center", marginBottom: "10px" }}>
                Login
              </Link>
              <Link to="/signup" style={{ ...link, display: "block", textAlign: "center" }}>
                Signup
              </Link>
            </>
          )}
        </div>
      </div>

      <div
        style={{
          flex: 1,
          background: "#f8fafc",
          padding: "20px",
        }}
      >
        {children}
      </div>

    </div>
  );
}

const link = {
  color: "white",
  textDecoration: "none",
  padding: "12px",
  borderRadius: "8px",
  background: "#1e293b",
};

export default Layout;