# CS329Z LECTURE09

- **Source URL:** https://web.stanford.edu/class/cs329z/slides/lecture09.pdf
- **Source PDF SHA-256:** `f2e56f94091f79d314f1e1650a30fc1c15f55059777fafdfa80bb5ba7f4b8606`
- **Pages:** 125

---

## Slide 1
Op#miza#on
Diyi Yang, Michael Ryan, John Yang
CS329Z: Engineering AI Agents

## Slide 2
CS329Z: Engineering AI Agents
•Guest Lecture next Monday! 
•Homework 2 releases next Monday. 
•Homework 1 due next Friday, Midway report is the following week.
Announcements

## Slide 3
CS329Z: Engineering AI Agents
Quick Poll: Which Prompt is best for PaLM 2-L-IT
A
B
C
[Math Problem]  Let’s think step by step.
[Math Problem]  Take a deep breath and work on 
this problem step-by-step.
[Math Problem]  Let’s combine our numerical 
command and clear thinking to quickly and 
accurately decipher the answer.
71.8%
74.5%
80.2%

## Slide 4
CS329Z: Engineering AI Agents
Op#miza#on enables us to specify 
intent through data and evals and 
improve our system. 
To d ay we  w i l l  b re a k  d ow n  
common op#miza#on algorithms 
and when to use them.

## Slide 5
CS329Z: Engineering AI Agents
Learning Objec#ves
•Iden#fy when to use opYmizaYon for AI systems. 
•Describe various common context/weight opYmizaYon algorithms. 
•Diﬀeren#ate Ymes to use each opYmizaYon strategy.

## Slide 6
CS329Z: Engineering AI Agents
Lecture Overview
•CondiYons for OpYmizaYon (5 minutes) 
•Context OpYmizaYon (25 minutes) 
•Weight OpYmizaYon (25 minutes) 
•OpYmizaYon with Agents (10 minutes) 
•Which Strategy to Use (10 minutes)

## Slide 7
CS329Z: Engineering AI Agents
CondiYons for OpYmizaYon
CondiYons Context/Prompt Weights Which to Use?Agents

## Slide 8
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
To opYmize an AI System you need all three!

## Slide 9
CS329Z: Engineering AI Agents
Is (Context) Op#miza#on Necessary?
•Do we really need to ﬁddle with prompts anymore? 
•Aren’t models going to just get beger with scale? 
•OpYmizaYon is useful for LAST MILE adaptaYon. 
•Once we know your exact sehng we can adapt to it. 
•Models oﬀer a great general soluYon, we can opYmize for the speciﬁcs.
Image Credit: https://msukhareva.substack.com/p/the-last-mile-problem

## Slide 10
CS329Z: Engineering AI Agents
When to Op#mize
•You have data and evals that suit your 
parYcular domain. 
•Examples and feedback can communicate 
requirements that are diﬃcult to express 
completely in a prompt/system 
•SomeYmes proper evals convey intent beger 
and you can tune the system to your evals. 
•The system has many complex components 
that are diﬃcult to tune manually.

## Slide 11
CS329Z: Engineering AI Agents
Beneﬁts of Op#miza#on
•Greater reliability: Reduce recurring errors and 
improve consistency across tasks. 
•Domain adapta#on: Improve performance on 
specialized tasks, workﬂows, and requirements. 
•Lower cost and latency: Maintain quality with smaller 
models, shorter prompts, or fewer tool calls. 
•Learning from experience: Turn successful trajectories 
and failure feedback into lasYng improvements. 
•Adaptability: Adjust behavior as models, tools, and 
task requirements change.

## Slide 12
CS329Z: Engineering AI Agents
Context OpYmizaYon
CondiYons Context/Prompt Weights Which to Use?Agents

## Slide 13
CS329Z: Engineering AI Agents
Fewshot OpYmizaYon

## Slide 14
CS329Z: Engineering AI Agents
Fewshot Promp#ng
Image Credit: https://arxiv.org/pdf/2005.14165

