const FEATURES = [
  ["Voice analysis", "Speaking speed, pauses and filler words."],
  ["Camera analysis", "Eye contact and head movement."],
  ["Answer feedback", "Scores and tips for every answer."],
  ["Progress reports", "See how you improve over time."],
];

export default function Landing({ onStart }) {
  return (
    <div className="pg" style={{ margin: "24px auto", flex: 1 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12, marginBottom: 20 }}>
        <h2>InterNerva AI</h2>
        <div>
          <button className="pg-link" type="button" onClick={() => onStart("login")}>Log in</button>
          <button className="pg-btn" type="button" onClick={() => onStart("register")}>Register</button>
        </div>
      </div>
      <div className="pg-hero">
        <div>
          <h1>Practice interviews. Get instant feedback.</h1>
          <p>Answer HR, technical and behavioural questions using your mic and camera.</p>
        </div>
        <button className="pg-btn big" type="button" onClick={() => onStart("register")}>Start practising</button>
      </div>
      <h3>Features</h3>
      <div className="pg-grid">
        {FEATURES.map(([title, text]) => <div className="pg-stat" key={title}><b style={{ fontSize: 17 }}>{title}</b><span>{text}</span></div>)}
      </div>
      <div className="pg-card">
        <h3>How it works</h3>
        <p>1. Register &nbsp; 2. Answer the questions &nbsp; 3. Read your report</p>
      </div>
      <p>All scores are estimates for practice. They do not replace a human interviewer.</p>
    </div>
  );
}
