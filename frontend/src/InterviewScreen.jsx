import { useEffect, useRef, useState } from "react";
import { Scores, Feedback } from "./Pages";
import { COUNT, LEVELS, composite, firstQuestion, nextLevel, pickQuestion, roleQuestion } from "./adaptive";

const END = 1e9;

export default function InterviewScreen({ config, onExit, onFinish }) {
  const [questions, setQuestions] = useState(() => {
    if (config.fixed) return [config.fixed];
    const first = firstQuestion(config);
    return first ? [first] : [];
  });
  const [total, setTotal] = useState(config.fixed ? 1 : COUNT[config.duration]);
  const [index, setIndex] = useState(0);
  const [recording, setRecording] = useState(false);
  const [error, setError] = useState("");
  const [ready, setReady] = useState(false);
  const [results, setResults] = useState({});
  const [history, setHistory] = useState(() => (config.fixed ? { 0: config.fixed.previous || [] } : {}));
  const [live, setLive] = useState("");
  const [seconds, setSeconds] = useState(config.duration * 60);
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const recorderRef = useRef(null);
  const recognitionRef = useRef(null);
  const timeUpRef = useRef(false);
  const finishedRef = useRef(false);
  const framesRef = useRef([]);
  const frameTimerRef = useRef(null);
  const questionsRef = useRef(questions);
  questionsRef.current = questions;

  const done = index >= total || index >= END || questions.length === 0;
  const q = questions[index];
  const r = results[index];
  const prev = history[index] || [];
  const busy = r?.loading;
  const adaptive = config.adaptive !== false;
  const level = q ? (adaptive ? nextLevel(q.difficulty, composite(config.type, r)) : q.difficulty) : null;
  const direction = q ? (level === q.difficulty ? "same level" : LEVELS.indexOf(level) > LEVELS.indexOf(q.difficulty) ? "harder" : "easier") : "";
  const canTryAgain = r && !r.loading && !recording;

  useEffect(() => {
    let closed = false;
    navigator.mediaDevices
      .getUserMedia({ video: true, audio: true })
      .then((stream) => {
        if (closed) return stream.getTracks().forEach((t) => t.stop());
        streamRef.current = stream;
        if (videoRef.current) videoRef.current.srcObject = stream;
        setReady(true);
      })
      .catch(() => setError("Allow camera and microphone in your browser, then reload."));
    return () => {
      closed = true;
      streamRef.current?.getTracks().forEach((t) => t.stop());
    };
  }, []);

  function speak(text) {
    window.speechSynthesis.cancel();
    const voice = new SpeechSynthesisUtterance(text);
    voice.lang = "en-IN";
    voice.rate = 0.95;
    window.speechSynthesis.speak(voice);
  }

  useEffect(() => {
    setLive("");
    if (q) speak(q.question);
    return () => window.speechSynthesis.cancel();
  }, [index]);

  useEffect(() => () => {
    recognitionRef.current?.abort();
    clearInterval(frameTimerRef.current);
  }, []);

  useEffect(() => {
    const end = Date.now() + config.duration * 60000;
    const timer = setInterval(() => {
      const left = Math.max(0, Math.round((end - Date.now()) / 1000));
      setSeconds(left);
      if (left === 0) {
        clearInterval(timer);
        timeUpRef.current = true;
        window.speechSynthesis.cancel();
        if (recorderRef.current?.state === "recording") stop();
        else setIndex(END);
      }
    }, 500);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    if (!done || questions.length === 0 || finishedRef.current) return;
    if (Object.values(results).some((x) => x.loading)) return;
    finishedRef.current = true;
    onFinish({
      id: Date.now(),
      date: new Date().toISOString(),
      config,
      items: questions.map((item, i) => ({
        question: item.question,
        reference_answer: item.reference_answer,
        level: item.difficulty,
        keywords: item.keywords || [],
        previous: history[i] || [],
        result: results[i] || null,
      })),
    });
  }, [done, results]);

  async function analyze(i, blob, frames = []) {
    const save = (x) => setResults((old) => ({ ...old, [i]: x }));
    save({ loading: true });
    const form = new FormData();
    form.append("audio", blob, "answer.webm");
    form.append("reference_answer", questionsRef.current[i].reference_answer);
    form.append("keywords", questionsRef.current[i].keywords.join(","));
    form.append("question", questionsRef.current[i].question);
    form.append("qtype", config.type);
    frames.forEach((f, k) => form.append("frames", f, `f${k}.jpg`));
    try {
      const res = await fetch("http://127.0.0.1:8000/analyze", { method: "POST", body: form });
      if (!res.ok) throw new Error();
      save(await res.json());
    } catch {
      save({ failed: true });
    }
  }

  function startCaptions() {
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Recognition) return setLive("Live text works only in Chrome or Edge.");
    const rec = new Recognition();
    rec.lang = "en-IN";
    rec.continuous = true;
    rec.interimResults = true;
    let finalText = "";
    let latest = "";
    rec.onresult = (e) => {
      let interim = "";
      for (let k = e.resultIndex; k < e.results.length; k++) {
        const t = e.results[k][0].transcript;
        if (e.results[k].isFinal) finalText += t + " ";
        else interim += t;
      }
      latest = finalText + interim;
      setLive(latest);
    };
    rec.onend = () => {
      if (recognitionRef.current === rec && recorderRef.current?.state === "recording") {
        finalText = latest ? latest.trim() + " " : "";
        rec.start();
      }
    };
    setLive("");
    recognitionRef.current = rec;
    rec.start();
  }

  function captureFrame() {
    const video = videoRef.current;
    if (!video || !video.videoWidth) return;
    const canvas = document.createElement("canvas");
    canvas.width = 320;
    canvas.height = Math.round((320 * video.videoHeight) / video.videoWidth);
    canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob((blob) => blob && framesRef.current.push(blob), "image/jpeg", 0.7);
  }

  function start() {
    window.speechSynthesis.cancel();
    framesRef.current = [];
    clearInterval(frameTimerRef.current);
    frameTimerRef.current = setInterval(captureFrame, 500);
    const i = index;
    const earlier = results[i];
    if (earlier && earlier.answer_score !== undefined) {
      setHistory((h) => ({ ...h, [i]: [...(h[i] || []), earlier.answer_score] }));
    }
    const chunks = [];
    const recorder = new MediaRecorder(streamRef.current);
    recorder.ondataavailable = (e) => chunks.push(e.data);
    recorder.onstop = () => {
      analyze(i, new Blob(chunks, { type: recorder.mimeType }), [...framesRef.current]);
      if (timeUpRef.current) setIndex(END);
    };
    recorder.start();
    recorderRef.current = recorder;
    startCaptions();
    setRecording(true);
  }

  function stop() {
    clearInterval(frameTimerRef.current);
    recorderRef.current.stop();
    recognitionRef.current?.stop();
    setRecording(false);
  }

  function next() {
    const used = new Set(questions.map((x) => x.question));
    const wantsRole = config.type === "HR" && index === 0 && !used.has(roleQuestion(config).question);
    const upcoming = index + 1 < total ? (wantsRole ? roleQuestion(config) : pickQuestion(config, level, used)) : null;
    if (!upcoming) {
      setTotal(questions.length);
      setIndex(questions.length);
      return;
    }
    setQuestions([...questions, upcoming]);
    setIndex(index + 1);
  }

  const btn = { padding: "12px 24px", borderRadius: 10, border: 0, background: "#4b38d3", color: "#fff", cursor: "pointer", fontSize: 16 };
  const last = index + 1 >= total;

  return (
    <div style={{ maxWidth: 760, margin: "0 auto" }}>
      <button style={{ ...btn, background: "#777" }} onClick={onExit}>← Back</button>
      {questions.length === 0 ? (
        <h2>No questions for these choices yet. Go back and change the skills or type.</h2>
      ) : done ? (
        <h2>Analyzing your answers and preparing your report...</h2>
      ) : (
        <>
          <p>Question {index + 1} of {total} · Level: {q.difficulty}</p>
          <p style={{ fontSize: 22, fontWeight: 700, color: seconds < 60 ? "crimson" : "#4b38d3" }}>
            ⏱ {Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, "0")}
          </p>
          <h2>{q.question}</h2>
          <button style={{ ...btn, marginBottom: 12, opacity: recording ? 0.5 : 1 }} disabled={recording} onClick={() => speak(q.question)}>🔊 Ask again</button>
        </>
      )}
      <video ref={videoRef} autoPlay muted playsInline
        style={{ width: "100%", borderRadius: 16, background: "#000", display: done || questions.length === 0 ? "none" : "block" }} />
      {error && <p style={{ color: "crimson" }}>{error}</p>}
      {!done && (
        <div style={{ display: "flex", gap: 12, marginTop: 16, flexWrap: "wrap" }}>
          {recording
            ? <button style={{ ...btn, background: "crimson" }} onClick={stop}>■ Stop</button>
            : <button style={{ ...btn, opacity: ready ? 1 : 0.5 }} disabled={!ready} onClick={start}>{canTryAgain ? "↻ Try this question again" : "● Record answer"}</button>}
          <button style={{ ...btn, opacity: recording || busy ? 0.5 : 1 }} disabled={recording || busy} onClick={next}>
            {last ? "Finish" : "Next question"}
          </button>
        </div>
      )}
      {!done && (recording || live) && (
        <p style={{ marginTop: 16, padding: 16, borderRadius: 12, border: "1px solid #cfc8f3" }}>
          <b>Live:</b> {live || "Listening..."}
        </p>
      )}
      {!done && r && (
        <div style={{ marginTop: 16, padding: 16, borderRadius: 12, background: "#eeebff" }}>
          {r.loading ? <p>Analyzing your answer...</p>
            : r.failed ? <p>Could not reach the backend. Check that it is running.</p>
            : r.message ? <p>{r.message}</p>
            : <>
                {prev.length > 0 && (
                  <p><b>Attempt {prev.length + 1}:</b> previous answer score {prev[prev.length - 1]}, now {r.answer_score} ({r.answer_score - prev[prev.length - 1] >= 0 ? "+" : ""}{r.answer_score - prev[prev.length - 1]})</p>
                )}
                <Scores r={r} />
                <p><b>You said:</b> {r.transcript}</p>
                <Feedback r={r} type={config.type} />
                <details><summary>Show sample answer</summary><p>{q.reference_answer}</p></details>
                {adaptive && !last && composite(config.type, r) !== null && (
                  <p><b>Next question:</b> {direction === "same level" ? "same level" : direction} ({level}), based on this answer.</p>
                )}
              </>}
        </div>
      )}
    </div>
  );
}