## Slide 15
CS329Z: Engineering AI Agents
Fantas#cally Ordered Prompts and Where to Find Them [Lu et al., 2022]
Image Credit: https://arxiv.org/pdf/2005.14165
Try a bunch of prompt orderings on the trainset and measure how this changes labels on 
the probing set.  InteresYngly we throw ignore the ground truth labels on the probing set.

## Slide 16
CS329Z: Engineering AI Agents
Fantas#cally Ordered Prompts and Where to Find Them [Lu et al., 2022]
the ending is universally panned
features mulYple endings
nice movie
quite hard to sit through
0
0
1
1
High Global Entropy
the ending is universally panned
features mulYple endings
nice movie
quite hard to sit through
0
0
0
0
Low Global Entropy

## Slide 17
CS329Z: Engineering AI Agents
Fantas#cally Ordered Prompts and Where to Find Them [Lu et al., 2022]
High Local Entropy Low Local Entropy
01
the ending is universally panned the ending is universally panned
01
Average over probe set
logprobs logprobs

## Slide 18
CS329Z: Engineering AI Agents
Fantas#cally Ordered Prompts and Where to Find Them [Lu et al., 2022]
Image Credit: https://arxiv.org/pdf/2005.14165
Using the probing set and measuring entropy approaches the oracle ordering accuracy 
(trying every ordering to ﬁnd the best on the devset)

## Slide 19
CS329Z: Engineering AI Agents
Bootstrap Reasoning
Image Credit: https://arxiv.org/pdf/2201.11903
We know Chain of Thought Reasoning is important… but labeled examples 
for few shot ooen do not come with reasoning.

## Slide 20
CS329Z: Engineering AI Agents
Bootstrap Reasoning: STaR [Zelikman et al., 2022]
Image Credit: https://arxiv.org/pdf/2203.14465
We can rejecYon sample our way to mining reasoning traces

## Slide 21
CS329Z: Engineering AI Agents
Bootstrap Reasoning: DSPy [Khaaab et al., 2023]
We don’t even need to ﬁne-tune; just rejecYon sample successful reasoning.
Input
 ModelReasoning
Output
Metric
Input
 ModelReasoning
Output
Metric
Keep
Discard
Then try out 
combina#ons on 
the devset to 
ﬁnd best 
performing 
fewshot 
examples.

## Slide 22
CS329Z: Engineering AI Agents
Bootstrap Reasoning: DSPy [Khaaab et al., 2023]
Image Credit: https://aclanthology.org/2024.emnlp-main.525.pdf
Table Credit: https://arxiv.org/pdf/2310.03714
Bootstrapping Reasoning/Outputs and then 
randomly searching on the trainset can be beaer 
than providing human reasoning or gold labels.

## Slide 23
CS329Z: Engineering AI Agents
ReﬂecYve OpYmizaYon

## Slide 24
CS329Z: Engineering AI Agents
Large Language Models as Op#mizers [Yang et al., 2024]
Image Credit: https://arxiv.org/pdf/2309.03409
Allow the LLM to see past 
instruc#ons and how performant 
they were, then ask the LLM to 
write a new instruc#on.

## Slide 25
CS329Z: Engineering AI Agents
Large Language Models as Op#mizers [Yang et al., 2024]
Image Credit: https://arxiv.org/pdf/2309.03409
IdenYﬁes interesYng strategies like “Take a deep breath…”

## Slide 26
CS329Z: Engineering AI Agents
MIPROv2 [Opsahl-Ong et al., 2024]
Image Credit: https://aclanthology.org/2024.emnlp-main.525.pdf
1.Bootstrap DemonstraYons (Reasoning/Output if the program is CoT) 
2.Propose InstrucYons based on ReﬂecYon 
3.Search the CombinaYons of InstrucYons and DemonstraYons
Let’s walk through an example!

## Slide 27
> Bootstrap Fewshot Genera#on
We run training examples several Ymes to collect successful 
traces of your program to use as few shot demonstraYons.

## Slide 28
> Bootstrap Fewshot Genera#on
def classify_iris(ptl_len, ptl_wid, sep_len, sep_wid): 
return (               
 )
LM Program

