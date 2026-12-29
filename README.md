# AMV-AIChain

> **마이그레이션 안내**: 이 패키지는 `termux-aichain`에서 `amv-aichain`로 이름이 바뀌었습니다. 기존 `termux-aichain` 배포본(PyPI/npm)은 호환을 위해 당분간 유지되나 deprecated 상태이며 더 이상 갱신되지 않습니다. `pip install amv-aichain` / `npm install amv-aichain`로 전환하십시오.
>
> Android **Termux 환경** 또는 **안드로이드 Linux 커널(루팅 없이 Linux 환경이 구동되는 모든 디바이스)** 에서 동작합니다 — Termux 전용이 아닙니다.

[![PyPI](https://img.shields.io/pypi/v/amv-aichain.svg?style=flat-square&color=0369a1)](https://pypi.org/project/amv-aichain/)
[![Python](https://img.shields.io/pypi/pyversions/amv-aichain.svg?style=flat-square)](https://pypi.org/project/amv-aichain/)
[![npm](https://img.shields.io/npm/v/amv-aichain.svg?style=flat-square&color=b91c1c)](https://www.npmjs.com/package/amv-aichain)
[![npm downloads](https://img.shields.io/npm/dm/amv-aichain.svg?style=flat-square&color=b91c1c)](https://www.npmjs.com/package/amv-aichain)
[![License](https://img.shields.io/badge/License-Apache_2.0-004499.svg?style=flat-square)](https://github.com/uno-km/amv-aichain)

> **왜 터먹스에선 랭체인 대신 AIChain인가? 수백MB 의존성 폭탄 vs 94KB 제로-의존성 LCEL 및 하드웨어 액추에이션**  
> *Why LangChain on Termux? Bloat & Crash vs 94KB Zero-Dep LCEL & Hardware Native Agents*

---

## Architecture & Overview

외부 의존성 0개(Zero-Dependency)의 순수 표준 라이브러리 기반으로 LangChain 호환 LCEL 파이프 체이닝(prompt | llm | parser), StateGraph 자율 에이전트, 온디바이스 SQLite 코사인 벡터 검색, 스마트폰 하드웨어 직접 제어(배터리, 온도, 진동, GPS)를 약 100KB 크기의 패키지로 제공합니다.

AMV-AIChain provides LCEL pipe chaining with the standard library only (prompt | llm | parser), autonomous StateGraph agents, on-device SQLite vector RAG, and first-class Android smartphone hardware actuation (battery, temperature, haptics, GPS) in a package of about 100 KB.

---

## Installation & Quickstart

### Python (PyPI)
```bash
pip install amv-aichain
amv-aichain install llamacpp    # engine (llama-server)
amv-aichain run qwen-2.5-0.5b   # downloads 491 MB, starts the server on port 8080 and opens a chat
```
While that chat is open, the server answers programs such as this one:
```python
from amv_aichain import PromptTemplate, OpenAICompatibleChat, StringOutputParser

# 1. A chain that asks the local llama-server (port 8080)
prompt = PromptTemplate.from_template("Explain {topic} in one sentence:")
llm = OpenAICompatibleChat(base_url="http://127.0.0.1:8080/v1", model="llama3", temperature=0.3)
chain = prompt | llm | StringOutputParser()

# 2. Ask
answer = chain.invoke({"topic": "a neural network"})
print(answer)
```

A web page and an API in front of a model server (`amv-llama serve`, or any OpenAI-compatible one):
```bash
amv-aichain serve --endpoint http://127.0.0.1:8080 --port 8090
```

### Node.js / TypeScript (npm)
```bash
npm install amv-aichain
```
```typescript
import { PromptTemplate, OpenAICompatibleChat, StringOutputParser } from 'amv-aichain';

// 1. A chain that asks the local llama-server (port 8080)
const prompt = PromptTemplate.fromTemplate('Explain {topic} in one sentence:');
const llm = new OpenAICompatibleChat({ baseUrl: 'http://127.0.0.1:8080/v1', model: 'llama3', temperature: 0.3 });
const chain = prompt.pipe(llm).pipe(new StringOutputParser());

// 2. Ask
const answer = await chain.invoke({ topic: 'a neural network' });
console.log(answer);
```

---

## Official Documentation & Benchmarks
- [Official Architecture & API Reference](https://ameva.pro/lib/aichain/)
- [Ecosystem Metrics & Registry Stats](https://ameva.pro/foundation/metrics)
- [AMEVA Open-Source Foundation Portal](https://ameva.pro/foundation/index.html)

---

## License
Licensed under the Apache-2.0 License. Copyright (c) 2026 Eunho Kim ([@uno-km](https://github.com/uno-km)).
