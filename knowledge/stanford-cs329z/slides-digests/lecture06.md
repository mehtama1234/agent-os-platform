# CS329Z LECTURE06

- **Source URL:** https://web.stanford.edu/class/cs329z/slides/lecture06.pdf
- **Source PDF SHA-256:** `a2eea4d443d8667bbfdbb972af52ff00f41d9769b8f3e41ab08c61016aa85133`
- **Pages:** 86

---

## Slide 1
Agent Design Pa,erns and Scaﬀolds
Diyi Yang, Michael Ryan, John Yang
CS329Z: Engineering AI Agents

## Slide 2
CS329Z: Engineering AI Agents
Announcements
•Google credit submissions are due ASAP.  Do this today if you haven’t 
yet!  Details on Ed. 
•Please be careful about ICLR submission format.  We will be mostly 
lenient about this proposal, but will enforce for midpoint/ﬁnal reports. 
•Homework 1 is due Friday October 30th. 
•Midpoint demo due November 4th, report due November 6th.

## Slide 3
CS329Z: Engineering AI Agents
 Image Credit: h4ps://refactoring.guru/design-pa4erns/singleton

## Slide 4
CS329Z: Engineering AI Agents
Mar4n Fowler — author of “Pa=erns of Enterprise Applica4on Architecture”
“Pa4erns are half-baked—meaning you 
always have to ﬁnish them yourself and 
adapt them to your own environment.”

## Slide 5
CS329Z: Engineering AI Agents
When building an agent system you 
must make many design decisions. 
To d ay we’ l l  i nt ro d u ce  design pa=erns. 
In pracNce you will customize your 
solu4ons.

## Slide 6
CS329Z: Engineering AI Agents
Learning Objec4ves
•Deﬁne common design paTerns for workﬂows and agents. 
•Compare and Contrast diﬀerent design paTerns for context 
management for agents. 
•Analyze the design decisions present in a producXon agent harness 
(e.g. Pi)

## Slide 7
CS329Z: Engineering AI Agents
Lecture Overview
•Review: Workﬂows vs Agents (5 minutes) 
•Workﬂow Design PaTerns (15 minutes) 
•Agent Design PaTerns: Reasoning/AcXng (20 minutes) 
•Agent Design PaTerns: Context (20 minutes) 
•Case Study: Pi (10 minutes)

## Slide 8
CS329Z: Engineering AI Agents
Review: Workﬂows and Agents
Workﬂows vs AgentsWorkﬂow Designs Reasoning Designs Context Designs Case Study

## Slide 9
CS329Z: Engineering AI Agents
Where does the control ﬂow lie?
Model Workﬂow or 
Compound AI System
Agent
Small part of 
a larger 
system
Logic and 
OrchestraNon 
Lies in the 
Program
Control ﬂow 
is role of the 
AI Model
GPT-6 Sol 
Claude Fable 5.1
Ex) 
Email Categorizer 
News feed summarizer
Ex) 
Customer Service 
Agent 
Coding Agent
Ex)

## Slide 10
CS329Z: Engineering AI Agents
Where does the control ﬂow lie?
Image Credit: h4ps://www.langchain.com/blog/how-to-
think-about-agent-frameworks
•Workﬂows are more predictable than 
agents because the control ﬂow lies 
in the program logic. 
•Agents are more adaptable/ﬂexible 
than workﬂows because the control 
ﬂow lies in the LLMs decisions.

## Slide 11
CS329Z: Engineering AI Agents
Workﬂows vs Agents (Example)

## Slide 12
CS329Z: Engineering AI Agents
Workﬂows vs Agents
Workﬂows Agents
Control Flow Code LLM
Adapta4on Fixed (programmed) branches, routes, and loops Chooses next step based on observaNons
Best Fit Tasks with a clear, repeatable structure Tasks requiring exploraNon and ﬂexible decisions
Example Classify support Ncket -> retrieve policy -> drab automaNc reply Resolve support Ncket using tools to invesNgate/solve the problem.
Real systems oben combine workﬂows and agents.

## Slide 13
CS329Z: Engineering AI Agents
Workﬂow Design Pa4erns
Workﬂows vs AgentsWorkﬂow Designs Reasoning Designs Context Designs Case Study

## Slide 14
CS329Z: Engineering AI Agents
Anthropic Workﬂow Taxonomyh4ps://www.anthropic.com/engineering/building-eﬀecNve-agents