## Slide 29
> Bootstrap Fewshot Genera#on
def classify_iris(ptl_len, ptl_wid, sep_len, sep_wid): 
return (               
 )
LM ProgramTraining 
Input

## Slide 30
> Bootstrap Fewshot Genera#on
def classify_iris(ptl_len, ptl_wid, sep_len, sep_wid): 
return (               
 )
LM ProgramTraining 
Input Metric

## Slide 31
> Bootstrap Fewshot Genera#on
def classify_iris(ptl_len, ptl_wid, sep_len, sep_wid): 
return (               
 )
LM ProgramTraining 
Input Metric

## Slide 32
> Bootstrap Fewshot Genera#on
def classify_iris(ptl_len, ptl_wid, sep_len, sep_wid): 
return (               
 )
LM ProgramTraining 
Input
Species Prediction Rationale and Output
If the output scores poorly on the metric we discard the trace
Metric

## Slide 33
> Bootstrap Fewshot Genera#on
def classify_iris(ptl_len, ptl_wid, sep_len, sep_wid): 
return (               
 )
LM ProgramTraining 
Input
Species Prediction Rationale and Output
If the output scores highly on the metric we keep the trace
Metric

## Slide 34
> Bootstrap Fewshot Genera#on
petal_length: "1.4", 
petal_width: "0.2", 
sepal_length: "4.6", 
sepal_width: "3.2", 
rationale: “Let’s think step by step in order to predict 
the iris species. We know that the petal length is 1.4 cm, 
which is relatively short compared to the other species. 
The petal width is 0.2 cm, which is also relatively narrow. 
The sepal length is 4.6 cm, which is relatively long, and 
the sepal width is 3.2 cm, which is relatively wide. Based 
on these characteristics, we can conclude that the iris 
species is likely to be setosa.", 
answer: "setosa" 
. . .

## Slide 35
> Grounded Instruc#on Proposal with MIPROv2
We collect several details about your task to inform the 
prompt proposal LM.

## Slide 36
> Grounded Instruc#on Proposal with MIPROv2
1. Program-Aware Grounding

## Slide 37
> Grounded Instruc#on Proposal with MIPROv2
1. Program-Aware Grounding
def classify_iris(ptl_len, ptl_wid, sep_len, sep_wid): 
return (               
 )

## Slide 38
> Grounded Instruc#on Proposal with MIPROv2
1. Program-Aware Grounding
def classify_iris(ptl_len, ptl_wid, sep_len, sep_wid): 
return (               
 )
The task the program is designed to solve is classifying iris flowers into 
one of three species (setosa, versicolour, or virginica) based on the given 
dimensions of their petals and sepals. The program uses a language model to 
predict the species by reasoning through the provided dimensions.

## Slide 39
> Grounded Instruc#on Proposal with MIPROv2
2. Data-Aware Grounding
Sepal Length Sepal Width (cm)Pedal Length (cm)Pedal Width (cm) Species
5.1 3.5 1.4 0.2 Iris-setosa
6.3 2.3 4.4 1.3 Iris-versicolor
5.4 3.7 1.5 0.2 Iris-setosa
6.9 3.1 5.1 2.3 Iris-virginica
...

## Slide 40
> Grounded Instruc#on Proposal with MIPROv2
2. Data-Aware Grounding
Sepal Length Sepal Width (cm)Pedal Length (cm)Pedal Width (cm) Species
5.1 3.5 1.4 0.2 Iris-setosa
6.3 2.3 4.4 1.3 Iris-versicolor
...
The dataset appears to have three classes: setosa, versicolor, and 
virginica. Each of the classes has a distinct distribution on the 
petal_length and petal_width variables. However, the sepal_length and 
sepal_width variables appear to have less clear cut trends. Additionally, 
the species variable does not provide much additional information since it 
is a duplicate of the answer variable. --- 
Is this correct? Can I improve this? Please let me know if so.

## Slide 41
> Grounded Instruc#on Proposal with MIPROv2
def classify_iris(ptl_len, ptl_wid, sep_len, sep_wid): 
return (               
 )
classify_iris(5.1, 3.5, 1.4, 0.2) 
3. Successful Bootstrapped Program Traces
“versicolor”
classify_iris(5.1, 1.8, 5.9, 3.0) “verginica”

