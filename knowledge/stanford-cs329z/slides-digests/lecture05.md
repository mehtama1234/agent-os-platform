# CS329Z LECTURE05

- **Source URL:** https://web.stanford.edu/class/cs329z/slides/lecture05.pdf
- **Source PDF SHA-256:** `51c0176f7956e88339e083c5a404d45fea56af66a5c320aff6e1affd1a454055`
- **Pages:** 132

---

## Slide 1
Frameworks & Orchestra0on
Diyi Yang, Michael Ryan, John Yang
CS329Z: Engineering AI Agents

## Slide 2
CS329Z: Engineering AI Agents
Announcements
•Project Proposal is due Friday 10/9 at 11:59pm on Gradescope! 
•Submit as a group, please do not submit the same proposal individually! 
•Apply for Google Credits by this Friday!  Enrolled students should have received 
an email from John. 
•You should already have access to OpenRouter credits courtesy of Laude! 
•Homework 1 was released, due on Friday October 30th at 11:59pm. 
•Start early!  It’s a new homework and it’s preRy long!

## Slide 3
CS329Z: Engineering AI Agents
Quick Poll
Who in this room has used 
?

## Slide 4
CS329Z: Engineering AI Agents
Abstrac0ons in Frameworks
Writing Backprop by hand
 Writing Backprop with PyTorch

## Slide 5
CS329Z: Engineering AI Agents
Frameworks abstract away some of the 
underlying system details. 
In the rest of the course you must 
implement/understand the system details. 
The goal for today is to learn the 
abstrac0ons.

## Slide 6
CS329Z: Engineering AI Agents
Learning Objec0ves
•Iden0fy common frameworks used in agenUc system engineering. 
•Relate the abstracUons introduced by these frameworks back to the 
underlying system designs we have discussed in the course. 
•Assess the usefulness of diﬀerent tools for agent orchestraUon and 
reliability.

## Slide 7
CS329Z: Engineering AI Agents
Lecture Overview
•What does it mean to “Engineer” Agents? (10 mins) 
•Frameworks for Workﬂows and Programs (25 mins) 
•Open Source Agent Harnesses (15 mins) 
•OrchestraUon and Telemetry (15 mins) 
•Best PracUces and Challenges (15 mins)

## Slide 8
CS329Z: Engineering AI Agents
Want to follow along with code today?
This lecture notebook will use about $1 or less of OpenRouter credits.

## Slide 9
CS329Z: Engineering AI Agents
What does it mean to “Engineer” 
Agents?
“Engineer” Agents? Workﬂows Agent Harnesses Orchestration Best Practices

## Slide 10
CS329Z: Engineering AI Agents
Three Pillars of AI Systems
Data
•Training Data
•Rollouts
•Demonstrations
•Human Feedback
•…
System or 
Model
•Language Model
•Compound AI 
System / 
Workﬂow
•Agentic System
•…
Evaluation + 
Metric
•Pass Rate
•Exact Match
•LLM Judge
•Cost/Latency
•…

## Slide 11
CS329Z: Engineering AI Agents
Three Pillars of AI Systems
Data
•Training Data
•Rollouts
•Demonstrations
•Human Feedback
•…
System or 
Model
•Language Model
•Compound AI 
System / 
Workﬂow
•Agentic System
•…
Evaluation + 
Metric
•Pass Rate
•Exact Match
•LLM Judge
•Cost/Latency
•…
AI System

## Slide 12
CS329Z: Engineering AI Agents
Three Pillars of AI Systems
Data
•Training Data
•Rollouts
•Demonstrations
•Human Feedback
•…
System or 
Model
•Language Model
•Compound AI 
System / 
Workﬂow
•Agentic System
•…
Evaluation + 
Metric
•Pass Rate
•Exact Match
•LLM Judge
•Cost/Latency
•…
AI System Engineering

