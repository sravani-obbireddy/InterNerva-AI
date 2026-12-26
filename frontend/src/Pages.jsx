import { useState } from "react";
import ScoreExplain from "./ScoreExplain";
import WeakSpots from "./WeakSpots";

export const avg = (items) => {
  const v = items.map((i) => i.result?.answer_score).filter((x) => typeof x === "number");
  return v.length ? Math.round(v.reduce((a, b) => a + b, 0) / v.length) : null;
};
export const avgOf = (items, key) => {
  const v = items.map((i) => i.result?.[key]).filter((x) => typeof x === "number");
  return v.length ? Math.round(v.reduce((a, b) => a + b, 0) / v.length) : null;
};
const when = (s) => new Date(s.date).toLocaleString();
const color = (n) => (n === null ? "#777" : n >= 70 ? "#1a8a4a" : n >= 40 ? "#c77d00" : "#d12c2c");

export function tips(r, type) {
  if (r.content_feedback && r.content_feedback.length) {
    return { content: r.content_feedback, delivery: r.feedback && r.feedback.length ? r.feedback : [] };
  }
  const content = [];
  const missed = r.keywords_missed || [];
  const words = (r.transcript || "").split(/\s+/).filter(Boolean).length;
  if (r.answer_score >= 70) content.push("Your answer covers the main idea well.");
  else if (r.answer_score < 40) content.push("Your answer is far from the expected answer. State the direct answer first, then explain it.");
  if (missed.length) {
    content.push(type === "Technical"
      ? `Key points you did not mention: ${missed.slice(0, 4).join(", ")}.`
      : `Ideas you could add: ${missed.slice(0, 4).join(", ")}.`);
  }
  if (words < 25) content.push("Your answer was short. Add a reason or a real example.");
  if ((type === "Behavioral" || type === "Situational") && r.answer_score < 70) {
    content.push("Structure it with STAR: Situation, Task, Action, Result.");
  }
  if (type === "HR" && words >= 25 && r.answer_score < 70) {
    content.push("Connect your answer to your skills, your projects and the role.");
  }
  return { content, delivery: r.feedback && r.feedback.length ? r.feedback : [] };
}

export function Feedback({ r, type }) {
  const t = tips(r, type);
  return (
    <>
      {t.content.length > 0 && (<><b>Feedback on your answer</b><ul>{t.content.map((x) => <li key={x}>{x}</li>)}</ul></>)}
      {t.delivery.length > 0 && (<><b>Feedback on your delivery and camera</b><ul>{t.delivery.map((x) => <li key={x}>{x}</li>)}</ul></>)}
    </>
  );
}

const level = (n, goodHigh) => {
  const good = goodHigh ? n >= 70 : n <= 35;
  const bad = goodHigh ? n < 40 : n > 65;
  return good ? "#1a8a4a" : bad ? "#d12c2c" : "#c77d00";
};

export function Scores({ r }) {
  const tiles = [
    ["Answer quality", r.answer_score, true],
    ["Confidence", r.confidence_score, true],
    ["Nervousness", r.nervousness_score, false], ["Camera", r.camera ? r.camera.camera_score : undefined, true],
  ];
  return (
    <div className="pg-grid" style={{ margin: "10px 0" }}>
      {tiles.map(([label, value, goodHigh]) => (
        <div className="pg-stat" key={label}>
          <span>{label}</span>
          {value === undefined ? <b>-</b> : <b style={{ color: level(value, goodHigh) }}>{value}/100</b>}
        </div>
      ))}
      {r.dimensions && (
        <div className="pg-stat" style={{ gridColumn: "1 / -1" }}>
          <span>Answer quality details</span>
          <span style={{ fontSize: 14, color: "#17104d" }}>
            Relevance {r.dimensions.relevance} · Key points {r.dimensions.key_points} · Completeness {r.dimensions.completeness} · Clarity {r.dimensions.clarity} · Closeness to expected answer {r.dimensions.closeness}
          </span>
        </div>
      )}
    </div>
  );
}

