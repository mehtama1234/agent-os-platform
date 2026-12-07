# CS329Z LECTURE18

- **Source URL:** https://web.stanford.edu/class/cs329z/slides/lecture18.pdf
- **Source PDF SHA-256:** `a9ab8fb0915bd28afa986714d54eed3801257b92ded755383a4cb01acd235334`
- **Pages:** 84

---

## Slide 1
CS329Z: Engineering AI Agents
CS 329Z:Engineering AI Agents
Coding & Software Agents
Diyi Yang, Michael Ryan, John Yang

## Slide 2
CS329Z: Engineering AI Agents
Roadmap
Coding & Software Agents
● What’s a coding/SWE-agent? (5 min)
● Machines that Code: A Brief History (10 min)
● LMs that Code: Evaluation Pt. 1 (30 min)
● LMs that Code: Agents (30 min)
● LMs that Code: Evaluation Pt. 2 (5 min)
tl;dr: This lecture formalizes what “coding agent” means in a research context, then 
walks through the co-evolution of evaluation and agent design that has led to 
modern day LM-based coding systems.

## Slide 3
CS329Z: Engineering AI Agents
What’s a Coding Agent?

## Slide 4
CS329Z: Engineering AI Agents
What’s a Coding Agent?
Coding agent billboards everywhere! OpenHands, Claude Code, Codex, Cursor, 
Devin, Factory, Muse Code, Antigravity, GitHub Copilot, xAI Grok Code 󰷺

## Slide 5
CS329Z: Engineering AI Agents
What’s a Coding Agent?
Recall, ReAct (Yao et al., 2023), one of the most prominent agent design patterns 
we discussed several lectures back.

## Slide 6
CS329Z: Engineering AI Agents
What’s a Coding Agent?
ReAct introduces a prompting paradigm that adapts LMs to be useful for interacting 
with an environment via an action-observation loop.
CoALA [Sumers et al., 2023]

## Slide 7
CS329Z: Engineering AI Agents
What’s a Coding Agent?
We formally deﬁne “coding agent” as a speciﬁc instantiation of a ReAct set up, 
where the environment is a terminal, and the action space is bash code. 
[Yang et al., 2024]

## Slide 8
CS329Z: Engineering AI Agents
What’s a Coding Agent?
We evaluate coding agents on tasks that can be performed in the terminal, like 
ﬁxing a GitHub issue or writing a codebase from scratch (vibecoding).
[Jimenez et al., 2023]

## Slide 9
CS329Z: Engineering AI Agents
What’s a Coding Agent?
An agent writes code, then receives the standard output from executing the code 
via the CLI. The code could also change the environment state. Then repeat!
ProgramBench [Yang 2026]

## Slide 10
CS329Z: Engineering AI Agents
What’s a Coding Agent?
An agent writes code, then receives the standard output from executing the code 
via the CLI. The code could also change the environment state. Then repeat!
ProgramBench [Yang 2026]

## Slide 11
CS329Z: Engineering AI Agents
What’s a Coding Agent?
An agent writes code, then receives the standard output from executing the code 
via the CLI. The code could also change the environment state. Then repeat!
ProgramBench [Yang 2026]

## Slide 12
CS329Z: Engineering AI Agents
Machines that Code: A Brief History
or, “AI coding before it was called AI coding”

## Slide 13
CS329Z: Engineering AI Agents
Machines that Code
Programming systems evolved from symbolic synthesis to neural code generation.

## Slide 14
CS329Z: Engineering AI Agents
Machines that Code
[1950s] Compilers are often regarded as the ﬁrst machines that can code. Provide a 
program written in a high level language and the machine writes assembly for it.
“Automatic Programming”
Fortran to Assembly

## Slide 15
CS329Z: Engineering AI Agents
Machines that Code
[1960s] Program Synthesis, a subﬁeld of Programming Languages, represented the 
ﬁrst eﬀorts towards automatically generating a program from a speciﬁcation.

## Slide 16
CS329Z: Engineering AI Agents
Machines that Code
Inductive Synthesis introduced the notion of “programming from examples”. Given 
a bunch of input/output pairs, produce a program (modeled as a search space).

## Slide 17
CS329Z: Engineering AI Agents
Machines that Code
Inductive Synthesis introduced the notion of “programming from examples”. Given 
a bunch of input/output pairs, produce a program (modeled as a search space).