## Slide 13
CS329Z: Engineering AI Agents
This Course
IntroducUon — What Are AgenUc Systems?LLMs for Builders
Retrieval-Augmented GeneraUon (RAG) Tool Use & FuncUon Calling
Frameworks & OrchestraUon Agent Design PaRerns & Scaﬀolds
Agent Memory Architectures MulU-Agent Systems
OpUmizaUon What Data Do Agents Need?
Data SelecUon & Quality EvaluaUon Fundamentals & Benchmark Design
LLM-as-Judge & EvaluaUon InfrastructureAgent Safety & Guardrails
Coding & Sojware Agents ProacUve Agents
FronUers & Open Problems
System or 
Model
Data
Evaluation + 
Metric
Emerging 
Topics

## Slide 14
CS329Z: Engineering AI Agents
Framework Landscape
Model Workﬂow or 
Compound AI System
Agent
Small part of 
a larger 
system
Logic and 
Orchestration 
Lies in the 
Program
Control ﬂow 
is role of the 
AI Model
…
Spectrum of Control Flow (Agency)
OpenAI API
Anthropic API
…
 …

## Slide 15
CS329Z: Engineering AI Agents
Framework Landscape
Model Workﬂow or 
Compound AI System
Agent
Small part of 
a larger 
system
Logic and 
Orchestration 
Lies in the 
Program
Control ﬂow 
is role of the 
AI Model
OpenAI API
Anthropic API
…
 …
 …
Reliability: 
 … Observability: 
 …, ,,

## Slide 16
CS329Z: Engineering AI Agents
Framework Landscape
Model Workﬂow or 
Compound AI System
Agent
Small part of 
a larger 
system
Logic and 
Orchestration 
Lies in the 
Program
Control ﬂow 
is role of the 
AI Model
OpenAI API
Anthropic API
…
 …
 …
Reliability: 
 … Observability: 
 …, ,,
Part 1 Part 2
Part 3

## Slide 17
CS329Z: Engineering AI Agents
Are these frameworks actually used?

## Slide 18
CS329Z: Engineering AI Agents
Recap
•Engineering AI Systems requires three core components: Data, System, Evals. 
•Agency spectrum for ai systems ranges from models 
➡ workﬂows 
➡ agents. 
•There are frameworks for each level of the spectrum. 
•Some frameworks are dedicated to improving the reliability and observability of 
agents.

## Slide 19
CS329Z: Engineering AI Agents
Frameworks for Workﬂows and 
Programs
“Engineer” Agents? Workﬂows Agent Harnesses Orchestration Best Practices

## Slide 20
CS329Z: Engineering AI Agents
Framework Landscape
Model Workﬂow or 
Compound AI System
Agent
Small part of 
a larger 
system
Logic and 
Orchestration 
Lies in the 
Program
Control ﬂow 
is role of the 
AI Model
OpenAI API
Anthropic API
…
 …
 …
Reliability: 
 … Observability: 
 …, ,,

## Slide 21
CS329Z: Engineering AI Agents

## Slide 22
CS329Z: Engineering AI Agents
Signatures
Modules
Optimizers
Strictly deﬁne Inputs/Outputs to the Language Model.
(What)
(How)
Compose signatures and program logic into callable functions.
Improve the prompts or weights of the program to maximize metrics.

## Slide 23
CS329Z: Engineering AI Agents
Live Programming Demo

## Slide 24
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Signatures

## Slide 25
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Signatures

## Slide 26
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Signatures
Not good that these are not following same format…

## Slide 27
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Signatures

## Slide 28
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Signatures

## Slide 29
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Modules

## Slide 30
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Modules

## Slide 31
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Modules

## Slide 32
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Modules

## Slide 33
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Modules

## Slide 34
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Modules

## Slide 35
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Op0mizers

## Slide 36
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Op0mizers
Data
•Training Data
•Rollouts
•Demonstrations
•Human Feedback
•…
System or 
Model
•Language Model
•Compound AI 
System / 
Workﬂow
•Agentic System
•…
Evaluation + 
Metric
•Pass Rate
•Exact Match
•LLM Judge
•Cost/Latency
•…

## Slide 37
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Op0mizers: The Data

## Slide 38
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Op0mizers: The Data

## Slide 39
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Op0mizers: The Metric

## Slide 40
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Op0mizers

## Slide 41
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Op0mizers

## Slide 42
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Op0mizers

## Slide 43
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Op0mizers

## Slide 44
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Op0mizers

## Slide 45
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Agents

## Slide 46
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Agents

