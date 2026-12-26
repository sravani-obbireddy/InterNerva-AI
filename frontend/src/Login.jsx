import { useState } from "react";

export default function Login({ api, onLogin, initialMode = "login", onBack }) {
  const [mode, setMode] = useState(initialMode);
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const isRegister = mode === "register";
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const response = await fetch(api + "/auth/" + mode, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(form) });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) setError(typeof data.detail === "string" ? data.detail : "Something went wrong. Try again.");
      else onLogin(data);
    } catch {
      setError("Cannot reach the server. Check that the backend is running.");
    }
    setBusy(false);
  };

  return (
    <div className="pg" style={{ margin: "60px auto", width: 340, maxWidth: "92%" }}>
      <button className="pg-link" type="button" onClick={onBack}>Back to home</button><h1>InterNerva AI</h1>
      <p>{isRegister ? "Create your account" : "Log in to continue"}</p>
      <form onSubmit={submit}>
        {isRegister && <input className="pg-input" placeholder="Name" value={form.name} onChange={set("name")} required />}
        <input className="pg-input" type="email" placeholder="Email" value={form.email} onChange={set("email")} required />
        <input className="pg-input" type="password" placeholder="Password (min 6 characters)" value={form.password} onChange={set("password")} minLength={6} required />
        {error && <p style={{ color: "#d12c2c" }}>{error}</p>}
        <p><button className="pg-btn" type="submit" disabled={busy}>{busy ? "Please wait..." : isRegister ? "Register" : "Log in"}</button></p>
      </form>
      <button className="pg-link" type="button" onClick={() => { setMode(isRegister ? "login" : "register"); setError(""); }}>
        {isRegister ? "Already have an account? Log in" : "New user? Register"}
      </button>
    </div>
  );
}
