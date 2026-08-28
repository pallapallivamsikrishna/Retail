import { Routes, Route, Navigate } from "react-router-dom";
import type { ReactElement } from "react";

import Login from "./pages/Login";
import Signup from "./pages/Signup";

import Dashboard from "./pages/Dashboard";
import Products from "./pages/Products";
import Customers from "./pages/Customers";
import Inventory from "./pages/Inventory";
import Sales from "./pages/Sales";
import DigitalTwin from "./pages/DigitalTwin";
import MongoChatbot from "./pages/MongoChatbot";

import Layout from "./components/Layout";

function Protected({ children }: { children: ReactElement }) {
  const loggedIn = localStorage.getItem("loggedIn") === "true";
  return loggedIn ? children : <Navigate to="/login" replace />;
}

function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/signup" element={<Signup />} />
        <Route
          path="/"
          element={
            <Protected>
              <Dashboard />
            </Protected>
          }
        />
        <Route
          path="/products"
          element={
            <Protected>
              <Products />
            </Protected>
          }
        />
        <Route
          path="/customers"
          element={
            <Protected>
              <Customers />
            </Protected>
          }
        />
        <Route
          path="/inventory"
          element={
            <Protected>
              <Inventory />
            </Protected>
          }
        />
        <Route
          path="/sales"
          element={
            <Protected>
              <Sales />
            </Protected>
          }
        />
        <Route
          path="/digital-twin"
          element={
            <Protected>
              <DigitalTwin />
            </Protected>
          }
        />
        <Route
          path="/mongo-chatbot"
          element={
            <Protected>
              <MongoChatbot />
            </Protected>
          }
        />
      </Routes>
    </Layout>
  );
}

export default App;