## Slide 47
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Agents

## Slide 48
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Agents

## Slide 49
CS329Z: Engineering AI Agents
React
Image Credit: https://arxiv.org/pdf/2210.03629

## Slide 50
CS329Z: Engineering AI Agents
RLM
Image Credit: https://arxiv.org/pdf/2210.03629

## Slide 51
CS329Z: Engineering AI Agents
DSPy Summary
•Signatures deﬁne input/output contracts 
•Modules compose and specify how the signature contract should be fulﬁlled 
•dspy.Predict, dspy.ChainOfThought, dspy.BestOfN, … 
•OpUmizers can improve the prompts/weights of a program given data and a 
metric. 
•DSPy has built in modules to enable agents to fulﬁll the signature. 
•dspy.ReAct, dspy.RLM

## Slide 52
CS329Z: Engineering AI Agents

## Slide 53
CS329Z: Engineering AI Agents
Outline of a LangGraph Workﬂow
The State is a shared workspace for the graph.  You 
can think of it as an object that the graph will modify.

## Slide 54
CS329Z: Engineering AI Agents
Outline of a LangGraph Workﬂow
The State is a shared workspace for the graph.  You 
can think of it as an object that the graph will modify.
Start EndEvery Graph needs a Start and End Node

## Slide 55
CS329Z: Engineering AI Agents
Outline of a LangGraph Workﬂow
The State is a shared workspace for the graph.  You 
can think of it as an object that the graph will modify.
Start End
Nodes are functions that read and write to/from the shared state

## Slide 56
CS329Z: Engineering AI Agents
Outline of a LangGraph Workﬂow
The State is a shared workspace for the graph.  You 
can think of it as an object that the graph will modify.
Start End
Edges Deﬁne Control Flow
Some Edges are Conditional

## Slide 57
CS329Z: Engineering AI Agents
Outline of a LangGraph Workﬂow
The State is a shared workspace for the graph.  You 
can think of it as an object that the graph will modify.
Start End

## Slide 58
CS329Z: Engineering AI Agents
Outline of a LangGraph Agent
The State (can be message history)
Start
Tools
LLM
End

## Slide 59
CS329Z: Engineering AI Agents
Live Programming Demo

## Slide 60
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Building the Graph

## Slide 61
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Structured I/O

## Slide 62
CS329Z: Engineering AI Agents
State
This is a backup slide in case we cannot do the live demo.

## Slide 63
CS329Z: Engineering AI Agents
Node
This is a backup slide in case we cannot do the live demo.

## Slide 64
CS329Z: Engineering AI Agents
Graph
This is a backup slide in case we cannot do the live demo.

## Slide 65
CS329Z: Engineering AI Agents
Graph
This is a backup slide in case we cannot do the live demo.

## Slide 66
CS329Z: Engineering AI Agents
Condi0onal Edges and Workﬂows
This is a backup slide in case we cannot do the live demo.

## Slide 67
CS329Z: Engineering AI Agents
State
This is a backup slide in case we cannot do the live demo.

## Slide 68
CS329Z: Engineering AI Agents
Nodes
This is a backup slide in case we cannot do the live demo.

## Slide 69
CS329Z: Engineering AI Agents
Condi0onal Edge
This is a backup slide in case we cannot do the live demo.

## Slide 70
CS329Z: Engineering AI Agents
Graph
This is a backup slide in case we cannot do the live demo.

## Slide 71
CS329Z: Engineering AI Agents
Graph
This is a backup slide in case we cannot do the live demo.

## Slide 72
CS329Z: Engineering AI Agents
Graph
This is a backup slide in case we cannot do the live demo.

## Slide 73
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Agents

## Slide 74
CS329Z: Engineering AI Agents
Agents
This is a backup slide in case we cannot do the live demo.

## Slide 75
CS329Z: Engineering AI Agents
Agents
This is a backup slide in case we cannot do the live demo.

## Slide 76
CS329Z: Engineering AI Agents
LangGraph Summary
•LangGraph operates on shared state over a Graph 
•Nodes read and write to the state 
•Edges deﬁne the control ﬂow between the nodes 
•Some edges can be condiUonal (to enable branching workﬂows) 
•LangGraph has built-in tooling to create agents `create_agent`

