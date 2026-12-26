// Shows problems that repeat across the last 5 interviews.
// Rule based: the limits below are chosen by hand, not trained.
const CHECKS = [
  ["Too many filler words", (r) => r.filler_words, (v) => v >= 4, "Pause quietly instead of saying um or uh."],
  ["Long pauses", (r) => r.long_pauses, (v) => v >= 3, "Plan your first sentence before you start."],
  ["Speaking too slowly", (r) => r.words_per_minute, (v) => v < 110, "Aim for 120 to 160 words per minute."],
  ["Speaking too fast", (r) => r.words_per_minute, (v) => v > 170, "Slow down and pause between points."],
  ["Missing key points", (r) => r.dimensions?.key_points, (v) => v < 50, "Note the main ideas before answering."],
  ["Answer not relevant enough", (r) => r.dimensions?.relevance, (v) => v < 50, "Start with a direct answer to the question."],
  ["Incomplete answers", (r) => r.dimensions?.completeness, (v) => v < 50, "Add a reason or an example."],
  ["Unclear answers", (r) => r.dimensions?.clarity, (v) => v < 60, "Use short sentences and fewer fillers."],
];

export default function WeakSpots({ sessions }) {
  // sessions are stored newest first
  const answers = sessions
    .slice(0, 5)
    .flatMap((s) => s.items)
    .map((i) => i.result)
    .filter((r) => r && !r.failed && !r.message);

  const found = CHECKS.map(([name, get, isBad, tip]) => {
    const values = answers.map(get).filter((v) => typeof v === "number");
    const bad = values.filter(isBad).length;
    return { name, tip, bad, total: values.length };
  })
    // repeated = at least 2 answers and at least 30% of them
    .filter((w) => w.bad >= 2 && w.bad / w.total >= 0.3)
    .sort((a, b) => b.bad / b.total - a.bad / a.total)
    .slice(0, 3);

  return (
    <>
      <h3 style={{ marginTop: 24 }}>Recurring weaknesses</h3>
      {found.length === 0 ? (
        <p>No repeated problem found in your last 5 interviews.</p>
      ) : (
        found.map((w) => (
          <div key={w.name} className="pg-card">
            <b>{w.name}</b>
            <p>Seen in {w.bad} of {w.total} answers. {w.tip}</p>
          </div>
        ))
      )}
    </>
  );
}