## Slide 42
> Grounded Instruc#on Proposal with MIPROv2
3. Successful Bootstrapped Program Traces
classify_iris(5.1, 1.8, 5.9, 3.0) “verginica”

## Slide 43
> Grounded Instruc#on Proposal with MIPROv2
3. Successful Bootstrapped Program Traces
classify_iris(5.1, 1.8, 5.9, 3.0) “verginica”
petal_length: 5.1  
petal_width: 1.8 
sepal_length: 5.9 
sepal_width: 3.0 
rationale: Let’s think step by step to produce the answer. We know that the 
petal length of 5.1 is relatively long compared to the setosa species, 
which typically has a petal length of around 4.8. The petal width of 1.8 is 
also slightly wider than the setosa species, which typically has a petal 
width of around 1.5. The sepal length and width are both relatively long 
compared to the setosa species. Therefore, based on these characteristics, 
we can conclude that the iris is likely to be either a versicolor or 
virginica. However, the sepal length of 5.9 and the sepal width of 3.0 are 
slightly more characteristic of the virginica species. Therefore, we can 
answer: virginia

## Slide 44
> Grounded Instruc#on Proposal with MIPROv2
4. PrompYng Tips
“Don’t be afraid to be creaYve”
“The instrucYon should include a high stakes 
scenario in which the LM must solve the task!”
“Provide the LM with a persona that is relevant to 
the task (ie. \"You are a …\")”
“Keep the instrucYon clear and concise.”
We only show one of these at a Yme.

## Slide 45
> Grounded Instruc#on Proposal with MIPROv2
</> Program Summary
Tips
Successful Traces
Data Summary
InstrucYons

## Slide 46
> Grounded Instruc#on Proposal with MIPROv2
InstrucYons

## Slide 47
> Grounded Instruc#on Proposal with MIPROv2
InstrucYons
Using the provided petal length, petal width, sepal length, and sepal 
width measurements in cm, predict the iris species accurately to save a 
critically endangered species from extinction.
Given the petal length, petal width, sepal length, and sepal width in 
centimeters, predict the species of the iris flower (setosa, versicolour, 
or virginica). Provide a step-by-step reasoning for your prediction based 
on the given measurements. 
Given the critical situation in which a rare species of iris is on the 
brink of extinction, predict the iris species based on the dimensions of 
the petals and sepals in order to save it from extinction. 
...

## Slide 48
> Op#mizing the Combina#on of Instruc#ons and Demonstra#ons in 
MIPROv2
Given our set of instrucYons and demonstraYons from the ﬁrst two 
steps we iteraYvely sample combinaYons to update our belief that a 
given instrucYon or demonstraYon is good using a bayesian surrogate 
model.

## Slide 49
> Op#mizing the Combina#on of Instruc#ons and Demonstra#ons in 
MIPROv2
Instruction 1 Demo Set 1
Instruction 2 Demo Set 2
Instruction 3 Demo Set 3
... ... 
Instruction N Demo Set N
Beliefs
Sample parameters for our program based on beliefs

## Slide 50
> Op#mizing the Combina#on of Instruc#ons and Demonstra#ons in 
MIPROv2
Instruction 1 Demo Set 1
Instruction 2 Demo Set 2
Instruction 3 Demo Set 3
... ... 
Instruction N Demo Set N
Beliefs
Sample parameters for our program based on beliefs

## Slide 51
> Op#mizing the Combina#on of Instruc#ons and Demonstra#ons in 
MIPROv2
Instruction 1
Demo Set 2

## Slide 52
> Op#mizing the Combina#on of Instruc#ons and Demonstra#ons in 
MIPROv2
Instruction 1 Demo Set 2
def classify_iris(ptl_len, ptl_wid, sep_len, sep_wid): 
return (               
 )
Slot parameters into the program

## Slide 53
def classify_iris(ptl_len, ptl_wid, sep_len, sep_wid): 
return (               
 )
> Op#mizing the Combina#on of Instruc#ons and Demonstra#ons in 
MIPROv2
Instruction 1 Demo Set 2
)
Slot parameters into the program