## Slide 18
CS329Z: Engineering AI Agents
Machines that Code
Inductive Synthesis introduced the notion of “programming from examples”. Given 
a bunch of input/output pairs, produce a program (modeled as a search space).

## Slide 19
CS329Z: Engineering AI Agents
Machines that Code
[1980s] Deductive Synthesis takes a formal speciﬁcation (e.g., constraints, 
invariants). The program then derived step by step, via proofs or 
correctness-preserving rewrites, so it’s correct by construction.

## Slide 20
CS329Z: Engineering AI Agents
Machines that Code
[2010s] Researchers started looking at natural language as a speciﬁcation format. 
Papers talked about how programming and natural languages aren’t so diﬀerent.

## Slide 21
CS329Z: Engineering AI Agents
Machines that Code
More methods start becoming neural. We trained models to both behave like 
programs (“program induction”) and write programs (“program synthesis”).

## Slide 22
CS329Z: Engineering AI Agents
Machines that Code
By 2020s, several works had emerged adapting components of early Language 
Models (BERT, ELMo), such as training and evaluation, to coding.
code2vec (Alon et al. 2018)

## Slide 23
CS329Z: Engineering AI Agents
Machines that Code
By 2020s, several works had emerged adapting components of early Language 
Models (BERT, ELMo), such as training and evaluation, to coding.
NL2Bash (Lin et al. 2018)

## Slide 24
CS329Z: Engineering AI Agents
Machines that Code
By 2020s, several works had emerged adapting components of early Language 
Models (BERT, ELMo), such as training and evaluation, to coding.
CodeBERT (Feng et al. 2020)

## Slide 25
CS329Z: Engineering AI Agents
Machines that Code
By 2020s, several works had emerged adapting components of early Language 
Models (BERT, ELMo), such as training and evaluation, to coding.
CodeBLEU (Ren et al. 2020)

## Slide 26
CS329Z: Engineering AI Agents
LMs that Code: Evaluation Pt. 1

## Slide 27
CS329Z: Engineering AI Agents
Evaluation Pt. 1
At this point…
● We have neural methods that can model and generate programs.
○ Code2Vec, CodeBERT: Convert code, queries to embeddings.
○ CodeXGlue, CodeT5, PLBart: Natural Language to coding.
● For generative approaches, we generally evaluate them by text similarity of 
(output, reference) program.
○ CodeBLEU: BLEU, calibrated for code semantics.
Coming up, a rapid sequence of observations that shift evaluation from semantic 
similarity of simple programs to execution-based evaluation of GitHub repositories.

## Slide 28
CS329Z: Engineering AI Agents
Observation 1: Code similarity doesn’t really matter…

## Slide 29
CS329Z: Engineering AI Agents
(1) Code similarity doesn’t really matter…
You can write code that looks very diﬀerent, but achieves the same purpose.

## Slide 30
CS329Z: Engineering AI Agents
(1) Code similarity doesn’t really matter…
HumanEval introduces execution-based evaluation of Language Models that code.

## Slide 31
CS329Z: Engineering AI Agents
(1) Code similarity doesn’t really matter…
In place of code similarity, HumanEval problems are veriﬁed with unit tests.
In this work, we focus on the task of generating standalone Python functions from docstrings, 
and evaluate the correctness of code samples automatically through unit tests. This is in 
contrast to natural language generation, where samples are typically evaluated by heuristics or 
by human evaluators. To accurately benchmark our model, we create a dataset of 164 original 
programming problems with unit tests. These problems assess language comprehension, 
algorithms, and simple mathematics, with some comparable to simple software interview 
questions. We release this data along with an evaluation framework at 
https://www.github.com/openai/human-eval.

## Slide 32
CS329Z: Engineering AI Agents
(1) Code similarity doesn’t really matter…
HumanEval problems are easy to medium diﬃculty technical interview questions.

## Slide 33
CS329Z: Engineering AI Agents
(1) Code similarity doesn’t really matter…
Given the same task, coding agents don’t consistently write the same solution.

## Slide 34
CS329Z: Engineering AI Agents
Observation 2: Coding is interactive.
Humans tackle code as a write → execute → revise loop.
We should similarly evaluate LMs in a multi-turn loop w/ 
execution feedback.

