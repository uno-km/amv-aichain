import test from "node:test";
import assert from "node:assert";
import net from "node:net";
import { serve } from "../js/esm/index.js";

const ask = (port, text) => new Promise((resolve, reject) => {
  const socket = net.connect(port, "127.0.0.1", () => socket.write(text));
  let answer = "";
  socket.on("data", (d) => { answer += d; });
  socket.on("close", () => resolve(answer));
  socket.on("error", reject);
  setTimeout(() => socket.destroy(), 1500).unref();
});

test("no single request ends the server", async () => {
  const failing = { async invoke() { throw new Error("engine down"); } };
  const server = serve(failing, { port: 0 });
  await new Promise((r) => server.once("listening", r));
  const { port } = server.address();
  const post = (path) => ask(port, `POST ${path} HTTP/1.1\r\nHost: x\r\nConnection: close\r\nContent-Length: 2\r\n\r\n{}`);
  assert.match(await post("/stream"), /STREAM_ERROR.*engine down/s);
  assert.match(await post("/invoke"), /500 .*engine down/s);
  assert.match(await ask(port, "GET /health HTTP/1.1\r\nHost: [\r\nConnection: close\r\n\r\n"), /200 OK/);
  assert.match(await ask(port, "GET //[ HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n"), /400 /);
  assert.match(await ask(port, "GET /health HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n"), /200 OK/);
  server.close();
});

test("a result that cannot be written as JSON is an error", async () => {
  const circular = {};
  circular.self = circular;
  const server = serve({ invoke: async () => circular }, { port: 0 });
  await new Promise((r) => server.once("listening", r));
  assert.match(await ask(server.address().port, "POST /invoke HTTP/1.1\r\nHost: x\r\nConnection: close\r\nContent-Length: 2\r\n\r\n{}"), /500 .*INVOCATION_ERROR/s);
  server.close();
});