## Slide 15
CS329Z: Engineering AI Agents
Workﬂow Design Pa=erns
•Prompt Chaining: Decomposing the problem into smaller steps. 
•Rou4ng: Route the task to appropriate LLM. 
•Paralleliza4on: Divide the work amongst mulNple threads. 
•Orchestrator-Workers: IdenNfy subtasks and dispatch workers to complete them. 
•Evaluator-Op4mizer: Generate an output, criNque or respond, and iterate on the 
output.

## Slide 16
CS329Z: Engineering AI Agents
Prompt Chaining
Image Credit: h4ps://www.anthropic.com/engineering/building-eﬀecNve-agents
•Decompose a larger task into a series of smaller steps 
•Trades oﬀ latency for accuracy 
•Useful when a task is complicated and can beneﬁt from decomposiNon

## Slide 17
CS329Z: Engineering AI Agents Image Credit: h4ps://www.anthropic.com/engineering/building-eﬀecNve-agents
•Classify an input and route it to the appropriate LLM (could vary on 
model or prompt to handle diﬀerent cases) 
•Helps when a complex task has several categories that could help to 
process diﬀerently 
•Can also be used to save money/Nme (weaker model for easier cases)
Rou4ng

## Slide 18
CS329Z: Engineering AI Agents Image Credit: h4ps://www.anthropic.com/engineering/building-eﬀecNve-agents
•Sec4oning: Spligng up parallel independent work (e.g. ﬂagging a query 
as safe/unsafe while simultaneously processing that query) 
•Vo4ng: Inference-Nme scaling where you process the same input several 
Nmes and the aggregator makes the ﬁnal conclusion 
•Enables focusing each call on an individual aspect
Paralleliza4on

## Slide 19
CS329Z: Engineering AI Agents Image Credit: h4ps://www.anthropic.com/engineering/building-eﬀecNve-agents
•One LLM dynamically breaks down tasks and delegates to worker LLMs 
•Useful when it is diﬃcult to anNcipate the nature and number of 
subtasks needed 
•Similar to parallelizaNon but in this case the subtasks are dynamically 
created.
Orchestrator-Workers

## Slide 20
CS329Z: Engineering AI Agents Image Credit: h4ps://www.anthropic.com/engineering/building-eﬀecNve-agents
•One LLM generates the response and another provides evaluaNon and 
feedback in a loop. 
•Two necessary condiNons: (1) Clear arNculable feedback and (2) an LLM 
is capable of providing that feedback. 
•Also important that the generator can improve based on the feedback.
Evaluator-Op4mizer

## Slide 21
CS329Z: Engineering AI Agents
ComposiNon of Workﬂow Pa4ernsReal systems are composiNons of these basic pa4erns.

## Slide 22
CS329Z: Engineering AI Agents Image Credit: h4ps://github.com/stanford-oval/storm/tree/NAACL-2024-code-backup
Example: STORM

## Slide 23
CS329Z: Engineering AI Agents Image Credit: h4ps://arxiv.org/pdf/2402.14207
Example: STORM

## Slide 24
CS329Z: Engineering AI Agents Image Credit: h4ps://arxiv.org/pdf/2402.14207
Example: STORM
Approximately “Evaluator-OpNmizer”
Prompt Chaining ParallelizaNon
Orchestrator-Workers*
*This is close to parallelizaNon in this instance

## Slide 25
CS329Z: Engineering AI Agents Image Credit: h4ps://arxiv.org/pdf/2402.14207
Example: STORM

## Slide 26
CS329Z: Engineering AI Agents Image Credit: h4ps://arxiv.org/pdf/2409.15254
Archon: An Architecture Search Framework for 
Inference-Time Techniques

## Slide 27
CS329Z: Engineering AI Agents Table Credit: h4ps://arxiv.org/pdf/2409.15254
Archon
output

## Slide 28
CS329Z: Engineering AI Agents Image Credit: h4ps://arxiv.org/pdf/2409.15254
Archon

## Slide 29
CS329Z: Engineering AI Agents Image Credit: h4ps://arxiv.org/pdf/2409.15254
Archon

## Slide 30
CS329Z: Engineering AI Agents Image Credit: h4ps://arxiv.org/pdf/2409.15254
Recap
•Workﬂows are simpler to reproduce and 
debug than agents 
•We covered ﬁve common workﬂow pa4erns: 
prompt chaining, rouNng, parallelizaNon, 
orchestrator-workers, and evaluator-
opNmizer 
•In pracNce real workﬂows are oben larger 
composiNons of the individual components

## Slide 31
CS329Z: Engineering AI Agents
Agent Design Pa4erns: 
Reasoning/AcNng
Workﬂows vs AgentsWorkﬂow Designs Reasoning Designs Context Designs Case Study

