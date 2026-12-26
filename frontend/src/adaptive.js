import all from "./questions.json";

export const BANK = all.filter((q) => q.experience !== "Experienced");
const experienced = all.filter((q) => q.experience === "Experienced");
export const COUNT = { 5: 4, 10: 7, 15: 10 };
export const LEVELS = ["Easy", "Medium", "Hard"];

export function composite(type, r) {
  if (!r || r.answer_score === undefined) return null;
  if (type === "Technical") return r.answer_score;
  return Math.round((r.answer_score + (r.confidence_score ?? r.answer_score)) / 2);
}

export function nextLevel(level, score) {
  const i = LEVELS.indexOf(level);
  if (score === null || score === undefined) return level;
  if (score >= 70) return LEVELS[Math.min(2, i + 1)];
  if (score < 40) return LEVELS[Math.max(0, i - 1)];
  return level;
}

function candidates(config, level, used) {
  const { type, skills, experience } = config;
  const match = (q) => q.type === type && q.difficulty === level && !used.has(q.question);
  // Experienced users should not get fresher basics, so the normal bank starts from Medium for them.
  const generalLevel = experience === "Experienced" && level === "Easy" ? "Medium" : level;
  const matchGeneral = (q) => q.type === type && q.difficulty === generalLevel && !used.has(q.question);
  return {
    senior: experience === "Experienced" ? experienced.filter(match) : [],
    general: BANK.filter((q) => matchGeneral(q) && (type !== "Technical" || skills.length === 0 || skills.includes(q.skill))),
  };
}

export function pickQuestion(config, level, used) {
  const here = LEVELS.indexOf(level);
  const order = [level, ...LEVELS.filter((l) => l !== level).sort((a, b) => Math.abs(LEVELS.indexOf(a) - here) - Math.abs(LEVELS.indexOf(b) - here))];
  for (const l of order) {
    const { senior, general } = candidates(config, l, used);
    const pool = senior.length && (!general.length || Math.random() < 0.7) ? senior : general;
    if (pool.length) return pool[Math.floor(Math.random() * pool.length)];
  }
  return null;
}

export function roleQuestion(config) {
  return {
    id: "ROLE",
    type: "HR",
    difficulty: config.difficulty,
    question: `Why are you interested in the ${config.role} role?`,
    reference_answer: `I am interested in the ${config.role} role because it matches my skills and projects, and I want to learn and contribute in it.`,
    keywords: [],
  };
}

export function firstQuestion(config) {
  if (config.type === "HR") {
    return BANK.find((q) => q.question === "Tell me about yourself.") || roleQuestion(config);
  }
  return pickQuestion(config, config.difficulty, new Set());
}
