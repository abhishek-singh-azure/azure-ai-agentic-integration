# Azure AI & Agentic Enterprise Integration
This repository demonstrates how to safely combine **AI Agents** with **Azure Integration Services** for production workloads—focusing on **Autonomous Failure Triage**, **AI Gateway Governance**, and **Deterministic Safety Guardrails**.
## Use Case: Autonomous Service Bus Dead-Letter Queue (DLQ) Triage Agent
An **Azure Logic Apps Standard Autonomous Agent** consumes DLQ alerts, routes model requests through an **Azure APIM AI Gateway**, runs deterministic Python PII redaction and replay-limit guardrails, and decides whether to auto-replay transient outages or escalate payload errors with a structured Root Cause Analysis (RCA).
```mermaid
flowchart LR
   DLQ[("Service Bus<br/>Dead-Letter Queue")] --> LA["Logic App Standard<br/>Autonomous Agent Loop"]
   LA -- Model Requests --> APIM["Azure APIM<br/>AI Gateway<br/>Token Limits & Auth"]
   APIM -- Managed Identity --> FOUNDRY["Microsoft Foundry /<br/>Azure OpenAI"]
   subgraph Tools["Agent Tools (Connectors, Functions & MCP)"]
       T1["Python Guardrail Function<br/>PII Redaction & Replay Cap"]
       T2["App Insights KQL<br/>Diagnostics Tool"]
       T3["Service Bus Replay /<br/>ITSM Escalation Tool"]
   end
   LA <--> Tools
   APIM -. Traces & Token Metrics .-> AI["Application Insights"]
   LA -. Agent Run History .-> AI
```
## Repository Contents
| Folder / File | Purpose |
| :--- | :--- |
| `apim-policies/ai-gateway-policy.xml` | APIM AI Gateway policy enforcing Managed Identity auth, token-per-minute (TPM) limits, and correlation ID tracing. |
| `agents/dlq-triage-agent/agent-spec.md` | System prompt, bounded autonomy guardrails, and tool definitions for a Logic Apps Autonomous Agent Loop. |
| `src/python_agent_function/triage_helper.py` | Deterministic Python guardrail tool for PII redaction and strict replay-count enforcement. |
| `tests/test_triage_helper.py` | Automated `pytest` unit test suite verifying PII sanitization and escalation rules. |
| `.github/workflows/ci.yml` | GitHub Actions workflow executing unit tests automatically on every push and pull request. |
## Safety & Production Guardrails
* **Bounded Autonomy:** The agent can automatically replay known transient HTTP `429`/`503` errors up to 1 time, and escalates `400`/`422` schema or repeated failures for human review.
* **No Direct LLM Access:** Model calls route through Azure API Management to enforce quotas, passwordless Managed Identity authentication, and unified observability.