## Slide 54
> Op#mizing the Combina#on of Instruc#ons and Demonstra#ons in 
MIPROv2
Sample minibatch from training data
*Every few iteraYons we also do a full evaluaYon

## Slide 55
def classify_iris(ptl_len, ptl_wid, sep_len, sep_wid): 
return (               
 )
LM ProgramTraining 
Input Metric
Run the minibatch on the updated program
> Op#mizing the Combina#on of Instruc#ons and Demonstra#ons in 
MIPROv2

## Slide 56
Update beliefs based on mini batch results
Instruction 1 Demo Set 1
Instruction 2 Demo Set 2
Instruction 3 Demo Set 3
... ... 
Instruction N Demo Set N
Beliefs
> Op#mizing the Combina#on of Instruc#ons and Demonstra#ons in 
MIPROv2

## Slide 57
Update beliefs based on mini batch results
Instruction 1 Demo Set 1
Instruction 2 Demo Set 2
Instruction 3 Demo Set 3
... ... 
Instruction N Demo Set N
Beliefs
> Op#mizing the Combina#on of Instruc#ons and Demonstra#ons in 
MIPROv2

## Slide 58
Repeat num_batches Ymes, doing a full evaluaYon every 
few iteraYons
Instruction 1 Demo Set 1
Instruction 2 Demo Set 2
Instruction 3 Demo Set 3
... ... 
Instruction N Demo Set N
Beliefs
> Op#mizing the Combina#on of Instruc#ons and Demonstra#ons in 
MIPROv2

## Slide 59
Repeat num_batches Ymes, doing a full evaluaYon every 
few iteraYons
Instruction 1 Demo Set 1
Instruction 2 Demo Set 2
Instruction 3 Demo Set 3
... ... 
Instruction N Demo Set N
Beliefs
> Op#mizing the Combina#on of Instruc#ons and Demonstra#ons in 
MIPROv2

## Slide 60
Repeat num_batches Ymes, doing a full evaluaYon every 
few iteraYons
Instruction 1 Demo Set 1
Instruction 2 Demo Set 2
Instruction 3 Demo Set 3
... ... 
Instruction N Demo Set N
Beliefs
> Op#mizing the Combina#on of Instruc#ons and Demonstra#ons in 
MIPROv2

## Slide 61
Repeat num_batches Ymes, doing a full evaluaYon every 
few iteraYons
Instruction 1 Demo Set 1
Instruction 2 Demo Set 2
Instruction 3 Demo Set 3
... ... 
Instruction N Demo Set N
Beliefs
> Op#mizing the Combina#on of Instruc#ons and Demonstra#ons in 
MIPROv2

## Slide 62
Repeat num_batches Ymes, doing a full evaluaYon every 
few iteraYons
Instruction 1 Demo Set 1
Instruction 2
Demo Set 3
... ... 
Instruction N Demo Set N
Beliefs
Instruction 3
Demo Set 2
> Op#mizing the Combina#on of Instruc#ons and Demonstra#ons in 
MIPROv2

## Slide 63
Example OpYmized Module
“Given the petal and sepal dimensions in cm, predict the iris species.”
Given the critical situation in which a rare species of iris is on the brink 
of extinction, predict the iris species based on the dimensions of the 
petals and sepals in order to save it from extinction. 
— 
petal_length: "1.5",petal_width: "0.1",sepal_length: "5.2",sepal_width: 
"4.1", 
rationale: "predict the iris species. We know that the petal length is 1.5 
cm, which is relatively short compared to the other species. The petal width 
is 0.1 cm, which is also relatively narrow. The sepal length is 5.2 cm, 
which is relatively long, and the sepal width is 4.1 cm, which is also 
relatively wide. Based on these characteristics, we can conclude that the 
iris species is likely to be setosa.", 
answer: “setosa" 
—
> Op#mizing the Combina#on of Instruc#ons and Demonstra#ons in 
MIPROv2

