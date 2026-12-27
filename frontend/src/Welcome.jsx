const DOTS = Array.from({ length: 45 }, (_, i) => ({ left: (i * 37) % 100 + "%", top: (i * 61) % 100 + "%", animationDelay: (i % 9) * 0.4 + "s" }));
const CHECKS = ["Voice", "Camera", "Answer"];

export default function Welcome({ onStart }) {
  return (
    <div className="wc">
      <style>{css}</style>
      {DOTS.map((d, i) => <i key={i} className="wc-dot" style={d} />)}
      <div className="wc-text">
        <h3>Build Your <span>Interview Confidence</span></h3>
        <h1><b className="g1">Speak.</b><b className="g2">Practise.</b><b className="g3">Improve!</b></h1>
        <p>Mock interviews with your mic and camera, with feedback after every answer.</p>
        <button type="button" className="wc-main" onClick={onStart}>{"\u{1F680}"} Visit Dashboard</button>
      </div>
      <div className="wc-art">
        <div className="wc-blob" />
        <div className="wc-window">
          <small>AI Mock Interview</small>
          <div className="wc-screen">{"\u{1F469}\u200D\u{1F4BC}"}</div>
          <div className="wc-wave">{Array.from({ length: 18 }, (_, i) => <i key={i} style={{ animationDelay: (i % 6) * 0.15 + "s" }} />)}</div>
          {CHECKS.map((c) => <div className="wc-check" key={c}>{"\u2705"} {c} analysis</div>)}
        </div>
        <span className="wc-icon a">{"\u{1F3C6}"}</span>
        <span className="wc-icon z">{"\u{1F393}"}</span>
      </div>
    </div>
  );
}

const css = `
.wc{flex:1;position:relative;overflow:hidden;min-height:100vh;display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));align-items:center;gap:40px;padding:40px 7vw;color:#fff;background:#111827}
.wc-dot{position:absolute;width:5px;height:5px;border-radius:50%;background:#fff;opacity:.2;animation:wc-blink 3.6s ease-in-out infinite}
.wc-text{position:relative;animation:wc-in .9s ease both}
.wc h3{font-size:24px;margin:0 0 12px;color:#e5e7eb}
.wc h3 span{color:#2dd4bf}
.wc h1{font-size:clamp(46px,6.5vw,96px);line-height:1.05;margin:0 0 22px}
.wc h1 b{display:block;-webkit-background-clip:text;background-clip:text;color:transparent}
.wc .g1{background-image:linear-gradient(90deg,#f97316,#ec4899)}
.wc .g2,.wc .g3{background-image:linear-gradient(90deg,#14b8a6,#3b82f6)}
.wc p{color:#cbd5e1;font-size:20px;line-height:1.6;max-width:560px;margin:0 0 32px}
.app .wc .wc-main{background:linear-gradient(90deg,#3b82f6,#2563eb);color:#fff;border:0;border-radius:999px;padding:20px 46px;font-size:19px;font-weight:700;animation:wc-glow 2s ease-in-out infinite}
.wc-art{position:relative;min-height:500px;display:flex;align-items:center;justify-content:center;animation:wc-in 1.2s ease both}
.wc-blob{position:absolute;width:430px;max-width:100%;height:430px;background:linear-gradient(135deg,#2563eb,#06b6d4 50%,#facc15);animation:wc-morph 8s ease-in-out infinite;opacity:.85}
.wc-window{position:relative;width:310px;background:#0f172a;border:1px solid #334155;border-radius:22px;padding:20px;box-shadow:0 30px 70px rgba(0,0,0,.6);animation:wc-float 6s ease-in-out infinite}
.wc-window small{color:#94a3b8;font-weight:700}
.wc-screen{margin:12px 0;border-radius:14px;background:linear-gradient(135deg,#312e81,#7c3aed);text-align:center;font-size:90px;padding:14px}
.wc-wave{display:flex;align-items:center;justify-content:center;gap:4px;height:40px;margin-bottom:10px}
.wc-wave i{width:5px;height:8px;border-radius:4px;background:#2dd4bf;animation:wc-talk 1s ease-in-out infinite}
.wc-check{font-size:14px;margin-top:6px;color:#e2e8f0}
.wc-chip{position:absolute;background:#fff;color:#1f1a55;font-weight:700;border-radius:14px;padding:12px 20px;box-shadow:0 12px 30px rgba(0,0,0,.4);animation:wc-float 4s ease-in-out infinite}
.wc-chip.c0{top:40px;left:4%}
.wc-chip.c1{top:100px;right:2%;animation-delay:1s}
.wc-chip.c2{bottom:100px;left:0;animation-delay:2s}
.wc-chip.c3{bottom:40px;right:6%;animation-delay:3s}
.wc-icon{position:absolute;font-size:56px;animation:wc-float 5s ease-in-out infinite}
.wc-icon.a{top:6px;right:22%}
.wc-icon.z{bottom:10px;left:20%;animation-delay:2s}
@keyframes wc-in{from{opacity:0;transform:translateY(40px)}}
@keyframes wc-float{50%{transform:translateY(-16px)}}
@keyframes wc-blink{50%{opacity:.9;transform:translateY(12px)}}
@keyframes wc-talk{50%{height:36px}}
@keyframes wc-glow{50%{box-shadow:0 0 34px #3b82f6}}
@keyframes wc-morph{0%,100%{border-radius:60% 40% 55% 45%/55% 50% 50% 45%}50%{border-radius:42% 58% 40% 60%/45% 60% 40% 55%}}
`;