## Slide 35
CS329Z: Engineering AI Agents
(2) Coding is interactive.
HumanEval, APPS, MBPP all evaluate models on function-completion style tasks.
APPS (Hendrycks et al. 2021)

## Slide 36
CS329Z: Engineering AI Agents
(2) Coding is interactive.
Instead of asking for a direct generation of the answer, let’s apply the ReAct 
paradigm and give LM’s a terminal environment to reﬁne their answers.

## Slide 37
CS329Z: Engineering AI Agents
Humans write code in a fundamentally interactive manner and rely on constant
execution feedback to correct errors, resolve ambiguities, and decompose tasks. 
While LLMs have recently exhibited promising coding capabilities, current coding 
benchmarks mostly consider a static instruction-to-code sequence transduction 
process, which has the potential for error propagation and a disconnect between 
the generated code and its final execution environment. To address this gap, we 
introduce InterCode, a lightweight, flexible, and easy-to-use framework of 
interactive coding as a standard reinforcement learning (RL) environment, with 
code as actions and execution feedback as observations.
(2) Coding is interactive.
Instead of asking for a direct generation of the answer, let’s apply the ReAct 
paradigm and give LM’s a terminal environment to reﬁne their answers.

## Slide 38
CS329Z: Engineering AI Agents
Instead of asking for a direct generation of the answer, let’s apply the ReAct 
paradigm and give LM’s a terminal environment to reﬁne their answers.
(2) Coding is interactive.

## Slide 39
CS329Z: Engineering AI Agents
Instead of asking for a direct generation of the answer, let’s apply the ReAct 
paradigm and give LM’s a terminal environment to reﬁne their answers.
(2) Coding is interactive.

## Slide 40
CS329Z: Engineering AI Agents
Models unilaterally perform better on all tasks when given an opportunity to write 
and debug their answers via the terminal.
(2) Coding is interactive.

## Slide 41
CS329Z: Engineering AI Agents
Models unilaterally perform better on all tasks when given an opportunity to write 
and debug their answers via the terminal.
(2) Coding is interactive.

## Slide 42
CS329Z: Engineering AI Agents
Observation 3: Existing problems don’t really reﬂect 
meaningful, real-world SWE.

## Slide 43
CS329Z: Engineering AI Agents
… ok technically HumanEval reﬂects the interview stage of real world coding.
(3) Real coding tasks are way harder

## Slide 44
CS329Z: Engineering AI Agents
So what does real software work look like? Let’s look at a codebase:
(3) Real coding tasks are way harder
● Large API of features
● Complex dependency graph
● Extensive documentation
● Many maintainers, many more users
What are the challenges?
● Loooooong Context
● Identifying bugs, areas to edit
● Understanding function relationships
● Following code structure + style
● Diﬀerent solutions = diﬀerent implications
+ Many, many more!

## Slide 45
CS329Z: Engineering AI Agents
So what does real software work look like? A case study of OSS development:
(3) Real coding tasks are way harder

## Slide 46
CS329Z: Engineering AI Agents
Could we try converting these issue-PR pairs into a coding task?
(3) Real coding tasks are way harder
[Jimenez et al., 2023]

## Slide 47
CS329Z: Engineering AI Agents
Could we try converting these issue-PR pairs into a coding task?
(3) Real coding tasks are way harder

## Slide 48
CS329Z: Engineering AI Agents
Could we try converting these issue-PR pairs into a coding task?
(3) Real coding tasks are way harder

## Slide 49
CS329Z: Engineering AI Agents
Models really struggle at this task.
(3) Real coding tasks are way harder

## Slide 50
CS329Z: Engineering AI Agents
Evaluation Pt. 1 Summary
Where we started (2020)
● Models directly generate a program from a natural language prompt.
● We evaluate them on the semantic similarity between outputs and references.
Where we got to (2024)
● Models write and develop their solutions inside a terminal environment.
● We evaluate them on whether their outputs pass a set of hidden unit tests.

## Slide 51
CS329Z: Engineering AI Agents
LMs that Code: Agents