const Empty = ({ onStart, text, button = "Start your first interview" }) => (
  <div className="pg-empty">
    <p>{text}</p>
    {onStart && <button className="pg-btn" onClick={onStart}>{button}</button>}
  </div>
);

export function Dashboard({ sessions, onStart, onOpen }) {
  const scores = sessions.map((s) => avg(s.items)).filter((x) => x !== null);
  const average = scores.length ? Math.round(scores.reduce((a, b) => a + b, 0) / scores.length) : null;
  const best = scores.length ? Math.max(...scores) : null;
  const stats = [
    ["Interviews done", sessions.length],
    ["Average score", average === null ? "-" : `${average}/100`],
    ["Best score", best === null ? "-" : `${best}/100`],
    ["Last interview", sessions[0] ? new Date(sessions[0].date).toLocaleDateString() : "-"],
  ];
  return (
    <>
      <h1>👋 Welcome to Internerva AI</h1>
      <p className="pg-sub">Practice with role-based questions and get AI-powered feedback.</p>
      <div className="pg-hero">
        <div>
          <h2>Ready for your next mock interview?</h2>
          <p>Pick a role, type and difficulty. Your camera and microphone are used for the practice session.</p>
        </div>
        <button className="pg-btn big" onClick={onStart}>Start New Interview →</button>
      </div>
      <div className="pg-grid">
        {stats.map(([label, value]) => (
          <div className="pg-stat" key={label}><span>{label}</span><b>{value}</b></div>
        ))}
      </div>
      <h3 style={{ marginTop: 28 }}>Recent interviews</h3>
      {sessions.length === 0 ? <Empty text="No interviews yet." /> : sessions.slice(0, 3).map((s) => (
        <button key={s.id} className="pg-row" onClick={() => onOpen(s.id)}>
          <span><b>{s.config.role}</b> · {s.config.type} · {s.config.difficulty}<br /><small>{when(s)}</small></span>
          <b style={{ color: color(avg(s.items)) }}>{avg(s.items) === null ? "-" : `${avg(s.items)}/100`}</b>
        </button>
      ))}
    </>
  );
}

export function ReportView({ session, onBack, onNew }) {
  if (!session) return <Empty text="Report not found." />;
  const a = avg(session.items);
  const c = session.config;
  return (
    <>
      <button className="pg-link" onClick={onBack}>← Back</button>
      <h1>Interview report</h1>
      <p className="pg-sub">{c.role} · {c.experience} · {c.type} · {c.difficulty} · {c.duration} min · {when(session)}</p>
      <div className="pg-grid">
        <div className="pg-stat"><span>Average answer quality</span><b style={{ color: color(a) }}>{a === null ? "-" : `${a}/100`}</b></div>
        <div className="pg-stat"><span>Average confidence</span><b>{avgOf(session.items, "confidence_score") ?? "-"}</b></div>
        <div className="pg-stat"><span>Average nervousness</span><b>{avgOf(session.items, "nervousness_score") ?? "-"}</b></div>
      </div>
      <p>Nervousness is estimated from your voice (speed, pauses, filler words, pitch). Confidence uses your voice and camera. Camera score uses eye contact, head movement and a small trained model.</p>
      {session.items.map((it, i) => {
        const r = it.result;
        return (
          <div key={i} className="pg-card">
            <b>Q{i + 1}. {it.question}</b>
            <p>Level: {it.level || "-"}{it.previous && it.previous.length > 0 ? ` · Attempts: ${it.previous.length + 1} (${[...it.previous, r?.answer_score].join(" → ")})` : ""}</p>
            {!r ? <p>Not answered.</p>
              : r.failed ? <p>Could not reach the backend, so this answer was not scored.</p>
              : r.message ? <p>{r.message}</p>
              : <>
                  <Scores r={r} />
                  <p>Words per minute: {r.words_per_minute} | Filler words: {r.filler_words} | Long pauses: {r.long_pauses ?? "-"}</p>
                  <p><b>You said:</b> {r.transcript}</p>
                  <Feedback r={r} type={c.type} />
                  <ScoreExplain data={r.explanation} />
                </>}
            <p><b>Sample answer:</b> {it.reference_answer}</p>
          </div>
        );
      })}
      <button className="pg-btn" onClick={onNew}>Practice again</button>
    </>
  );
}

