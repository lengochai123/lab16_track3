import os
import time
import json
from openai import OpenAI
from .schemas import QAExample, JudgeResult, ReflectionEntry
from .prompts import ACTOR_SYSTEM, EVALUATOR_SYSTEM, REFLECTOR_SYSTEM

FAILURE_MODE_BY_QID = {"hp2": "incomplete_multi_hop", "hp4": "wrong_final_answer", "hp6": "entity_drift", "hp8": "entity_drift"}

client = OpenAI()

MODEL_NAME = "gpt-3.5-turbo"

def _call_llm(messages: list[dict], response_format: dict | None = None) -> tuple[str, int, int]:
    start_time = time.perf_counter()
    kwargs = {
        "model": MODEL_NAME,
        "messages": messages,
        "temperature": 0.0
    }
    if response_format:
        kwargs["response_format"] = response_format

    try:
        response = client.chat.completions.create(**kwargs)
        latency_ms = int((time.perf_counter() - start_time) * 1000)
        content = response.choices[0].message.content or ""
        tokens = response.usage.total_tokens if response.usage else 0
        return content, tokens, latency_ms
    except Exception as e:
        latency_ms = int((time.perf_counter() - start_time) * 1000)
        print(f"Error calling LLM: {e}")
        return "", 0, latency_ms

def actor_answer(example: QAExample, attempt_id: int, agent_type: str, reflection_memory: list[str]) -> tuple[str, int, int]:
    context_str = "\n".join([f"[{c.title}] {c.text}" for c in example.context])
    user_prompt = f"Context:\n{context_str}\n\nQuestion: {example.question}\n"
    if reflection_memory:
        user_prompt += "\nPrevious feedback to consider:\n" + "\n".join(reflection_memory)
    
    messages = [
        {"role": "system", "content": ACTOR_SYSTEM},
        {"role": "user", "content": user_prompt}
    ]
    return _call_llm(messages)

def evaluator(example: QAExample, answer: str) -> tuple[JudgeResult, int, int]:
    context_str = "\n".join([f"[{c.title}] {c.text}" for c in example.context])
    user_prompt = f"Context:\n{context_str}\n\nQuestion: {example.question}\nGold Answer: {example.gold_answer}\nPredicted Answer: {answer}"
    
    messages = [
        {"role": "system", "content": EVALUATOR_SYSTEM},
        {"role": "user", "content": user_prompt}
    ]
    content, tokens, latency = _call_llm(messages, response_format={"type": "json_object"})
    try:
        data = json.loads(content)
        result = JudgeResult(score=data.get("score", 0), reason=data.get("reason", "Failed to parse JSON"))
    except Exception as e:
        result = JudgeResult(score=0, reason=f"Failed to parse Evaluator JSON: {str(e)}. Raw output: {content}")
    return result, tokens, latency

def reflector(example: QAExample, attempt_id: int, answer: str, judge: JudgeResult) -> tuple[ReflectionEntry, int, int]:
    context_str = "\n".join([f"[{c.title}] {c.text}" for c in example.context])
    user_prompt = f"Context:\n{context_str}\n\nQuestion: {example.question}\nFailed Answer: {answer}\nFailure Reason: {judge.reason}"
    
    messages = [
        {"role": "system", "content": REFLECTOR_SYSTEM},
        {"role": "user", "content": user_prompt}
    ]
    content, tokens, latency = _call_llm(messages)
    
    lesson = ""
    strategy = ""
    for line in content.split("\n"):
        if line.lower().startswith("lesson:"):
            lesson = line[len("lesson:"):].strip()
        elif line.lower().startswith("strategy:"):
            strategy = line[len("strategy:"):].strip()
            
    if not lesson and not strategy:
        lesson = "Failed to extract lesson."
        strategy = content.strip()
        
    entry = ReflectionEntry(attempt_id=attempt_id, lesson=lesson, strategy=strategy)
    return entry, tokens, latency
