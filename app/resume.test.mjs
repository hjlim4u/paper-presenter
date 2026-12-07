// node --test app/resume.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { splitSentences, sentenceStarts, sentenceAt, isEcho } from "./resume.js";

const text = "ReAct의 핵심은 간단합니다. 모델이 Thought, Action을 번갈아 생성합니다! 정말일까요? 끝입니다.";
const sents = splitSentences(text);

test("splits on sentence ends", () => assert.equal(sents.length, 4));

test("sentence start times come from the first character of each sentence", () => {
  const starts = [...text].map((_, i) => i / 10);
  const s = sentenceStarts(text, sents, starts);
  assert.deepEqual(s.map((x) => Math.round(x * 10)), sents.map((x) => text.indexOf(x)));
  assert.equal(sentenceAt(s, 0), 0);
  assert.equal(sentenceAt(s, s[2] + 0.01), 2);
  assert.equal(sentenceAt(s, 999), 3);
});

test("real narration timings cover every sentence in order", () => {
  for (const n of [1, 2, 3]) {
    const a = JSON.parse(readFileSync(new URL(`./audio/s${n}.json`, import.meta.url)));
    const s = sentenceStarts(a.text, splitSentences(a.text), a.starts);
    assert.ok(s.every((x, i) => i === 0 || x > s[i - 1]), `section ${n} starts not increasing`);
  }
});

test("echo of the audible sentence is recognised, a question is not", () => {
  const audible = "ReAct의 핵심은 간단합니다. 모델이 한 번에 답을 내지 않고, Thought, Action, Observation을 번갈아 생성합니다.";
  assert.ok(isEcho("모델이 한번에 답을 내지 않고 thought action observation을 번갈아", audible));
  assert.ok(!isEcho("잠깐만요, ReAct랑 Chain-of-Thought 차이가 정확히 뭐예요?", audible));
  assert.ok(!isEcho("네", audible)); // too short to judge
});