## Slide 77
CS329Z: Engineering AI Agents
Recap
…
•Workﬂows compose model calls, tools, and 
program logic into a larger AI system. 
•Frameworks expose diﬀerent abstrac0ons: 
DSPy uses signatures and modules; 
LangGraph uses state, nodes, and edges. 
•We design the control ﬂow and choose 
where the model makes decisions. 
•Improvement requires data and evalua0on. 
DSPy makes this explicit through opUmizers.

## Slide 78
CS329Z: Engineering AI Agents
Open Source Agent Harnesses
“Engineer” Agents? Workﬂows Agent Harnesses Orchestration Best Practices

## Slide 79
CS329Z: Engineering AI Agents
Framework Landscape
Model Workﬂow or 
Compound AI System
Agent
Small part of 
a larger 
system
Logic and 
Orchestration 
Lies in the 
Program
Control ﬂow 
is role of the 
AI Model
OpenAI API
Anthropic API
…
 …
 …
Reliability: 
 … Observability: 
 …, ,,

## Slide 80
CS329Z: Engineering AI Agents
What is an Agent Harness?
Image Credit: CS329Z Lecture 1 
Introduction — What Are Agentic Systems?

## Slide 81
CS329Z: Engineering AI Agents
What diﬀeren0ates Agent Harnesses?
•Building an agent involves design choices: tools, memory, context 
management, and execuUon. 
•Diﬀerent harnesses make diﬀerent tradeoﬀs to suit their tasks and operaUng 
environments. 
•A good harness balances task success, cost, latency, and user control. The right 
balance depends on the use case.

## Slide 82
CS329Z: Engineering AI Agents
Mini SWE-Agent
•Does not have any tools other than bash 
•Has a completely linear history — every step of the agent just appends to the 
messages and that's it. 
•Executes ac0ons with subprocess.run — every acUon is completely 
independent (as opposed to keeping a stateful shell session running)

## Slide 83
CS329Z: Engineering AI Agents
Open Hands
•Stores every step as an event — one JSON ﬁle per event on disk, and the 
messages sent to the model are rebuilt from them each step. 
•Keeps a persistent terminal — a tmux session, so cd, environment variables and 
virtualenvs carry over between commands 
•Stops itself when it is stuck — a detector ends the run ajer 4 repeats of the 
same acUon and result.

## Slide 84
CS329Z: Engineering AI Agents
Pi Agent
•Has only four tools — read, write, edit, and bash, with a system prompt under 
1,000 tokens. 
•No permission system — it runs with whatever permissions you launched with. 
•Stores history as a tree, not a list — you can go back to an earlier message and 
branch from there 
•Deliberately Simple — there is no plan mode and no sub-agent tool

## Slide 85
CS329Z: Engineering AI Agents
Open Claw
•Wakes itself up every 30 minutes — a heartbeat turn runs on a schedule, and 
the agent replies NO_REPLY to stay silent. 
•Runs as one long-lived Gateway — a single process owns all the chat channels. 
•Builds its iden0ty from Markdown ﬁles — AGENTS.md, SOUL.md, 
IDENTITY.md, USER.md and MEMORY.md are injected into the system prompt 
•Stores memories every night — at 3 AM a background job reads through the 
day's notes and moves the parts worth keeping into MEMORY.md

## Slide 86
CS329Z: Engineering AI Agents
The Harness can make a big diﬀerence
Image Credit: https://arena.ai/blog/coding-agents-harness-tax

## Slide 87
CS329Z: Engineering AI Agents
Meta-Harness
Image Credit: https://arxiv.org/pdf/2603.28052

## Slide 88
CS329Z: Engineering AI Agents
Meta-Harness
Image Credit: https://arxiv.org/pdf/2603.28052

## Slide 89
CS329Z: Engineering AI Agents
Bringing it together
•There is no one way to build an agent. 
•In this course you will be experimenUng with all of these design decisions. 
•Perhaps you can build the next popular agent harness :D

## Slide 90
CS329Z: Engineering AI Agents
OrchestraUon and Telemetry
“Engineer” Agents? Workﬂows Agent Harnesses Orchestration Best Practices