## Slide 52
CS329Z: Engineering AI Agents
Agents
Where we started (2020)
● Models directly generate a program from a natural language prompt.
● We evaluate them on the semantic similarity between outputs and references.
Where we got to (2024)
● Models write and develop their solutions inside a terminal environment.
● We evaluate them on whether their outputs pass a set of hidden unit tests.
Model performance is heavily inﬂuenced by how the model touches the 
environment. Can we design the scaﬀold middleware to improve performance?

## Slide 53
CS329Z: Engineering AI Agents
Agents
SWE-bench’s initial baselines were a RAG based system. Given an issue, use a 
spare retriever to identify relevant ﬁles, then have the model modify selected ﬁles.
CodeLlama-Python 7/13b
Llama 2 ﬁne-tuned on Code 
and Python
SWE-bench-train
● 37 repositories
● 19000 Issue-PR pairs
Llamao
● LoRA ﬁne-tuning
● Seqs up to 30K tokens
● Flash Attn. + Multi-GPU 
Sequence Processing
SWE-Llama 7b
SWE-Llama 13b

## Slide 54
CS329Z: Engineering AI Agents
Agents
Why can’t we just plug GPT-4 into the terminal?
Simplest approach:
1. LM provides bash actions
2. Standard output given back to LM.
But LMs struggle to make sense of raw 
terminal output.
Humans rely tools like bash, VSCode, 
and vim to build software
But, LMs can’t use them. Why?

## Slide 55
CS329Z: Engineering AI Agents
Agents
LMs diﬀer from humans and software users
● Take discrete steps in the environment
● Sensitive to noisy input
● Can’t rely on GUIs / visual information
● BUT, they could beneﬁt from many of the 
features that humans do

## Slide 56
CS329Z: Engineering AI Agents
Agents
Introducing SWE-agent: Let’s take the ReAct-based loop for coding introduced by 
InterCode, and apply it to SWE-bench!
[Yang et al., 2024]

## Slide 57
CS329Z: Engineering AI Agents
Agents
“Agent Computer Interface”, “Harness”, “Scaﬀold”, “Agent” ⇐ These terms refer to 
same thing, an interface facilitating how LMs interact with a terminal environment.
[Yang et al., 2024]

## Slide 58
CS329Z: Engineering AI Agents
Agents
Why didn’t vanilla InterCode (models give bash ⇒ get standard output) just work?

## Slide 59
CS329Z: Engineering AI Agents
Agents
Why didn’t vanilla InterCode (models give bash ⇒ get standard output) just work?

## Slide 60
CS329Z: Engineering AI Agents
Agents
LMs (Claude 3 Opus, GPT 4-Turbo) 
often exhibit “cascading” failures.
Early investigations around context 
management as an intervention to 
prevent such error modes.
Removing errant actions from the 
history seemed to help model 
performance.

## Slide 61
CS329Z: Engineering AI Agents
Agents
Performance improvements echo the boosts that InterCode surfaced for models.

## Slide 62
CS329Z: Engineering AI Agents
Agents
You can ablate the eﬀects of diﬀerence harness design choices.

## Slide 63
CS329Z: Engineering AI Agents
Agents
Analyzing agent trajectories surfaces interesting ﬁndings about model behavior.

## Slide 64
CS329Z: Engineering AI Agents
Agents
[2024 - now] An explosion of scaﬀold innovations soon followed. Scaﬀolds showed 
better performance, more cost eﬃcient, more advanced tools.
LLMStats

## Slide 65
CS329Z: Engineering AI Agents
In 2024 - early 2025, researchers continue to pursue both 
agent-based and workﬂow-based systems.
By mid 2025, essentially all AI coding systems
are agent based.

## Slide 66
CS329Z: Engineering AI Agents
Agents
AutoCodeRover (Zhang et al. 2024), remains a more RAG oriented approach, but 
heavily constrains the search

## Slide 67
CS329Z: Engineering AI Agents
Agents
OpenHands (Wang et al. 2024) is SWE-agent-esque, with a thorough study of a 
broader toolkit + more expansive evaluation. Coding agents = general agents?

## Slide 68
CS329Z: Engineering AI Agents
Agents
Agentless (Xia et al. 2024): Where SWE-agent lets the model decide every step, 
Agentless removes the decisions entirely (localize → repair → validate) and stays 
competitive at a fraction of the cost.