## Slide 64
CS329Z: Engineering AI Agents
Feedback Gradients (TextGrad) [Yuksekgonul et al., 2024]
Have an LLM reﬂect on what can be improved about an output and propagate that 
feedback back through the prompts in the system.
Image Credit: https://arxiv.org/pdf/2406.07496

## Slide 65
CS329Z: Engineering AI Agents
Gene#c Pareto Prompt Evolu#on (GEPA) [Agrawal et al., 2026]
Image Credit: https://arxiv.org/pdf/2507.19457

## Slide 66
CS329Z: Engineering AI Agents
GEPA Example: PAPILLON [Siyan et al., 2025]
Image Credit: https://arxiv.org/pdf/2410.17127
Baseline Prompts from GEPA Paper (not the 
baseline prompts from the PAPILLON paper)
Given a private user query, create a privacy-preserving request for 
a powerful external LLM. 
The LLM may assist without learning private informaYon about the 
user.
1
Respond to a user query. 
For inspiraYon, we found a potenYally related request to a powerful 
external LLM and its response.
3

## Slide 67
CS329Z: Engineering AI Agents
GEPA Example
Image Credit: https://arxiv.org/pdf/2507.19457

## Slide 68
CS329Z: Engineering AI Agents
GEPA Results
Image Credit: https://arxiv.org/pdf/2507.19457
ReﬂecYve prompt evoluYon with GEPA outperforms baselines across tasks.

## Slide 69
CS329Z: Engineering AI Agents
Context Op#miza#on Summary
•Fewshot Op#miza#on: 
•Takeaway: Bootstrapping reasoning/output 
and searching for useful few shot examples 
is a strong pagern for prompt opYmizaYon.
•Reﬂec#ve Op#miza#on: 
•Takeaway: Running the task and reﬂecYng on what to change, then 
including that into the prompt is a strong pagern.  Evolving the prompt 
based on improvements to the Pareto fronYer also helps.

## Slide 70
CS329Z: Engineering AI Agents
Weight OpYmizaYon
CondiYons Context/Prompt Weights Which to Use?Agents

## Slide 71
CS329Z: Engineering AI Agents
Supervised Finetuning

## Slide 72
CS329Z: Engineering AI Agents
Cross Entropy Loss
For every token in 
the vocabulary
1 when this is the 
token in the data
0 when this is not the 
token in the data
log probability of that 
token
Recall:

## Slide 73
CS329Z: Engineering AI Agents
Recall:
Instruction Finetuning
Image Credit: https://arxiv.org/pdf/2210.11416

## Slide 74
CS329Z: Engineering AI Agents
SFT For Agents
•Rollout teacher on agenYc tasks. 
•Post-train student models on teacher 
completed tasks. 
•Focus on diversity of tasks and environments. 
•Student learns task execuYon.

## Slide 75
CS329Z: Engineering AI Agents
Have a teacher 
model perform the 
task and then train 
on the outputs.
Also possible to 
verify the output of 
the model 
somehow and train 
using rejecYon 
sampling.

## Slide 76
CS329Z: Engineering AI Agents
OpenThoughts-Agent [Raoof et al., 2026]
Image Credit: https://arxiv.org/pdf/2606.24855
Stay tuned for the Agent Data lectures!

## Slide 77
CS329Z: Engineering AI Agents
OpenThoughts-Agent [Raoof et al., 2026]
Image Credit: https://arxiv.org/pdf/2606.24855
Finetuning on rollouts from a strong teacher helps!

## Slide 78
CS329Z: Engineering AI Agents
FireAct [Chen et al., 2023]
Image Credit: https://arxiv.org/pdf/2310.05915
Finetune LLama2 on GPT-4 rollouts with various agent reasoning design paaerns
At inference #me allow the model to select how to reason.

## Slide 79
CS329Z: Engineering AI Agents
FireAct [Chen et al., 2023]
Image Credit: https://arxiv.org/pdf/2310.05915
Finetuning LLama2-13B on GPT-4 rollouts makes it 
a beaer agent than prompted GPT-3.5

## Slide 80
CS329Z: Engineering AI Agents
Reinforcement Learning