## Slide 91
CS329Z: Engineering AI Agents
Framework Landscape
Model Workﬂow or 
Compound AI System
Agent
Small part of 
a larger 
system
Logic and 
Orchestration 
Lies in the 
Program
Control ﬂow 
is role of the 
AI Model
OpenAI API
Anthropic API
…
 …
 …
Reliability: 
 … Observability: 
 …, ,,

## Slide 92
CS329Z: Engineering AI Agents
Why is orchestra0on/telemetry needed?
Image Credit: https://metr.org/time-horizons/

## Slide 93
CS329Z: Engineering AI Agents
Why is orchestra0on/telemetry needed?
•Agents run for long periods of Ume (although previous slides was “human-
Ume”), and the infra supporUng them must be reliable. 
•It is useful to have logs and observability tools for debugging. 
•These are hard taught lessons from good sojware engineering pracUces that 
transfer over to agents.

## Slide 94
CS329Z: Engineering AI Agents

## Slide 95
CS329Z: Engineering AI Agents
Te m p o ra l  E xe c u0on Model
Your Code (Client)
Activities are functional units that can fail.

## Slide 96
CS329Z: Engineering AI Agents
Te m p o ra l  E xe c u0on Model
Your Code (Client)
Activities are functional units that can fail.
Workﬂows link activities together.

## Slide 97
CS329Z: Engineering AI Agents
Te m p o ra l  E xe c u0on Model
Your Code (Client) Server
Activities are functional units that can fail.
Workﬂows link activities together.
Activity 
Workers
Workﬂow 
WorkersWorkers

## Slide 98
CS329Z: Engineering AI Agents
Te m p o ra l  E xe c u0on Model
Your Code (Client) Server
Activities are functional units that can fail.
Workﬂows link activities together.
Execution 
History & 
State
Storage
Activity Queue
Workﬂow Queue
Task Queue
Activity 
Workers
Workﬂow 
WorkersWorkers

## Slide 99
CS329Z: Engineering AI Agents
Live Programming Demo

## Slide 100
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Durable Workﬂows

## Slide 101
CS329Z: Engineering AI Agents
Making a Durable Workﬂow: Ac0vi0es
This is a backup slide in case we cannot do the live demo.

## Slide 102
CS329Z: Engineering AI Agents
Making a Durable Workﬂow: Workﬂow
This is a backup slide in case we cannot do the live demo.

## Slide 103
CS329Z: Engineering AI Agents
Making a Durable Workﬂow: Worker
This is a backup slide in case we cannot do the live demo.

## Slide 104
CS329Z: Engineering AI Agents
Making a Durable Workﬂow: Run it
This is a backup slide in case we cannot do the live demo.

## Slide 105
CS329Z: Engineering AI Agents
Making a Durable Workﬂow
This is a backup slide in case we cannot do the live demo.

## Slide 106
CS329Z: Engineering AI Agents
Making a Durable Workﬂow
This is a backup slide in case we cannot do the live demo.

## Slide 107
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Retries

## Slide 108
CS329Z: Engineering AI Agents
Retrying Flaky Ac0vi0es
This is a backup slide in case we cannot do the live demo.

## Slide 109
CS329Z: Engineering AI Agents
Retrying Flaky Ac0vi0es
This is a backup slide in case we cannot do the live demo.

## Slide 110
CS329Z: Engineering AI Agents
Retrying Flaky Ac0vi0es
This is a backup slide in case we cannot do the live demo.

## Slide 111
CS329Z: Engineering AI Agents
Retrying Flaky Ac0vi0es
This is a backup slide in case we cannot do the live demo.

## Slide 112
CS329Z: Engineering AI Agents This is a backup slide in case we cannot do the live demo.
Server Based Orchestra0on

## Slide 113
CS329Z: Engineering AI Agents
Server Based Timing
This is a backup slide in case we cannot do the live demo.

## Slide 114
CS329Z: Engineering AI Agents
Server Based Timing
This is a backup slide in case we cannot do the live demo.

## Slide 115
CS329Z: Engineering AI Agents
Server Based Timing
This is a backup slide in case we cannot do the live demo.

## Slide 116
CS329Z: Engineering AI Agents
Server Based Timing
This is a backup slide in case we cannot do the live demo.

