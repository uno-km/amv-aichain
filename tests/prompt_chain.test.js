import test from "node:test";
import assert from "node:assert";
import { PromptTemplate, StringOutputParser } from "../js/esm/index.js";
import { BaseChatModel } from "../js/esm/core/base.js";

test("a prompt template can be followed by a chat model", async () => {
  class Echo extends BaseChatModel {
    async generate(messages) {
      return { message: { role: "assistant", content: messages.map((m) => `${m.role}:${m.content}`).join() } };
    }
  }
  const chain = PromptTemplate.fromTemplate("Say {word}").pipe(new Echo()).pipe(new StringOutputParser());
  assert.equal(await chain.invoke({ word: "hello" }), "user:Say hello");
});