## Slide 81
CS329Z: Engineering AI Agents
RL For Agents
•Rollout student on agenYc tasks. 
•Reward the student for successfully 
compleYng the task. 
•Focus on varying environments and task 
complexity. 
•Veriﬁability is key.

## Slide 82
CS329Z: Engineering AI Agents
External reward 
veriﬁes if the task 
was completed 
successfully.
Run several Ymes 
within a group and 
several groups to a 
batch.

## Slide 83
CS329Z: Engineering AI Agents
 Image Credit: https://arxiv.org/pdf/2402.03300

## Slide 84
CS329Z: Engineering AI Agents
 Image Credit: https://arxiv.org/pdf/2402.03300
Generate an Output
KL per TokenOne reward for enYre output
Value per Token
Per token reward
Per token value
Generalized 
Advantage EsYmate: 
How useful is this 
token compared to 
other possible 
tokens?

## Slide 85
CS329Z: Engineering AI Agents
 Image Credit: https://arxiv.org/pdf/2402.03300
1. Four Models to keep in memory!

## Slide 86
CS329Z: Engineering AI Agents
 Image Credit: https://arxiv.org/pdf/2402.03300
1. Four Models to keep in memory!1. Four Models to keep in memory!
2. Two Models to train every step!

## Slide 87
CS329Z: Engineering AI Agents
 Image Credit: https://arxiv.org/pdf/2402.03300
1. Four Models to keep in memory!1. Four Models to keep in memory!
2. Two Models to train every step!2. Two Models to train every step!
3. Several (expensive) per token steps!

## Slide 88
CS329Z: Engineering AI Agents Image Credit: https://arxiv.org/pdf/2402.03300
Generate a Group of 
Outputs
Per Output Rewards
Token Level KL
Group 
Advantage

## Slide 89
CS329Z: Engineering AI Agents Image Credit: https://arxiv.org/pdf/2402.03300
1. Three Models to keep in memory!  Also “Reward Model” 
doesn’t have to be a model.

## Slide 90
CS329Z: Engineering AI Agents Image Credit: https://arxiv.org/pdf/2402.03300
1. Three Models to keep in memory!  Also “Reward Model” 
doesn’t have to be a model.
2. One Model to train every step!

## Slide 91
CS329Z: Engineering AI Agents Image Credit: https://arxiv.org/pdf/2402.03300
1. Three Models to keep in memory!  Also “Reward Model” 
doesn’t have to be a model.
2. One Model to train every step!
3. Only KL is per token, everything else is sequence level!
Token Level KL

## Slide 92
CS329Z: Engineering AI Agents Image Credit: https://arxiv.org/pdf/2402.03300
Advantage Calcula#on
Compute the z-score for each output reward!

## Slide 93
CS329Z: Engineering AI Agents Image Credit: https://arxiv.org/pdf/2402.03300
ExpectaYon over a prompt pulled from our dataset, and a 
group of sampled outputs for that prompt.
Avg over 
group Avg over 
tokens in 
response
How important is this 
token based on our 
new policy compared 
to our old
Advantage
Don’t deviate too far 
from reference
Don’t over update on 
any one token.

## Slide 94
CS329Z: Engineering AI Agents
Real World Example
Image Credit: https://arxiv.org/pdf/2501.12948

## Slide 95
CS329Z: Engineering AI Agents
GRPO vs PPO for DeepSeekR1
Image Credit: https://arxiv.org/pdf/2501.12948

## Slide 96
CS329Z: Engineering AI Agents
On-Policy DisYllaYon

## Slide 97
CS329Z: Engineering AI Agents
 Image Credit: https://thinkingmachines.ai/blog/on-policy-distillation/
It’s handy to get chess coaching on a game you actually 
played rather than a game you just observed.

## Slide 98
CS329Z: Engineering AI Agents Image Credit: https://thinkingmachines.ai/blog/on-policy-distillation/
SFT vs RL vs On Policy Dis#lla#on
RL
SFT
On Policy 
DisYllaYon

## Slide 99
CS329Z: Engineering AI Agents Image Credit: https://thinkingmachines.ai/blog/on-policy-distillation/
SFT vs RL vs On Policy Dis#lla#on

