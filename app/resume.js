// Where to resume a section after the audience cuts in.
const norm = (s) => s.replace(/[\s.,!?"'“”‘’()·:;\-]/g, "");

export const splitSentences = (text) =>
  text.split(/(?<=[.?!])\s+/).map((s) => s.trim()).filter(Boolean);

// Sentences of `sents` the agent finished saying, given the text it actually spoke before the cut.
// A sentence the agent reworded counts as unsaid, so it is repeated rather than skipped.
export function spokenCount(sents, spoken) {
  const said = norm(spoken);
  let n = 0;
  while (n < sents.length && said.includes(norm(sents[n]))) n++;
  return n;
}

// True when an agent response was a reading of this chunk (not an answer to the audience).
export const isReadingOf = (response, firstSentence) => norm(response).includes(norm(firstSentence).slice(0, 20));
