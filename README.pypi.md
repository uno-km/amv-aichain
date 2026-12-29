# AMV-AIChain (Python)

[![PyPI](https://img.shields.io/pypi/v/amv-aichain.svg?style=flat-square&color=0369a1)](https://pypi.org/project/amv-aichain/)
[![Python](https://img.shields.io/pypi/pyversions/amv-aichain.svg?style=flat-square)](https://pypi.org/project/amv-aichain/)
[![License](https://img.shields.io/badge/License-Apache_2.0-004499.svg?style=flat-square)](https://github.com/uno-km/amv-aichain)

> Why LangChain on Termux? Bloat & Crash vs 94KB Zero-Dep LCEL & Hardware Native Agents

## Installation

```bash
pip install amv-aichain
amv-aichain install llamacpp    # engine (llama-server)
amv-aichain run qwen-2.5-0.5b   # downloads 491 MB, starts the server on port 8080 and opens a chat
```
While that chat is open, the server answers programs such as this one:

## Quickstart

```python
from amv_aichain import PromptTemplate, OpenAICompatibleChat, StringOutputParser, get_battery_status

# 1. Read physical smartphone hardware telemetry
battery = get_battery_status()

# 2. Build LCEL Chain connected to local llama-server (port 8080)
prompt = PromptTemplate.from_template("Phone Telemetry: {status}. Diagnose in 1 sentence:")
llm = OpenAICompatibleChat(base_url="http://127.0.0.1:8080/v1", model="llama3", temperature=0.3)
chain = prompt | llm | StringOutputParser()

# 3. Execute with 0 external dependencies
report = chain.invoke({"status": battery})
print("AI Diagnostic:", report)
```

## Description
AMV-AIChain provides 100% pure standard-library LCEL pipe chaining (prompt | llm | parser), autonomous StateGraph agents, on-device SQLite vector RAG, and first-class Android smartphone hardware actuation (battery, temperature, haptics, GPS) in a tiny 94KB footprint.

## Documentation
- [Official Documentation & API Reference](https://ameva.pro/lib/aichain/)
- [GitHub Repository](https://github.com/uno-km/amv-aichain)

## License
Apache-2.0 License. Copyright (c) 2026 Eunho Kim (@uno-km).