## Slide 100
CS329Z: Engineering AI Agents Image Credit: https://thinkingmachines.ai/blog/on-policy-distillation/
On Policy Dis#lla#on Loss
Student logprobs 
minus teacher 
logprobs for each 
token
Expectation over 
response sampled 
from policy

## Slide 101
CS329Z: Engineering AI Agents Image Credit: https://thinkingmachines.ai/blog/on-policy-distillation/
On Policy Dis#lla#on Example

## Slide 102
CS329Z: Engineering AI Agents Image Credit: https://thinkingmachines.ai/blog/on-policy-distillation/
Real Model Example

## Slide 103
CS329Z: Engineering AI Agents Image Credit: https://thinkingmachines.ai/blog/on-policy-distillation/
On Policy Dis#lla#on Results
On-policy disYllaYon was more eﬃcient and produced beger models than RL.

## Slide 104
CS329Z: Engineering AI Agents
Weight Op#miza#on Summary

## Slide 105
CS329Z: Engineering AI Agents
OpYmizaYon with Agents
CondiYons Context/Prompt Weights Which to Use?Agents

## Slide 106
CS329Z: Engineering AI Agents
Self Improvement

## Slide 107
CS329Z: Engineering AI Agents
Darwin Gödel Machine [Zhang et al., 2026]
Image Credit: https://arxiv.org/pdf/2505.22954
Select parents to self-modify proporYonally to performance and 
inversely proporYonal  to the number of children.

## Slide 108
CS329Z: Engineering AI Agents
Darwin Gödel Machine [Zhang et al., 2026]
Image Credit: https://arxiv.org/pdf/2505.22954

## Slide 109
CS329Z: Engineering AI Agents
Darwin Gödel Machine [Zhang et al., 2026]
Image Credit: https://arxiv.org/pdf/2505.22954
Both the self-improvement (parent modiﬁes itself rather than meta-agent) AND the 
exploraYon (returning to prior parents instead of always building on latest) were criYcal.

## Slide 110
CS329Z: Engineering AI Agents
Meta-Harness
Image Credit: https://arxiv.org/pdf/2603.28052
Allow a meta agent to see ALL prior experience and decide what to edit next.

## Slide 111
CS329Z: Engineering AI Agents
Meta-Harness
Image Credit: https://arxiv.org/pdf/2603.28052
Over Yme the meta-agent can use the context to build beger and beger harnesses 
for agents to solve domain-targeted problems.

## Slide 112
CS329Z: Engineering AI Agents
Auto Research (OpYmize Anything)

## Slide 113
CS329Z: Engineering AI Agents
Auto-Research
Image Credit: https://www.cerebras.ai/blog/how-to-stop-
your-autoresearch-loop-from-cheating
Give agent access to repository.  Let it brainstorm, write a change.  Run 
experiments to see if the change was posiYve.  If metrics improve, build upon 
it, otherwise reset.  Log the ﬁndings.

## Slide 114
CS329Z: Engineering AI Agents
Auto-Research Prompt
Image Credit: https://github.com/karpathy/autoresearch
…

## Slide 115
CS329Z: Engineering AI Agents
Auto-Research
Image Credit: https://github.com/karpathy/autoresearch

## Slide 116
CS329Z: Engineering AI Agents
Op#miza#on with Agents Summary
•Agents are relaYvely capable opYmizers. 
•Set them up in an environment where they 
can log results, ideate, and execute, and 
they are pregy good at opYmizing anything 
that runs on sooware. 
•The metric/evals becomes the most criYcal 
part to control.

## Slide 117
CS329Z: Engineering AI Agents
Which Strategy to Use
CondiYons Context/Prompt Weights Which to Use?Agents

## Slide 118
CS329Z: Engineering AI Agents
BeaerTogether [Soylu et al., 2024]
Image Credit: https://aclanthology.org/2024.emnlp-main.597.pdf
Some#mes it is best to op#mize the prompts, then the weights, then the prompts again.

## Slide 119
CS329Z: Engineering AI Agents
GEPA

...[truncated for lightweight repo digest; full PDF verified via SHA-256]...