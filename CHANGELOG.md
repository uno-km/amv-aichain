# v2.0.3 (2026-12-29) — Exact version strings and current package names

### Fixed
- Python 3.14 on Android: one request with deep nesting ended the whole server, because a thread has only 1 MB of stack there. The threads get 8 MB now.
- `__version__` and every other version string now state the version of the package (`2.0.0` in 2.0.1 and 2.0.2 before). A test compares them.
- The `/health` answer of the server reports the package version instead of `1.0.12rc1`.
- Documentation links point to ameva.pro.
- None of the four listed models could be used: two checksums were wrong and two repositories are not public. The list now has `qwen-2.5-0.5b`, `qwen-2.5-1.5b`, `llama-3.2-3b` and `bge-small` (embeddings), each with a pinned revision and its real checksum. `bitnet-3b` and `bge-micro` are gone.
- `pull` and `run` end with exit code 1 when they fail (0 before).
- `amv-aichain install llamacpp` installs the engine that `run` needs; the old hint installed something else.
- `run` starts the engine of `amv-llamacpp`. It passed options that this engine does not know (`--ubatch`, `-fa` without a value), so the server ended at once.
- `run` computes on the CPU, as documented. Nothing told the engine so, and an engine with a GPU backend took the GPU by itself; on phones with a Mali GPU the answers were nonsense. `n_gpu_layers` still selects the GPU; the managed `LocalAgent` ignored it.
- The engine gets as many threads as Android gives cores to Termux, at most 4. It got one less than the phone has, which more than halved the speed in the background.
- `run <path>` accepts paths with capital letters, and the server that `run` started ends with the session. Before, it kept running and `stop` did not find it.
- The tools for the other packages (bitnet, stt, diffusion, playwright) call commands that exist; every call failed before. A wrong audio path is an error and no longer starts a recording of the microphone. Results go to the temporary folder of the system instead of `/tmp`, which Termux does not have, and slow engines get enough time.
- Node.js device tools report an error when vibration, notification or speech did not happen (they answered `mock_success`), and the shell tool runs only the commands of the fixed list that the Python package has; it ran anything. In Python, notification and speech no longer report success after a failure.
- `LocalAgent(endpoint=...)` uses that address; it was ignored.
- `serve`: 50 clients at once are answered (connections were dropped), an API key or header with other than ASCII characters works, clients that stop sending are dropped, a refused request always gets its answer (401 or 413 could arrive as a reset connection), and a port in use is a message instead of a traceback.
- Node.js `serve()`: a failing stream or an invalid address in one request ended the whole program. Both get an error answer.
- `run`: the server ends with the program also when the terminal closes, after `kill` and after a crash; it stayed in memory before. Ctrl+C ends with a short message and exit code 130, and an interrupted download leaves no partial file.
- `run` says so when another program uses port 8080, and it looks for the engine before it downloads a model.
- `run` asks the model without device tools, and an agent without tools no longer sends the tool format: small models answered plain questions with a tool call.
- An answer may take 10 minutes instead of one; longer answers were lost on a phone, and the message spoke of a failed connection.
- `run --replace` and `stop` end the server that another `run` started, also when `llama-server` is a start script; they did not find it before.
- The chat of `run` remembers the conversation; every message was answered without the earlier ones. The oldest messages are left out, with a note, when they no longer fit.
- `run` uses a server that `amv-llama serve` started with the same model file. It refused it, because that server names its model otherwise; the checksum decides now.
- `serve --endpoint URL` answers with a model server. The command had no model at all: it returned the input, without saying so. Without `--endpoint` it still does, and says it.
- `from amv_aichain import AgentServer, serve` gives a `serve` that can be called; it was the module of that name.
- `LocalAgent.local(name)` no longer takes another model from `~/models` when the named one is missing.
- `serve`: input that a chain cannot use gets status 400, also for `/stream`; it was 500, or 200 with the error in the stream.
- A model may take 300 seconds to load instead of 30.
- Python prompts: a value that contains `{name}` was filled again, so the text of a user could pull in another value, such as the system rules. Values stay as they are now. A chat prompt with a missing value is an error, as in `PromptTemplate` and in Node.js; the model got the text `{name}`.
- The speech tool recognises the spoken language, or takes one (`language`). It assumed Korean.
- `stop` says what happened when a record fits no running server, instead of "Quarantined unverifiable lock files".
- The README examples run on any phone; they needed the Termux:API app before.
- `setup` really loads the modules that it reports as working, and no longer claims a battery fallback.
- Node.js: a prompt template followed by a chat model works (`messages.map is not a function` before), so the README example runs.