## Slide 117
CS329Z: Engineering AI Agents
Server Based Timing
This is a backup slide in case we cannot do the live demo.

## Slide 118
CS329Z: Engineering AI Agents
Addi0onal Observability Frameworks

## Slide 119
CS329Z: Engineering AI Agents
MLFlow
Image Credit: https://notebooks.databricks.com/devrel/mlﬂow/2024-11-27-dspy.html

## Slide 120
CS329Z: Engineering AI Agents
LangSmith
Image Credit: https://www.langchain.com/blog/announcing-langsmith

## Slide 121
CS329Z: Engineering AI Agents
LangFuse
Image Credit: https://langfuse.com/

## Slide 122
CS329Z: Engineering AI Agents
Recap
•Orchestra0on keeps agents reliable 
•Observability enables debugging and monitoring 
•Pulling best pracUces and tools from sojware engineering will carry over into 
agent engineering as well. 
•Setng up evals, monitoring, durable execuUon, etc. is what separates building 
agents from engineering agents.

## Slide 123
CS329Z: Engineering AI Agents
Best PracUces and Challenges
“Engineer” Agents? Workﬂows Agent Harnesses Orchestration Best Practices

## Slide 124
CS329Z: Engineering AI Agents
Keep it Simple
Model Workﬂow or 
Compound AI System
Agent
Small part of 
a larger 
system
Logic and 
Orchestration 
Lies in the 
Program
Control ﬂow 
is role of the 
AI Model
•You might not always need to build an agent.  SomeUmes a workﬂow is right for 
the task. 
•When you do build an agent think carefully about what tools you should 
include. 
•If you have a lot of data you may even be able to opUmize a model end to end.

## Slide 125
CS329Z: Engineering AI Agents
Make Failures Observable and Recoverable
…
•Trace model calls, tool calls, state changes, 
and errors. 
•Set Umeouts, retry limits, and execuUon 
budgets. 
•Log outputs and diagnose failures. 
•Monitor the state of your system.
You can raise the error to the agent to try again.

## Slide 126
CS329Z: Engineering AI Agents
Example: Shepherd
Image Credit: https://arxiv.org/pdf/2605.10913

## Slide 127
CS329Z: Engineering AI Agents
Run Evalua0ons
•The best way to make design decisions is to ground 
them in evals. 
•EvaluaUons enable opUmizaUon 
•Building a proper eval is one of the most important 
steps when making an AI system.  
•Choose your metrics wisely (accuracy, cost, latency, 
etc.) 
•Test representaUve tasks, edge cases, and failure 
scenarios.

## Slide 128
CS329Z: Engineering AI Agents
Run Evalua0ons
Your Custom 
Domain Eval!
… Unless you are building a general coding agent harness or 
tesUng a general agent system improvement, the standard 
coding benchmarks are NOT what you should climb on.

## Slide 129
CS329Z: Engineering AI Agents
Challenges / Limita0ons
Image Credit: https://hamel.dev/blog/posts/prompt/
•AbstracUons lij you further from the 
underlying system details, so ensure you 
know what is going on under the hood. 
•When building a complex AI system it can be 
challenging to idenUfy where the failures 
come from.  Make sure to look at the traces! 
•Building on top of frameworks adds 
dependencies and reliance on external 
libraries to be maintained.

## Slide 130
CS329Z: Engineering AI Agents
Recap
•Engineer Agents by Building -> Running -> Evalua0ng -> Improving.  The 
engineering process is a cycle! 
•Start simple and jusUfy added complexity. 
•Design for failure and recovery. 
•Use evidence and evaluaUon to assess quality, cost, and latency. 
•Fully understand how your system works.

## Slide 131
CS329Z: Engineering AI Agents
Summary
“Engineer” Agents? Workﬂows Agent Harnesses Orchestration Best Practices

## Slide 132
CS329Z: Engineering AI Agents
Summary
•What does it mean to “Engineer” Agents? 
•Frameworks for Workﬂows and Programs (DSPy, LangGraph) 
•Open Source Agent Harnesses 
•OrchestraUon and Telemetry (Temporal) 
•Best PracUces and Challenges
