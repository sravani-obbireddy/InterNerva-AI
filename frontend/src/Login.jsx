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
    <div className="lg">
      <style>{css}</style>
      <button type="button" className="lg-back" onClick={onBack}>{"\u2190"} Back to home</button>
      <div className="lg-card">
        <div className="lg-logo">{"\u{1F9E0}"}</div>
        <h1>{isRegister ? "Create your account" : "Welcome back"}</h1>
        <p>{isRegister ? "Start practising with InterNerva AI" : "Log in to InterNerva AI"}</p>
        <form onSubmit={submit}>
          {isRegister && <label>Name<input placeholder="Your name" value={form.name} onChange={set("name")} required /></label>}
          <label>Email<input type="email" placeholder="you@example.com" value={form.email} onChange={set("email")} required /></label>
          <label>Password<input type="password" placeholder="Minimum 6 characters" value={form.password} onChange={set("password")} minLength={6} required /></label>
          {error && <div className="lg-error">{error}</div>}
          <button type="submit" className="lg-main" disabled={busy}>{busy ? "Please wait..." : isRegister ? "Register" : "Log in"}</button>
        </form>
        <button type="button" className="lg-switch" onClick={() => { setMode(isRegister ? "login" : "register"); setError(""); }}>
          {isRegister ? "Already have an account? Log in" : "New user? Register"}
        </button>
      </div>
    </div>
  );
}

const css = `
.lg{flex:1;min-height:100vh;display:flex;align-items:center;justify-content:center;padding:70px 16px 30px;position:relative;background:radial-gradient(circle at 85% 15%,#8b5cf6 0,transparent 45%),radial-gradient(circle at 10% 90%,#2563eb 0,transparent 40%),#1a1447}
.app .lg .lg-back{position:absolute;top:24px;left:6vw;background:none;border:0;color:#fff;font-weight:600}
.lg-card{width:420px;max-width:100%;background:#fff;border-radius:24px;padding:36px;text-align:center;box-shadow:0 24px 60px rgba(0,0,0,.35)}
.lg-logo{font-size:44px}
.lg h1{margin:8px 0 4px;font-size:28px;color:#1f1a55}
.lg p{margin:0 0 22px;color:#57527a}
.lg label{display:block;text-align:left;font-size:13px;font-weight:600;color:#1f1a55;margin-bottom:14px}
.app .lg input{display:block;width:100%;margin-top:6px;padding:14px;border:1px solid #cfc8f3;border-radius:12px;background:#f7f6ff;color:#17104d}
.app .lg input:focus{outline:2px solid #4b38d3;background:#fff}
.app .lg .lg-main{width:100%;margin-top:6px;padding:15px;border:0;border-radius:999px;background:#4b38d3;color:#fff;font-weight:700}
.app .lg .lg-switch{margin-top:18px;background:none;border:0;color:#4b38d3;font-weight:600}
.lg-error{background:#fdecec;color:#b42323;border-radius:10px;padding:10px;margin-bottom:12px;font-size:14px}
`;