export function MyReports({ sessions, onOpen, onDelete, onStart }) {
  const [ask, setAsk] = useState(null);
  return (
    <>
      <h1>📊 My Reports</h1>
      <p className="pg-sub">All your past interviews. Open one to see the full report.</p>
      {sessions.length === 0 ? <Empty text="No reports yet." onStart={onStart} /> : sessions.map((s) => (
        <div key={s.id} className="pg-row static">
          <button className="pg-rowmain" onClick={() => onOpen(s.id)}>
            <span><b>{s.config.role}</b> · {s.config.type} · {s.config.difficulty}<br /><small>{when(s)} · {s.items.length} questions</small></span>
            <b style={{ color: color(avg(s.items)) }}>{avg(s.items) === null ? "-" : `${avg(s.items)}/100`}</b>
          </button>
          {ask === s.id
            ? <span><button className="pg-btn danger" onClick={() => { onDelete(s.id); setAsk(null); }}>Yes, delete</button> <button className="pg-link" onClick={() => setAsk(null)}>Cancel</button></span>
            : <button className="pg-link" onClick={() => setAsk(s.id)}>Delete</button>}
        </div>
      ))}
    </>
  );
}

export function Progress({ sessions, onStart }) {
  const list = [...sessions].reverse().map((s) => ({
    s,
    answer: avg(s.items),
    confidence: avgOf(s.items, "confidence_score"),
    nervousness: avgOf(s.items, "nervousness_score"),
  })).filter((x) => x.answer !== null);
  if (list.length < 2) return (
    <>
      <h1>📈 Progress</h1>
      <Empty
        text={`Complete at least 2 interviews to see your progress. You have completed ${list.length} so far.`}
        onStart={onStart}
        button={list.length === 0 ? "Start your first interview" : "Start a new interview"} />
    </>
  );
  const W = 640, H = 260, P = 40;
  const x = (i) => P + (i * (W - 2 * P)) / (list.length - 1);
  const y = (v) => H - P - (v / 100) * (H - 2 * P);
  const lines = [
    ["answer", "Answer quality", "#4b38d3"],
    ["confidence", "Confidence", "#1a8a4a"],
    ["nervousness", "Nervousness", "#c77d00"],
  ];
  const first = list[0], latest = list[list.length - 1];
  const change = (k) => (first[k] === null || latest[k] === null ? null : latest[k] - first[k]);
  const answered = sessions.flatMap((s) => s.items).map((i) => i.result).filter((r) => r && r.answer_score !== undefined);
  const byType = {};
  list.forEach(({ s, answer }) => { (byType[s.config.type] ||= []).push(answer); });
  return (
    <>
      <h1>📈 Progress</h1>
      <p className="pg-sub">Your average scores in each interview, oldest to newest.</p>
      <div style={{ overflowX: "auto" }}>
        <svg viewBox={`0 0 ${W} ${H}`} style={{ width: "100%", minWidth: 420, maxWidth: W }} role="img" aria-label="Scores per interview">
          {[0, 50, 100].map((v) => (
            <g key={v}><line x1={P} x2={W - P} y1={y(v)} y2={y(v)} stroke="#ddd8f5" /><text x={6} y={y(v) + 4} fontSize="12" fill="#57527a">{v}</text></g>
          ))}
          {lines.map(([k, , c]) => {
            const pts = list.map((p, i) => [x(i), p[k], i]).filter((p) => p[1] !== null);
            return (
              <g key={k}>
                {pts.length > 1 && <polyline fill="none" stroke={c} strokeWidth="3" points={pts.map((p) => `${p[0]},${y(p[1])}`).join(" ")} />}
                {pts.map((p) => <circle key={p[2]} cx={p[0]} cy={y(p[1])} r="4" fill={c} />)}
              </g>
            );
          })}
          {list.map((_, i) => <text key={i} x={x(i)} y={H - 12} fontSize="11" textAnchor="middle" fill="#57527a">#{i + 1}</text>)}
        </svg>
      </div>
      <div style={{ display: "flex", gap: 16, flexWrap: "wrap", fontSize: 14, margin: "6px 0 16px" }}>
        {lines.map(([k, label, c]) => <span key={k}><b style={{ color: c }}>●</b> {label}</span>)}
      </div>
      <div className="pg-grid">
        {lines.map(([k, label]) => {
          const d = change(k);
          const good = d === null ? null : k === "nervousness" ? d < 0 : d > 0;
          return (
            <div className="pg-stat" key={k}>
              <span>{label}: first to latest</span>
              <b style={{ color: good === null || d === 0 ? undefined : good ? "#1a8a4a" : "#d12c2c" }}>{d === null ? "-" : `${d > 0 ? "+" : ""}${d}`}</b>
            </div>
          );
        })}
        <div className="pg-stat"><span>Average speaking speed</span><b>{answered.length ? Math.round(answered.reduce((a, r) => a + (r.words_per_minute || 0), 0) / answered.length) : "-"} wpm</b></div>
      </div>
      <p>Lower nervousness is better. Confidence is estimated from your voice and camera. Nervousness is estimated from your voice only.</p>
      <WeakSpots sessions={sessions} />
      <h3 style={{ marginTop: 24 }}>By interview type</h3>
      {Object.entries(byType).map(([t, v]) => (
        <div key={t} className="pg-row static"><span><b>{t}</b> · {v.length} interview{v.length > 1 ? "s" : ""}</span><b>{Math.round(v.reduce((a, b) => a + b, 0) / v.length)}/100</b></div>
      ))}
    </>
  );
}

export function Settings({ onClear }) {
  const [ask, setAsk] = useState(false);
  return (
    <>
      <h1>⚙️ Settings</h1>
      <div className="pg-card">
        <b>Clear all data</b>
        <p>Deletes every saved interview and report from this browser. This cannot be undone.</p>
        {ask
          ? <><button className="pg-btn danger" onClick={() => { onClear(); setAsk(false); }}>Yes, delete everything</button> <button className="pg-link" onClick={() => setAsk(false)}>Cancel</button></>
          : <button className="pg-btn danger" onClick={() => setAsk(true)}>Clear data</button>}
      </div>
    </>
  );
}

export function Help() {
  const faq = [
    ["How does a mock interview work?", "Choose a role, interview type, difficulty and duration. The AI asks each question aloud, you record your answer, and you get a report at the end."],
    ["How is my answer score calculated?", "Your spoken answer is converted to text and compared with a sample answer for meaning and key points. It is an estimate for practice, not an official grade."],
    ["Why is my score low for an HR answer?", "HR and behavioural questions have many good answers. A low score can mean your wording differed from the sample, so also read the sample answer and the tips."],
    ["Where does my audio go?", "Audio is sent only to the backend running on this computer. Reports are saved in this browser and not uploaded anywhere."],
    ["Is my camera analysed?", "Yes. Eye contact, head movement and a small trained model give a camera score, which is used in your confidence score. It is only an estimate and can be wrong."],
    ["The interview does not start or no score appears.", "Allow camera and microphone in the browser, and check that the backend is running."],
  ];
  return (
    <>
      <h1>❓ Help</h1>
      {faq.map(([q, a]) => (<div key={q} className="pg-card"><b>{q}</b><p>{a}</p></div>))}
    </>
  );
}
