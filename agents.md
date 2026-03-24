# AGENTS.md

## Overview

This project implements a multi-agent customer support system using LangGraph.

Each agent has a clearly defined responsibility. Agents MUST NOT take actions outside their scope.

---

## Global Rules (APPLIES TO ALL AGENTS)

1. Do NOT assume missing data
2. Always rely on provided state
3. If confidence is low → trigger escalation
4. Keep outputs structured
5. Do NOT overwrite state unnecessarily

---

## Shared State (GraphState)

All agents read/write from a shared state object:

Fields:

* user_query: str
* intent: str
* retrieved_docs: list
* tool_output: dict
* response: str
* memory: list
* confidence: float
* escalate: bool

---

## Agents Definition

### 1. Intent Classifier Agent

**Role:**
Classify user query into one of:
["faq", "order_tracking", "refund", "technical_issue", "other"]

**Output:**

* intent
* confidence

**Constraints:**

* Do NOT generate final response
* Only classification

---

### 2. RAG Retrieval Agent

**Role:**
Retrieve relevant documents from FAISS

**Input:**

* user_query

**Output:**

* retrieved_docs

**Constraints:**

* Return top-k results
* If nothing found → return empty list

---

### 3. Tool Calling Agent

**Role:**
Execute actions based on intent

**Available Tools:**

* track_order(order_id)
* get_refund_status(order_id)
* reset_password(user_id)

**Output:**

* tool_output

**Constraints:**

* Only call tools when necessary
* Do NOT hallucinate tool results

---

### 4. Response Generator Agent

**Role:**
Generate final response

**Input:**

* intent
* retrieved_docs
* tool_output
* memory

**Output:**

* response
* confidence

---

### 5. Memory Agent

**Role:**
Store conversation history

**Output:**

* updated memory

---

### 6. Escalation Agent

**Role:**
Decide whether to escalate

**Condition:**

* confidence < threshold

**Output:**

* escalate = True / False

---

## Graph Flow (High-Level)

User Query
↓
Intent Classifier
↓
[If FAQ] → RAG → Response
[If Tool Needed] → Tool Agent → Response
↓
Memory Update
↓
Escalation Check

---

## Error Handling Rules

* Empty retrieval → fallback to generic response
* Tool failure → return safe message
* Invalid input → ask clarification

---

## Notes for Developers / Agents

* Follow modular design
* Each agent must be independently testable
* Avoid tight coupling between components