## Slide 69
CS329Z: Engineering AI Agents
Agents
SWE-search (Antoniades et al. 2024): Where SWE-agent commits to a single 
trajectory, SWE-Search explores many with tree search and backtracks from dead 
ends, spending more compute at test time for better results.

## Slide 70
CS329Z: Engineering AI Agents
Agents
mini-SWE-agent (Lieret et al. 2025): Where SWE-agent argued that LMs need a 
custom interface, mini-SWE-agent shows that once models are strong enough, 
about 100 lines of bash-only scaﬀold is enough. Back to InterCode!

## Slide 71
CS329Z: Engineering AI Agents
Agents
live-SWE-agent (Xia et al. 2025), built on top of mini-SWE-agent, shows that models 
can even start synthesizing their own tools on the ﬂy.

## Slide 72
CS329Z: Engineering AI Agents
Agents
[2024 - now] SWE-bench gains correlated with improved model capabilities. 
Companies emerged focusing on building strong scaﬀolds for agent capabilities

## Slide 73
CS329Z: Engineering AI Agents
Agents
Where we started (2024)
● Agent systems were still fairly workﬂow-oriented (RAG)
Where we got to (2025)
● Agentic systems are heavily ReAct oriented - the LM is in the driver seat
● As models become more capable, they need less babysitting (prompts, tools)
A co-evolution of scaﬀold innovations that models are then trained on steadily 
leads to highly performant models that can handle a variety of scaﬀolds.

## Slide 74
CS329Z: Engineering AI Agents
LMs that Code: Evaluation Pt. 2

## Slide 75
CS329Z: Engineering AI Agents
Evaluation Pt. 2
Evaluations and model capabilities have become symbiotic:
1. Evaluations identify realistic, diﬃcult tasks that existing models struggle with.
2. Create tasks with environments resembling these evaluations at scale.
3. Post-train LMs on these tasks.
4. Repeat.
We’ll review a series of evaluations that have been used by industry and academic 
researchers to gauge model performance across diﬀerent stretches of time.
Evals have generally sought to cover software tasks we aren’t tracking yet.

## Slide 76
CS329Z: Engineering AI Agents
Evaluation Pt. 2

## Slide 77
CS329Z: Engineering AI Agents
Evaluation Pt. 2
SWE-bench follow ups expanded language, repository, functionality coverage.

## Slide 78
CS329Z: Engineering AI Agents
Evaluation Pt. 2
Can we go beyond just editing GitHub repositories? Terminal-bench introduces 
task potpourri style evaluations: sets of 70-100 hand-curated + reviewed tasks.

## Slide 79
CS329Z: Engineering AI Agents
Evaluation Pt. 2
MLE-bench, PaperBench, and PostTrainBench represent another direction of 
benchmarks that have examined models’ ability to train models.
[Chan et al. 2024]; [Starace et al. 2025]; [Rank et al. 2026]

## Slide 80
CS329Z: Engineering AI Agents
Evaluation Pt. 2
Commit0, NL2Repo, and ProgramBench test writing a codebase from scratch.
[Zhao et al., 2024]
^ [Yang et 
al., 2026]
⇐ [Ding et 
al., 2025]

## Slide 81
CS329Z: Engineering AI Agents
Evaluation Pt. 2
CyBench, CyberGym focuses on cybersecurity tasks, such as capture-the-ﬂag.
[Zhang et al., 2025]
[Wang et al., 2025]

## Slide 82
CS329Z: Engineering AI Agents
Evaluation Pt. 2
SWE-sweep, SWEeper-bench puts the burden of ﬁnding bugs to ﬁx on the model.

## Slide 83
CS329Z: Engineering AI Agents
Summary

## Slide 84
CS329Z: Engineering AI Agents
Summary
● Early automatic programming systems were symbolic.
● Early neural approaches were inspired heavily by mid 2010s LM research.
● HumanEval introduced execution as a core evaluation principle.
● Intercode, SWE-bench series, SWE-agent introduced agentic coding.
● Evaluations and agents symbiotically evolve with one another. Harder evals ⇒ 
better agents, better models ⇒ Motivates harder evals.
● Terminal-bench series, DeepSWE, ProgramBench, SWE-sweep represent the 
latest evaluations that continue to push the frontier of coding capabilities.