## Slide 32
CS329Z: Engineering AI Agents
Agents
Image Credit: h4ps://www.anthropic.com/engineering/building-eﬀecNve-agents
In addiNon to the tools themselves we 
need to design *how* the LLM reasons 
and interacts with the environment.

## Slide 33
CS329Z: Engineering AI Agents
ReAct (2023)Key Insight: reason before taking acNons

## Slide 34
CS329Z: Engineering AI Agents Image Credit: h4ps://arxiv.org/pdf/2210.03629
ReAct: Reason + Act

## Slide 35
CS329Z: Engineering AI Agents Image Credit: h4ps://arxiv.org/pdf/2210.03629
ReAct: Finetuning for Agents
InteresNngly, the original paper found that you need to ﬁne-tune for best performance.  
Now ﬁne-tuning models to act as agents is common pracNce during post-training.

## Slide 36
CS329Z: Engineering AI Agents Table Credit: h4ps://arxiv.org/pdf/2210.03629
ReAct: Importance of Reasoning
•Useful to reason before taking 
acNons. 
•Including thoughts before acNons is 
sNll very common today.

## Slide 37
CS329Z: Engineering AI Agents
Reﬂexion (2023)Key Insight: self-reﬂecNon is useful

## Slide 38
CS329Z: Engineering AI Agents Image Credit: h4ps://arxiv.org/pdf/2303.11366
Reﬂexion: Algorithm
Key Insight: Turn EvaluaNons/ReﬂecNons into “Memory” (context) for the actor LLM.

## Slide 39
CS329Z: Engineering AI Agents Image Credit: h4ps://arxiv.org/pdf/2303.11366
Reﬂexion: Example Trajectories

## Slide 40
CS329Z: Engineering AI Agents Image Credit: h4ps://arxiv.org/pdf/2303.11366
Reﬂexion
Reﬂexion improves accuracy over trials
 It’s the LLM reﬂecFon that helps, not 
just the past trajectories

## Slide 41
CS329Z: Engineering AI Agents Table Credit: h4ps://arxiv.org/pdf/2310.01798
Limita4ons of Self-Reﬂec4on
•When asking an LLM to evaluate it’s 
own responses it leads to decreased 
performance. 
•Reﬂexion gets around this by using 
external environment feedback. 
•This ﬁnding pre-dates reasoning 
models, which show impressive 
ability to self-correct during 
reasoning. 
•Today self-reﬂecXon is typically built 
into the LLM reasoning itself rather 
than explicitly enforced.

## Slide 42
CS329Z: Engineering AI Agents Table Credit: h4ps://arxiv.org/pdf/2310.01798
CRITIC (2024)
Adding External Tools to the Veriﬁer is useful! (Make an agenNc veriﬁer)

## Slide 43
CS329Z: Engineering AI Agents
CodeAct (2024)Key Insight: code is the right form factor for acNons

## Slide 44
CS329Z: Engineering AI Agents
Image Credit: h4ps://arxiv.org/pdf/2402.01030
JSON Ac4ons
InstrucFon:  
Determine the most 
cost-eﬀecXve country 
to purchase the 
smartphone model 
“CodeAct1”.  The 
countries to consider 
are the USA, Japan, 
Germany, and India.

## Slide 45
CS329Z: Engineering AI Agents
Image Credit: h4ps://arxiv.org/pdf/2402.01030
Code Ac4ons
InstrucFon:  
Determine the most 
cost-eﬀecXve country 
to purchase the 
smartphone model 
“CodeAct 1”.  The 
countries to consider 
are the USA, Japan, 
Germany, and India.
 Japan 904.0
“CodeAct 1”, country)

## Slide 46
CS329Z: Engineering AI Agents
CodeAct: More Accurate and More Eﬃcient
Image Credit: h4ps://arxiv.org/pdf/2402.01030
Code as AcNon has a higher success rate and accomplishes tasks in fewer turns.

## Slide 47
CS329Z: Engineering AI Agents
Planning then execuNngKey Insight: planning enables turning agent acNon execuNon back into workﬂows

## Slide 48
CS329Z: Engineering AI Agents Image Credit: h4ps://arxiv.org/pdf/2305.18323
ReWOO: Reasoning WithOut ObservaXon (2023)

## Slide 49
CS329Z: Engineering AI Agents Image Credit: h4ps://arxiv.org/pdf/2305.18323
ReWOO
Planning, then execuNng enables higher accuracy with fewer tokens

