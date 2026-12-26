import { useState } from "react";

const ROLE_SKILLS = {
  "Software Engineer": ["Python", "DSA", "OOP", "SQL", "Programming", "DBMS"],
  "Python Developer": ["Python", "OOP", "SQL", "DSA"],
  "Java Developer": ["Java", "OOP", "SQL", "DSA"],
  "Data Analyst": ["SQL", "Excel", "Python", "Statistics"],
  "Data Scientist": ["Python", "Statistics", "Machine Learning", "SQL"],
  "AI Engineer": ["Python", "Deep Learning", "NLP", "Machine Learning"],
  "ML Engineer": ["Python", "Machine Learning", "Statistics", "DSA"],
  "Frontend Developer": ["HTML", "CSS", "JavaScript", "React"],
  "Backend Developer": ["Python", "APIs", "SQL", "DBMS"],
};
const TYPES = [["HR", "👥"], ["Technical", "</>"], ["Behavioral", "💬"], ["Situational", "💡"]];

const Choice = ({ active, onClick, children }) => (
  <button type="button" className={"ci-opt" + (active ? " on" : "")} aria-pressed={active} onClick={onClick}>
    {children}
  </button>
);
const Head = ({ n, title, sub }) => (
  <div className="ci-head">
    <span className="ci-num">{n}</span>
    <div><h3>{title}</h3><p>{sub}</p></div>
  </div>
);

export default function ConfigureInterview({ onContinue = (config) => console.log(config), onBack, onDeviceCheck }) {
  const [role, setRole] = useState("Software Engineer");
  const [experience, setExperience] = useState("Fresher");
  const [type, setType] = useState("HR");
  const [skills, setSkills] = useState(["Python", "DSA", "OOP", "SQL"]);
  const [difficulty, setDifficulty] = useState("Easy");
  const [duration, setDuration] = useState(10);
  const [adaptive, setAdaptive] = useState(true);
  const [consent, setConsent] = useState(false);
  const [deviceMsg, setDeviceMsg] = useState("Make sure your camera and microphone are working properly.");

  const options = ROLE_SKILLS[role].filter((s) => !skills.includes(s));

  const needSkills = type === "Technical" && skills.length < 2;

  function changeRole(r) {
    setRole(r);
    setSkills(ROLE_SKILLS[r].slice(0, 4));
  }

  async function checkDevice() {
    if (onDeviceCheck) return onDeviceCheck();
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
      stream.getTracks().forEach((t) => t.stop());
      setDeviceMsg("Camera and microphone are working.");
    } catch {
      setDeviceMsg("Could not access them. Allow camera and microphone in your browser.");
    }
  }

  return (
    <div className="ci">
      <style>{css}</style>

      <main className="ci-main">
        <button type="button" className="ci-back" onClick={onBack}>← Back to Dashboard</button>
        <h1>💼 Configure Your Interview</h1>
        <p className="ci-sub">Customize your preferences to get the most relevant and personalized interview experience.</p>

        <div className="ci-cols">
          <div>
            <section>
              <Head n="1" title="Select Your Job Role" sub="Choose the role you are preparing for." />
              <div className="ci-row">
                <select value={role} onChange={(e) => changeRole(e.target.value)} aria-label="Job role">
                  {Object.keys(ROLE_SKILLS).map((r) => <option key={r}>{r}</option>)}
                </select>
              </div>
            </section>

            <div className="ci-pair">
              <section>
                <Head n="2" title="Experience Level" sub="Are you a fresher or experienced?" />
                <div className="ci-row">
                  {["Fresher", "Experienced"].map((x) => <Choice key={x} active={experience === x} onClick={() => setExperience(x)}>{x}</Choice>)}
                </div>
              </section>
              <section>
                <Head n="3" title="Interview Type" sub="Select the type of interview." />
                <div className="ci-types">
                  {TYPES.map(([t, icon]) => <Choice key={t} active={type === t} onClick={() => setType(t)}><b>{icon}</b><br />{t} Interview</Choice>)}
                </div>
              </section>
            </div>

            <div className="ci-pair">
              {type === "Technical" && (
              <section>
                <Head n="4" title="Required Skills (Optional)" sub="Choose relevant skills for better questions." />
                <div className="ci-skills">
                  {skills.map((s) => (
                    <button type="button" key={s} className="ci-chip" onClick={() => setSkills(skills.filter((x) => x !== s))}>{s} ✕</button>
                  ))}
                  <select value="" aria-label="Add skill" onChange={(e) => setSkills([...skills, e.target.value])}>
                    <option value="" disabled>+ Add</option>
                    {options.map((s) => <option key={s}>{s}</option>)}
                  </select>
                </div>
              </section>
              )}
              <section>
                <Head n={type === "Technical" ? "5" : "4"} title="Starting Difficulty" sub="Select the level of your first question." />
                <div className="ci-row">
                  {["Easy", "Medium", "Hard"].map((x) => <Choice key={x} active={difficulty === x} onClick={() => setDifficulty(x)}>{x}</Choice>)}
                </div>
                <label style={{ display: "block", marginTop: 10, fontSize: 14 }}>
                  <input type="checkbox" checked={adaptive} onChange={(e) => setAdaptive(e.target.checked)} /> Adaptive mode: the next questions get harder or easier based on your answers
                </label>
              </section>
            </div>

            <div className="ci-pair">
              <section>
                <Head n={type === "Technical" ? "6" : "5"} title="Interview Duration" sub="How long should your interview be?" />
                <div className="ci-row">
                  {[5, 10, 15].map((m) => <Choice key={m} active={duration === m} onClick={() => setDuration(m)}>🕒 {m} min</Choice>)}
                </div>
              </section>
              <div className="ci-device">
                <div><h3>🎥 Device Check</h3><p>{deviceMsg}</p></div>
                <button type="button" className="ci-opt" onClick={checkDevice}>Check Now</button>
              </div>
            </div>
          </div>

          <aside className="ci-card">
            <h3>🎯 Get Ready for Your Dream Job!</h3>
            <p>Practice with role-based questions and receive AI-powered insights.</p>
            <h4>What You’ll Get:</h4>
            <ul>
              {["Role-specific questions", "Confidence analysis", "Nervousness insights", "Answer quality feedback", "Personalized tips"].map((x) => <li key={x}>✅ {x}</li>)}
            </ul>
          </aside>
        </div>

        {needSkills && <p role="alert" style={{ color: "crimson", fontWeight: 700 }}>Please select at least 2 skills for a Technical interview.</p>}
        <footer>
          <label><input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} /> I agree to the recording and analysis of my audio/video for providing personalized feedback.</label>
          <button type="button" className="ci-go" disabled={!consent || needSkills}
            onClick={() => onContinue({ role, experience, type, skills, difficulty, duration, adaptive })}>
            Continue to Interview →
          </button>
        </footer>
      </main>
    </div>
  );
}

