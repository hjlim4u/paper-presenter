// Pure helpers for the presenter page: sentence timing and echo detection.
const norm = (s) => s.replace(/[\s.,!?"'“”‘’()·:;\-]/g, "").toLowerCase();

export const splitSentences = (text) =>
  text.split(/(?<=[.?!])\s+/).map((s) => s.trim()).filter(Boolean);

// Start time (seconds) of each sentence, from per-character start times of the narration audio.
export function sentenceStarts(text, sents, charStarts) {
  let at = 0;
  return sents.map((s) => {
    at = text.indexOf(s, at);
    if (at < 0) throw new Error(`sentence not found in narration text: ${s}`);
    return charStarts[at];
  });
}

// Index of the sentence playing at time t.
export const sentenceAt = (starts, t) => {
  let i = 0;
  while (i + 1 < starts.length && starts[i + 1] <= t) i++;
  return i;
};

const bigrams = (s) => { const n = norm(s), out = new Set(); for (let i = 0; i + 1 < n.length; i++) out.add(n.slice(i, i + 2)); return out; };

// True when a transcript is mostly the narration itself coming back through the microphone.
export function isEcho(transcript, audibleText, threshold = 0.6) {
  const t = bigrams(transcript);
  if (t.size < 3) return false;
  const a = bigrams(audibleText);
  let hit = 0;
  for (const g of t) if (a.has(g)) hit++;
  return hit / t.size >= threshold;
}