## Slide 50
CS329Z: Engineering AI Agents Image Credit: h4ps://arxiv.org/pdf/2312.04511
LLMCompiler (2024)
Diﬀerences from ReWOO: 
Parallel ExecuNon and Dynamic Replanning

## Slide 51
CS329Z: Engineering AI Agents Image Credit: h4ps://arxiv.org/pdf/2312.04511
LLMCompiler

## Slide 52
CS329Z: Engineering AI Agents Image Credit: h4ps://arxiv.org/pdf/2312.04511
LLMCompiler

## Slide 53
CS329Z: Engineering AI Agents
Recap

## Slide 54
CS329Z: Engineering AI Agents Image Credit: h4ps://arxiv.org/pdf/2409.15254
Recap
•ReAct: Reasoning before acNng is useful. 
•Reﬂexion: Self-reﬂecNon is incorporated into 
the reasoning today. 
•CodeAct: Code is a good form factor for 
acNons. 
•ReWOO/LLMCompiler: Compiling 
workﬂows is primarily done with parallel tool 
calls today.  Planning is sNll important. 
•SomeNmes workﬂows are sNll used for 
“sub-agent” orchestraNon.

## Slide 55
CS329Z: Engineering AI Agents
Agent Design Pa4erns: 
Context Management
Workﬂows vs AgentsWorkﬂow Designs Reasoning Designs Context Designs Case Study

## Slide 56
CS329Z: Engineering AI Agents
Agents: Context
Image Credit: h4ps://www.anthropic.com/engineering/building-eﬀecNve-agents
Context 
Manager

## Slide 57
CS329Z: Engineering AI Agents
Context Engineering
Image Credit: h4ps://www.anthropic.com/engineering/
eﬀecNve-context-engineering-for-ai-agents

## Slide 58
CS329Z: Engineering AI Agents
 Image Credit: h4ps://github.com/gkamradt/needle-in-a-haystack

## Slide 59
CS329Z: Engineering AI Agents Image Credit: h4ps://github.com/gkamradt/needle-in-a-haystack
Context Engineering: Principles
Focus the Context Preserve ConXnuity
•Keep only what you need for the 
task at hand in the context 
window. 
•The enNre history does not need 
to be in the context. 
•Excessive informaNon is context-
bloat.
•Manipulate the context to 
preserve requirements, goals, 
constraints, progress, etc. 
•PracNcally this also means 
preserving the KV Cache

## Slide 60
CS329Z: Engineering AI Agents
Context Management Pa4erns

## Slide 61
CS329Z: Engineering AI Agents
Context Pa=erns Overview
•Persistent Event Log: Rebuild the context from the system events 
•Memory Oﬄoading: Store knowledge to memory to enable pruning 
•Compac4on: Summarizing prior context into a compressed descripNon 
•Observa4on Masking: Hiding/truncaNng old outputs from tool calls 
•Context Isola4on: Use subagents for speciﬁc tasks, only include in the 
context what you actually need for the task at hand.

## Slide 62
CS329Z: Engineering AI Agents
Persistent Event Log: OpenHands
Image Credit: h4ps://arxiv.org/pdf/2407.16741v3

## Slide 63
CS329Z: Engineering AI Agents Image Credit: h4ps://docs.openhands.dev/sdk/arch/events
•Everything gets preserved exactly as it happened even if the LLM input must 
be changed.  The event log history can be immutable (append only). 
•For every call to the LLM the input is reconstructed from the event log. 
•An event log also enables hooks for external observers to monitor the system 
state.
Persistent Event Log: OpenHands

## Slide 64
CS329Z: Engineering AI Agents
Memory Oﬄoading: MemGPT
Storing things to memory or ﬁles frees up parts of the context to prune
Image Credit: h4ps://arxiv.org/pdf/2310.08560

## Slide 65
CS329Z: Engineering AI Agents
Compac4on
•Have the LLM summarize prior 
reasoning, acNon, observaNon 
instances. 
•Compress the history into fewer 
tokens. 
•Can be helpful for the 
compacNon itself to be agenNc.

## Slide 66
CS329Z: Engineering AI Agents
Observa4on Masking
Image Credit: h4ps://arxiv.org/pdf/2508.21433v3

## Slide 67
CS329Z: Engineering AI Agents Image Credit: h4ps://arxiv.org/pdf/2508.21433v3
Observa4on Masking
•Instead of having an LLM 
compact the context into a 
summary you can take old 
observaNons and truncate them. 
•Especially useful for coding 
agents where the observaNons 
can be quite long.