const css = `
body{margin:0}
.ci{color:#17104d;font-family:Inter,system-ui,sans-serif}
.ci *{box-sizing:border-box}
.ci button,.ci select,.ci input{font:inherit;color:inherit}
.ci button{cursor:pointer}
.ci-main{flex:1;margin:24px;padding:28px;background:#fbfaff;border-radius:22px;min-width:0}
.ci h1{margin:16px 0 6px;font-size:32px}
.ci h3{margin:0;font-size:17px}
.ci p{margin:4px 0;color:#57527a;font-size:14px}
.ci-back{border:0;background:none;padding:0}
.ci-cols{display:grid;grid-template-columns:1fr 240px;gap:28px;border-top:1px solid #ddd8f5;margin-top:16px}
.ci-pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:24px}
.ci section{margin-top:24px;min-width:0}
.ci-head{display:flex;gap:14px;margin-bottom:12px}
.ci-num{width:28px;height:28px;border-radius:50%;background:#4b38d3;color:#fff;display:grid;place-items:center;flex-shrink:0;font-weight:700}
.ci-row{display:flex;flex-wrap:wrap;gap:10px}
.ci select,.ci input:not([type=checkbox]){border:1px solid #cfc8f3;border-radius:10px;background:#fff;padding:11px 12px}
.ci-row>select{flex:1;min-width:200px;border-color:#4b38d3}
.ci-row>input{flex:1;min-width:160px}
.ci-opt{border:1px solid #cfc8f3;background:#fff;border-radius:12px;padding:11px 18px}
.ci-opt.on{border:2px solid #4b38d3;background:#e6e1ff;color:#3b27c4;font-weight:700}
.ci-types{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.ci-types .ci-opt{padding:12px 4px;font-size:13px}
.ci-skills{display:flex;flex-wrap:wrap;gap:8px;border:1px solid #cfc8f3;border-radius:12px;padding:10px;background:#fff}
.ci-chip{border:0;background:#e6e1ff;border-radius:8px;padding:6px 10px}
.ci-device{margin-top:24px;background:#eeebff;border-radius:14px;padding:18px;display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap}
.ci-card{background:#eeebff;border-radius:16px;padding:20px;margin-top:24px;align-self:start}
.ci-card ul{list-style:none;padding:0;line-height:2.1;font-size:14px}
.ci footer{display:flex;gap:16px;justify-content:space-between;align-items:center;flex-wrap:wrap;border-top:1px solid #ddd8f5;margin-top:24px;padding-top:20px}
.ci .ci-go{background:#4b38d3;color:#fff;border:0;border-radius:12px;padding:16px 48px;font-weight:700}
.ci .ci-go:disabled{opacity:.45;cursor:not-allowed}
@media (max-width:1100px){.ci-cols{grid-template-columns:1fr}}
@media (max-width:700px){.ci-main{margin:8px;padding:16px}.ci-pair{grid-template-columns:1fr}.ci-types{grid-template-columns:1fr 1fr}}
`;
