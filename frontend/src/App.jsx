import { useEffect, useState } from "react";
import Login from "./Login";
import Welcome from "./Welcome";
import Landing from "./Landing";
import ConfigureInterview from "./ConfigureInterview";
import InterviewScreen from "./InterviewScreen";
import { Dashboard, ReportView, MyReports, Progress, Settings, Help } from "./Pages";


const read = (k, fallback) => { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : fallback; } catch { return fallback; } };
const write = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* storage full or blocked */ } };

const NAV = [["dashboard", "🏠", "Home"], ["reports", "📊", "My Reports"], ["progress", "📈", "Progress"], ["settings", "⚙️", "Settings"], ["help", "❓", "Help"]];
const API = "http://127.0.0.1:8000";
const AUTH = "internerva.auth";
const authHeader = () => { const a = read(AUTH, null); return a ? { Authorization: "Bearer " + a.token } : {}; };

const send = (path, method, body) => fetch(API + path, { method, headers: { ...authHeader(), ...(body ? { "Content-Type": "application/json" } : {}) }, body: body ? JSON.stringify(body) : undefined }).catch(() => {});

const GROUP = { configure: "dashboard", interview: "dashboard", report: "reports" };

export default function App() {
  const [auth, setAuth] = useState(() => read(AUTH, null));
  const [screen, setScreen] = useState(null);
  const onLogin = (data) => { write(AUTH, data); setAuth(data); };
  const onLogout = async () => { await send("/auth/logout", "POST"); localStorage.removeItem(AUTH); setAuth(null); setScreen(null); };

  useEffect(() => {
    if (!auth) return;
    fetch(API + "/auth/me", { headers: authHeader() }).then((r) => { if (r.status === 401) { localStorage.removeItem(AUTH); setAuth(null); } }).catch(() => {});
  }, []);

  if (!auth) return <div className="app"><style>{css}</style>{screen ? <Login api={API} initialMode={screen} onLogin={onLogin} onBack={() => setScreen(null)} /> : <Landing onStart={setScreen} />}</div>;
  return <Main key={auth.user.id} user={auth.user} onLogout={onLogout} />;
}

function Main({ user, onLogout }) {
  const KEY = "internerva.sessions." + user.id;
  const [page, setPage] = useState("welcome");
  const [config, setConfig] = useState(null);
  const [openId, setOpenId] = useState(null);
  const [sessions, setSessions] = useState(() => read(KEY, []));

  const save = (list) => { setSessions(list); write(KEY, list); };

  useEffect(() => {
    fetch(API + "/sessions", { headers: authHeader() }).then((r) => (r.ok ? r.json() : Promise.reject())).then(async (stored) => {
      const ids = new Set(stored.map((s) => String(s.id)));
      for (const s of read(KEY, []).filter((x) => !ids.has(String(x.id))).reverse()) await send("/sessions", "POST", s);
      setSessions((current) => {
        const have = new Set(current.map((s) => String(s.id)));
        const merged = [...current, ...stored.filter((s) => !have.has(String(s.id)))];
        write(KEY, merged);
        return merged;
      });
    }).catch(() => {});
  }, []);
  const open = (id) => { setOpenId(id); setPage("report"); };
  const finish = (session) => { save([session, ...sessions]); send("/sessions", "POST", session); open(session.id); };
  if (page === "welcome") return <div className="app"><style>{css}</style><Welcome onStart={() => setPage("configure")} /></div>;
  const active = GROUP[page] || page;

  let view;
  if (page === "configure") view = <ConfigureInterview onBack={() => setPage("dashboard")} onContinue={(c) => { setConfig(c); setPage("interview"); }} />;
  else if (page === "interview") view = <InterviewScreen config={config} onExit={() => setPage("dashboard")} onFinish={finish} />;
  else if (page === "report") view = <ReportView session={sessions.find((s) => s.id === openId)} onBack={() => setPage("reports")} onNew={() => setPage("configure")} />;
  else if (page === "reports") view = <MyReports sessions={sessions} onOpen={open} onDelete={(id) => { save(sessions.filter((s) => s.id !== id)); send("/sessions/" + encodeURIComponent(id), "DELETE"); }} onStart={() => setPage("configure")} />;
  else if (page === "progress") view = <Progress sessions={sessions} onStart={() => setPage("configure")} />;
  else if (page === "settings") view = <Settings onClear={() => { save([]); send("/sessions", "DELETE"); }} />;
  else if (page === "help") view = <Help />;
  else view = <Dashboard sessions={sessions} onStart={() => setPage("configure")} onOpen={open} />;

  return (
    <div className="app">
      <style>{css}</style>
      <aside className="app-side">
        <div className="app-logo">🧠<br />Internerva AI</div>
        {NAV.map(([id, icon, label]) => (
          <button key={id} type="button" className={"app-nav" + (active === id ? " on" : "")} onClick={() => setPage(id)}>{icon} {label}</button>
        ))}
        <button type="button" className="app-nav" onClick={onLogout}>Logout ({user.name})</button>
        <div className="app-promo">🚀<br />Prepare Smarter.<br />Perform Better.</div>
      </aside>
      <div className="app-content">
        {page === "configure" ? view : <div className="pg">{view}</div>}
      </div>
    </div>
  );
}

