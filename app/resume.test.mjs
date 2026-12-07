// node --test app/resume.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { splitSentences, spokenCount, isReadingOf } from "./resume.js";

const sents = splitSentences("ReAct의 핵심은 간단합니다. 모델이 Thought, Action을 번갈아 생성합니다! 정말일까요? 끝입니다.");

test("splits on sentence ends", () => assert.equal(sents.length, 4));

test("counts fully spoken sentences, ignoring spacing and punctuation", () => {
  assert.equal(spokenCount(sents, ""), 0);
  assert.equal(spokenCount(sents, "ReAct의 핵심은 간단합니다 모델이 Thought, Action을 번갈"), 1);
  assert.equal(spokenCount(sents, sents.join(" ")), 4);
});

test("a reworded sentence counts as unsaid", () => {
  assert.equal(spokenCount(sents, "ReAct의 핵심은 단순합니다. 모델이 Thought, Action을 번갈아 생성합니다!"), 0);
});

test("tells a script reading from an answer", () => {
  assert.ok(isReadingOf("ReAct의 핵심은 간단합니다. 모델이", sents[0]));
  assert.ok(!isReadingOf("CoT는 추론만 하고 ReAct는 행동도 합니다.", sents[0]));
});
