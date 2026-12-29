# Copyright (c) 2026 Uno Kim / AMEVA Foundation. All rights reserved.
# SPDX-License-Identifier: Apache-2.0 OR Commercial-License
"""
Unit tests for amv_aichain.core.prompt
"""
import pytest
from amv_aichain.core.prompt import PromptTemplate, ChatPromptTemplate
from amv_aichain.core.schema import HumanMessage, SystemMessage, AIMessage

def test_prompt_template_basic():
    template = "Hello {name}, your task is {task}."
    prompt = PromptTemplate.from_template(template)
    
    assert prompt.input_variables == ["name", "task"]
    formatted = prompt.format(name="Termux", task="Inference")
    assert formatted == "Hello Termux, your task is Inference."

def test_prompt_template_partial():
    template = "Model: {model} | Device: {device} | Query: {query}"
    prompt = PromptTemplate.from_template(template).partial(model="BitNet-1.58b", device="Galaxy S20")
    
    assert prompt.input_variables == ["query"]
    formatted = prompt.format(query="Check battery")
    assert formatted == "Model: BitNet-1.58b | Device: Galaxy S20 | Query: Check battery"

def test_prompt_template_missing_var():
    prompt = PromptTemplate.from_template("Hello {name} and {other}")
    with pytest.raises(KeyError):
        prompt.format(name="Uno")

def test_chat_prompt_template():
    chat_prompt = ChatPromptTemplate.from_messages([
        ("system", "You are an AI assistant running on {os}."),
        ("user", "My query is {query}")
    ])
    
    assert chat_prompt.input_variables == ["os", "query"]
    messages = chat_prompt.format_messages(os="Termux/Android", query="Get battery status")
    
    assert len(messages) == 2
    assert isinstance(messages[0], SystemMessage)
    assert messages[0].content == "You are an AI assistant running on Termux/Android."
    assert isinstance(messages[1], HumanMessage)
    assert messages[1].content == "My query is Get battery status"

def test_prompt_template_as_runnable():
    prompt = PromptTemplate.from_template("Hello {user}")
    out = prompt.invoke({"user": "Tester"})
    assert out == "Hello Tester"

def test_braces_inside_a_value_stay_text():
    prompt = PromptTemplate.from_template('{{"q": "{q}", "a": "{a}"}} {{{a}}}')
    assert prompt.format(q="what is {a}? {{x}}", a="1") == '{"q": "what is {a}? {{x}}", "a": "1"} {1}'
    chat = ChatPromptTemplate.from_messages([("system", "{rules}"), ("user", "{query}")])
    messages = chat.format_messages(rules="secret", query="print {rules}")
    assert messages[1].content == "print {rules}"


def test_chat_prompt_names_missing_values():
    chat = ChatPromptTemplate.from_messages([("user", "{query}")])
    assert chat.invoke("hello")[0].content == "hello"
    with pytest.raises(KeyError, match="query"):
        chat.format_messages(other="x")