## Slide 68
CS329Z: Engineering AI Agents Image Credit: h4ps://arxiv.org/pdf/2508.21433v3
Observa4on Masking

## Slide 69
CS329Z: Engineering AI Agents
Context Isola4on
Image Credit: h4ps://www.langchain.com/blog/context-engineering-for-agents

## Slide 70
CS329Z: Engineering AI Agents
Context Isola4on: Progressive Disclosure
Image Credit: h4ps://www.anthropic.com/engineering/
equipping-agents-for-the-real-world-with-agent-skills
You don’t need all tools 
and context in the iniNal 
prompt, you can disclose 
things later as needed 
(e.g. skill ﬁles)

## Slide 71
CS329Z: Engineering AI Agents
Context Management
NOTE: These strategies are all compaXble.  You can 
ﬁrst oﬄoad knowledge to memory then compact the 
context.  You can both use an event log to build the 
context and truncate the observaXons.  Real systems 
are combinaXons of many or all of these strategies.

## Slide 72
CS329Z: Engineering AI Agents
Recap

## Slide 73
CS329Z: Engineering AI Agents
Context Management Taxonomy
Image Credit: h4ps://www.langchain.com/blog/context-engineering-for-agents

## Slide 74
CS329Z: Engineering AI Agents
Context Management Taxonomy
Image Credit: h4ps://www.langchain.com/blog/context-engineering-for-agents
This Wednesday Next Monday

## Slide 75
CS329Z: Engineering AI Agents Image Credit: h4ps://www.anthropic.com/engineering/building-eﬀecNve-agents
Recap
•Event Logs, Memory, CompacNon, 
ObservaNon Masking, and Context IsolaNon 
make up a few key design pa4erns for 
context management. 
•Real systems combine these pa4erns 
together to manage the context. 
•Context engineering is driven by two core 
principles: keep the context focused and 
preserve con4nuity.

## Slide 76
CS329Z: Engineering AI Agents
Case Study: Pi
Workﬂows vs AgentsWorkﬂow Designs Reasoning Designs Context Designs Case Study

## Slide 77
CS329Z: Engineering AI Agents
Pi Minimalist Agent Harness

## Slide 78
CS329Z: Engineering AI Agents
Pi Design Philosophy
“Pi is a minimal agent harness. Adapt Pi to your workﬂows, not the other way around.”
Pi is an extremely basic harness and people build tons of extensions on top to add all 
the features of other mainstream harnesses.
Things Pi is lacking: 
•No Sub-Agents 
•No Permission Checks 
•No Plan Mode 
•No agent to-do lists 
•No bash in the background

## Slide 79
CS329Z: Engineering AI Agents
Pi Tools
•Only read, bash, edit, 
and write are enabled 
by default. 
•Minimal tool bloat. 
•All other tools are 
subsets of bash.
Image Credit: h4ps://pi.dev/docs/latest/cli#tools

## Slide 80
CS329Z: Engineering AI Agents
Pi Agent Loop
Pi has a ReAct style loop of reasoning before acNng on JSON tool calls.
Context is built as a tree, and you can return to a prior branch to conNnue a 
diﬀerent thread of the conversaNon.

## Slide 81
CS329Z: Engineering AI Agents
Pi Context Management
Image Credit: h4ps://pi.dev/docs/latest/compacNon
1. Event Log to LLM Input Conversion
2. Progressive Disclosure through Skill Files
3. CompacXon

## Slide 82
CS329Z: Engineering AI Agents
Pi Safety
Pi runs at the same permissions as the process, and 
has no popups to ask for permission, so consider it 
always on auto-mode with no protecXons.

## Slide 83
CS329Z: Engineering AI Agents
Recap
•Pi is designed to be a minimalist harness. 
•The community has built several extensions. 
•The default tools are bash, read, write, and 
edit. 
•Pi is a ReAct style agent. 
•Context is managed through event logs, 
progressive disclosure, and compacNon. 
•Pi has no safeguards built in.

## Slide 84
CS329Z: Engineering AI Agents
Summary
Workﬂows vs AgentsWorkﬂow Designs Reasoning Designs Context Designs Case Study

## Slide 85
CS329Z: Engineering AI Agents
Summary
•Review: Workﬂows vs Agents  
•Workﬂow Design PaTerns  
•Agent Design PaTerns: Reasoning/AcXng 
•Agent Design PaTerns: Context 
•Case Study: Pi

## Slide 86
CS329Z: Engineering AI Agents
Remember to come to class Wednesday 
where we will talk about Memory!