const css = `
.app .pg-btn{color:#fff}.app .pg-btn.big{color:#4b38d3}.app .pg-link{color:#4b38d3}
body{margin:0}
.app{display:flex;min-height:100vh;background:#ece9ff;color:#17104d;font-family:Inter,system-ui,sans-serif}
.app *{box-sizing:border-box}
.app button,.app input{font:inherit;color:inherit}
.app button{cursor:pointer}
.app-side{width:190px;flex-shrink:0;background:#1f1a55;color:#fff;padding:24px 12px}
.app-logo{text-align:center;font-weight:700;font-size:20px;margin-bottom:32px}
.app-nav{display:block;width:100%;text-align:left;border:0;background:none;color:#fff;padding:14px;border-radius:12px;margin-bottom:6px}
.app-nav:hover{background:#2c2670}
.app-nav.on{background:#4b38d3}
.app-promo{margin-top:40px;text-align:center;background:#2c2670;border-radius:14px;padding:18px 8px;font-size:14px}
.app-content{flex:1;min-width:0}
.pg{margin:24px;padding:28px;background:#fbfaff;border-radius:22px;max-width:980px}
.pg h1{margin:0 0 6px;font-size:30px}
.pg h2{margin:0 0 6px}
.pg h3{margin:0 0 10px}
.pg p{color:#57527a;font-size:14px;margin:6px 0}
.pg-sub{margin-bottom:20px!important}
.pg-hero{display:flex;gap:20px;justify-content:space-between;align-items:center;flex-wrap:wrap;background:#4b38d3;color:#fff;border-radius:18px;padding:24px;margin-bottom:20px}
.pg-hero p{color:#e6e1ff}
.pg-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px;margin-top:6px}
.pg-stat{background:#eeebff;border-radius:14px;padding:16px;display:flex;flex-direction:column;gap:6px}
.pg-stat span{font-size:13px;color:#57527a}
.pg-stat b{font-size:24px}
.pg-card{background:#eeebff;border-radius:14px;padding:16px;margin:12px 0}
.pg-row{display:flex;justify-content:space-between;align-items:center;gap:12px;width:100%;text-align:left;background:#fff;border:1px solid #ddd8f5;border-radius:12px;padding:14px 16px;margin-bottom:10px}
.pg-row.static{cursor:default}
.pg-rowmain{flex:1;display:flex;justify-content:space-between;align-items:center;gap:12px;background:none;border:0;text-align:left;padding:0}
.pg-btn{background:#4b38d3;color:#fff;border:0;border-radius:12px;padding:12px 22px;font-weight:700}
.pg-btn.big{background:#fff;color:#4b38d3;padding:16px 28px}
.pg-btn.danger{background:#d12c2c}
.pg-link{background:none;border:0;color:#4b38d3;text-decoration:underline;padding:4px}
.pg-input{border:1px solid #cfc8f3;border-radius:10px;padding:11px 12px;margin-top:6px;width:260px;max-width:100%}
.pg-empty{text-align:center;padding:30px;background:#eeebff;border-radius:14px}
@media (max-width:700px){.app{flex-direction:column}.app-side{width:auto;display:flex;gap:6px;overflow-x:auto;padding:10px}.app-logo,.app-promo{display:none}.app-nav{white-space:nowrap;width:auto;margin:0}.pg{margin:8px;padding:16px}}
`;
