/**
 * Copyright (c) 2026 Uno Kim / AMEVA Foundation. All rights reserved.
 * SPDX-License-Identifier: Apache-2.0 OR Commercial-License
 */
/**
 * ==============================================================================
 * amv-aichain Serve Engine: 1-Line REST & SSE Serving (TypeScript ESM)
 * ==============================================================================
 */
import * as http from "node:http";
import * as crypto from "node:crypto";
import { URL } from "node:url";
export async function readJsonBody(req, maxBodyBytes) {
    return new Promise((resolve, reject) => {
        const chunks = [];
        let size = 0;
        let rejected = false;
        req.on("data", (chunk) => {
            if (rejected)
                return;
            size += chunk.length;
            if (size > maxBodyBytes) {
                rejected = true;
                const err = new Error(`Payload too large (limit ${maxBodyBytes} bytes).`);
                err.statusCode = 413;
                req.pause();
                reject(err);
                return;
            }
            chunks.push(chunk);
        });
        req.on("end", () => {
            if (rejected)
                return;
            try {
                const raw = Buffer.concat(chunks).toString("utf8");
                resolve(raw ? JSON.parse(raw) : {});
            }
            catch {
                const err = new Error("INVALID_JSON: Body is not valid JSON.");
                err.statusCode = 400;
                reject(err);
            }
        });
        req.on("error", (err) => {
            if (!rejected)
                reject(err);
        });
    });
}
function safeCompare(a, b) {
    if (typeof a !== "string" || typeof b !== "string")
        return false;
    const bufA = Buffer.from(a);
    const bufB = Buffer.from(b);
    if (bufA.length !== bufB.length)
        return false;
    return crypto.timingSafeEqual(bufA, bufB);
}
export function serve(runnable, options = {}) {
    const host = options.host ?? "127.0.0.1";
    const port = options.port ?? 8080;
    const prefix = (options.endpointPrefix ?? "").replace(/\/+$/, "");
    const apiKey = options.apiKey;
    const maxBodyBytes = options.maxBodyBytes ?? 2 * 1024 * 1024;
    const allowedOrigins = options.corsOrigins;
    const handle = async (req, res) => {
        const origin = req.headers["origin"] || "";
        // Strict structural loopback CORS
        if (allowedOrigins) {
            if (allowedOrigins.includes("*")) {
                res.setHeader("Access-Control-Allow-Origin", "*");
            }
            else if (origin && allowedOrigins.includes(origin)) {
                res.setHeader("Access-Control-Allow-Origin", origin);
                res.setHeader("Vary", "Origin");
            }
        }
        else {
            if (origin) {
                try {
                    const parsedUrl = new URL(origin);
                    if ((parsedUrl.protocol === "http:" || parsedUrl.protocol === "https:") &&
                        !parsedUrl.username && !parsedUrl.password &&
                        (parsedUrl.pathname === "" || parsedUrl.pathname === "/") &&
                        !parsedUrl.search && !parsedUrl.hash &&
                        ["localhost", "127.0.0.1", "::1"].includes(parsedUrl.hostname)) {
                        res.setHeader("Access-Control-Allow-Origin", origin);
                        res.setHeader("Vary", "Origin");
                    }
                }
                catch {
                    // Invalid URL rejected
                }
            }
        }
        res.setHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
        res.setHeader("Access-Control-Allow-Headers", "Content-Type, Authorization");
        if (req.method === "OPTIONS") {
            res.writeHead(200);
            res.end();
            return;
        }
        // Healthcheck endpoint
        let parsedPath;
        try {
          parsedPath = new URL(req.url || "/", "http://localhost").pathname;
        } catch {
          res.writeHead(400, { "Content-Type": "application/json" });
          res.end(JSON.stringify({ error: "INVALID_URL", message: "The request path is not a valid URL." }));
          return;
        }
        if (parsedPath === `${prefix}/health` && req.method === "GET") {
            res.writeHead(200, { "Content-Type": "application/json" });
            res.end(JSON.stringify({
                status: "ok",
                service: "amv-aichain",
                protocolVersion: "1.0",
                model: { id: "default" }
            }));
            return;
        }
        // Models endpoint
        if (parsedPath === `${prefix}/v1/models` && req.method === "GET") {
            res.writeHead(200, { "Content-Type": "application/json" });
            res.end(JSON.stringify({
                object: "list",
                data: [{ id: "default", object: "model", owned_by: "amv-aichain" }]
            }));
            return;
        }
        // Authentication Guard
        if (apiKey) {
            const authHeader = req.headers["authorization"] || "";
            const expectedBearer = `Bearer ${apiKey}`;
            if (!safeCompare(authHeader, expectedBearer)) {
                res.writeHead(401, { "Content-Type": "application/json" });
                res.end(JSON.stringify({ error: "UNAUTHORIZED", message: "Missing or invalid Authorization header." }));
                return;
            }
        }
        // Inference invocation endpoint
        if (parsedPath === `${prefix}/invoke` && req.method === "POST") {
            try {
                const body = await readJsonBody(req, maxBodyBytes);
                const input = body.input !== undefined ? body.input : body;
                const result = typeof runnable.invoke === "function" ? await runnable.invoke(input) : await runnable(input);
                const answer = JSON.stringify({ output: result }); // before the status: it can fail
                res.writeHead(200, { "Content-Type": "application/json" });
                res.end(answer);
            }
            catch (err) {
                const status = err.statusCode || 500;
                res.writeHead(status, { "Content-Type": "application/json" });
                res.end(JSON.stringify({ error: "INVOCATION_ERROR", message: err.message }));
            }
            return;
        }
        // Streaming SSE endpoint
        if (parsedPath === `${prefix}/stream` && req.method === "POST") {
            try {
                const body = await readJsonBody(req, maxBodyBytes);
                const input = body.input !== undefined ? body.input : body;
                res.writeHead(200, {
                    "Content-Type": "text/event-stream",
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive"
                });
                if (typeof runnable.stream === "function") {
                    for await (const chunk of runnable.stream(input)) {
                        res.write(`data: ${JSON.stringify(chunk)}\n\n`);
                    }
                }
                else {
                    const result = typeof runnable.invoke === "function" ? await runnable.invoke(input) : await runnable(input);
                    res.write(`data: ${JSON.stringify({ content: result })}\n\n`);
                }
                res.write("data: [DONE]\n\n");
                res.end();
            }
            catch (err) {
                if (res.headersSent) { // the answer has begun: the error is its last event
                  res.end(`data: ${JSON.stringify({ error: "STREAM_ERROR", message: err.message })}\n\n`);
                  return;
                }
                const status = err.statusCode || 500;
                res.writeHead(status, { "Content-Type": "application/json" });
                res.end(JSON.stringify({ error: "STREAM_ERROR", message: err.message }));
            }
            return;
        }
        res.writeHead(404, { "Content-Type": "application/json" });
        res.end(JSON.stringify({ error: "NOT_FOUND", message: `Endpoint ${req.url} not found.` }));
    };
    // A rejected handler would end the whole program that calls serve().
    const server = http.createServer((req, res) => {
      handle(req, res).catch((err) => {
        console.error(`[amv-aichain] Request failed: ${err?.message ?? err}`);
        if (!res.headersSent) res.writeHead(500, { "Content-Type": "application/json" });
        res.end();
      });
    });
    server.listen(port, host, () => {
        console.log(`[*] amv-aichain serving agent on http://${host}:${port}${prefix}`);
    });
    return server;
}
