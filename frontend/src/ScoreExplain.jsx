// [what lowered the score, what helped the score]
const TEXT = {
  "Relevance to the question": ["Your answer did not stay close to the question.", "Your answer was relevant to the question."],
  "Link to the question wording": ["Your answer was not clearly linked to what was asked.", "Your answer linked well to the question."],
  "Closeness to the sample answer": ["Your overall meaning was different from the expected answer.", "Your overall meaning matched the expected answer well."],
  "Best matching sentence": ["You did not give one clear sentence that states the main point.", "You stated the main point clearly."],
  "Key words covered": ["You missed some important words.", "You used the important words."],
  "Answer length": ["The length of your answer lowered your score.", "The length of your answer helped."],
  "Number of sentences": ["The number of sentences lowered your score.", "You split your answer into a good number of sentences."],
  "Sentence length": ["Your sentence length lowered your score. Use short, complete sentences.", "Your sentence length was good."],
  "Word variety": ["You repeated the same words.", "You used a good variety of words."],
};

export default function ScoreExplain({ data }) {
  if (!data || data.length === 0) return null;
  return (
    <>
      <b>Why this score</b>
      <ul>
        {data.map((e) => TEXT[e.label] && <li key={e.label}>{TEXT[e.label][e.points < 0 ? 0 : 1]}</li>)}
      </ul>
    </>
  );
}
