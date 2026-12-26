const FEATURES = [
  ["\u{1F3A4}", "Voice analysis", "Speed, pauses, filler words and pitch."],
  ["\u{1F4F7}", "Camera analysis", "Eye contact and head movement."],
  ["\u{1F4DD}", "Answer feedback", "Scores and tips after every answer."],
  ["\u{1F4C8}", "Progress reports", "Find weak spots and track improvement."],
];
const STEPS = ["Create your account", "Answer on mic and camera", "Read your report and improve"];

export default function Landing({ onStart }) {
  return (
    <div className="lp">
      <style>{css}</style>
      <header className="lp-top">
        <b>{"\u{1F9E0}"} InterNerva AI</b>
        <div>
          <button type="button" className="lp-ghost" onClick={() => onStart("login")}>Log in</button>
          <button type="button" className="lp-white" onClick={() => onStart("register")}>Register</button>
        </div>
      </header>
      <main className="lp-main">
        <div>
          <h1>Walk into your interview <span>prepared</span></h1>
          <p>Practise HR, technical, behavioural and situational questions, and get feedback after every answer.</p>
          <button type="button" className="lp-white lp-big" onClick={() => onStart("register")}>Start practising {"\u2192"}</button>
        </div>
        <div className="lp-grid">
          {FEATURES.map(([icon, title, text]) => <div className="lp-card" key={title}><i>{icon}</i><b>{title}</b><small>{text}</small></div>)}
        </div>
      </main>
      <div className="lp-steps">
        {STEPS.map((text, i) => <div key={text}><em>{i + 1}</em>{text}</div>)}
      </div>
      <footer>All scores are estimates for practice. They do not replace a human interviewer.</footer>
    </div>
  );
}

const css = `
.lp{flex:1;min-height:100vh;display:flex;flex-direction:column;padding:24px 6vw;color:#fff;background:radial-gradient(circle at 85% 15%,#8b5cf6 0,transparent 45%),radial-gradient(circle at 10% 90%,#2563eb 0,transparent 40%),#1a1447}
.lp-top{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;font-size:22px}
.app .lp button{border:0;border-radius:999px;padding:12px 26px;font-weight:700;font-size:15px}
.app .lp .lp-ghost{background:none;color:#fff}
.app .lp .lp-white{background:#fff;color:#4b38d3}
.app .lp .lp-big{padding:18px 40px;font-size:18px}
.lp-main{flex:1;display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:48px;align-items:center;padding:32px 0}
.lp h1{font-size:clamp(34px,4.5vw,64px);line-height:1.1;margin:0 0 20px}
.lp h1 span{color:#c4b5fd}
.lp p{color:#d9d2ff;font-size:18px;line-height:1.6;max-width:520px;margin:0 0 30px}
.lp-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:18px}
.lp-card{background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.18);border-radius:20px;padding:26px;display:flex;flex-direction:column;gap:10px;transition:transform .2s,background .2s}
.lp-card:hover{transform:translateY(-6px);background:rgba(255,255,255,.17)}
.lp-card i{font-style:normal;font-size:36px}
.lp-card b{font-size:18px}
.lp-card small{color:#d9d2ff;font-size:14px;line-height:1.5}
.lp-steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px}
.lp-steps div{display:flex;align-items:center;gap:14px;background:#fff;color:#1f1a55;border-radius:16px;padding:18px;font-weight:600}
.lp-steps em{font-style:normal;width:36px;height:36px;flex-shrink:0;border-radius:50%;background:#4b38d3;color:#fff;display:flex;align-items:center;justify-content:center}
.lp footer{text-align:center;color:#b8b0e8;font-size:13px;margin-top:20px}
`;