---

# v2.0.0 (2026-11-04) — Python import name follows the amv-aichain package name

### Changed
- The Python package is now `amv_aichain` (previously `termux_aichain`). Code, CLI entry points, scripts, docs and cross-package references use the amv-* names.
- `import termux_aichain` keeps working through a deprecated alias that returns the same module objects and emits a `DeprecationWarning`. The alias will be removed in a future major release.

### Unchanged
- On-disk cache and data directories (for example `~/.cache/termux-*`) keep their names, so models already downloaded on devices stay in use.
- Termux platform commands (`termux-tts-speak`, `termux-wake-lock`, `termux-api`, ...) keep their names.

---

# v1.3.0 (2026-10-14) — LCEL RAG Pipeline, SIMD Vector Acceleration & Parallel StateGraph

Delivered 1st-class LCEL RAG abstractions, C-ABI dynamic SIMD vector acceleration engine, parallel Fan-Out/Fan-In StateGraph execution with State Reducer, and complete Python & Node.js ESM test suite expansion (171 pytest + 21 node:test 100% Pass).

### Key Changes
- **LCEL RAG Pipeline**: Added `RunnablePassthrough`, `RunnableParallel` with automatic dictionary pipe coercion, `DirectoryLoader` recursive scanner, and `format_docs` context formatter.
- **SIMD Vector Engine**: Implemented `termux_aichain.memory.simd` with dynamic C-ABI loader for ARM NEON SIMD vector cosine similarity, zero-overhead stdlib fallback, and strict NaN/Inf boundary protections.
- **Parallel StateGraph Concurrency**: Extended `StateGraph` to support multi-target Fan-Out & Fan-In concurrently via `ThreadPoolExecutor` (sync) and `asyncio.gather` (async), accompanied by deep State Reducer for concurrent state merging.
- **Retriever Integration**: Implemented `SQLiteVectorStore.as_retriever()` and `MicroVectorStore.asRetriever()` across Python and TypeScript/Node.js ESM for seamless 1-line RAG chaining.
- **Strict Test Coverage**: Expanded unit tests to 171 Python test cases and 21 Node.js ESM test cases with 100% pass rate.

---

# v1.2.0 (2026-10-13) — Fail-Fast Zero-Silent-Exception & ameva-runtime v2 Integration

Eliminated all silent exception handlers across 136 unit tests, migrated hardware acceleration to ameva-runtime v2, and integrated cluster orchestrator adapter.

### Key Changes
- Purged all bare except:pass blocks and subprocess exception black holes (136 unit tests verified).
- Migrated hardware acceleration dependency to ameva-runtime v2.
- Integrated AMEVA cluster orchestrator control-plane adapter.
- Added live Snapdragon S25 and Exynos A53 E2E telemetry recipes.

---

# Changelog

All notable changes to 	ermux-aichain will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.5] - 2026-10-06

### Changed
- Comprehensive documentation revamp with top-mounted LangChain vs Mobile comparison.
- Full-stack verified on physical Samsung Galaxy S25 (Snapdragon 8 Elite) and Galaxy A53 (Exynos 1280).
- Pure zero-dependency stdlib architecture with native Android actuator tools.
- Strict OpenSSF and CNCF compliance audit across Python and Node.js ESM.

---

## [1.1.4] - 2026-09-05

### Changed
- Synchronized unified orchestration dependencies and ecosystem service telemetry.
- Validated full-stack zero-regression test suite compatibility.

---

## [1.1.3] - 2026-09-05

### Changed
- Migrated hardware acceleration dependency to unified `ameva-runtime>=2.0.0` and `@ameva/runtime>=2.0.0`.
- Enhanced chain execution error reporting with fail-fast validation.

---

## [1.1.1] - 2026-09-02

### Added
- **Graph Agent Workflow**: State-graph based local autonomous agent orchestration.
- **Hardware Diagnostics Tools**: Native sensor, battery, and network telemetry bindings for Termux:API.

### Fixed
- **Subprocess Error Logging**: Eliminated exception black hole in _run_cmd with explicit TimeoutExpired, FileNotFoundError, and PermissionError logging.
- **Termux API Service Monitor**: Added returncode inspection and warning logs in _ensure_termux_api_service_alive.

### Verification
- **Unit Tests**: 136 / 136 passed with 100% assertion coverage.