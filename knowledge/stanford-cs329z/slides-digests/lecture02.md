# CS329Z LECTURE02

- **Source URL:** https://web.stanford.edu/class/cs329z/slides/lecture02.pdf
- **Source PDF SHA-256:** `2c0a2253011428b32fcb3663fd0a1a8259be1205ad52f62cd811457be01871c4`
- **Pages:** 176

---

## Slide 1
Diyi Yang, Michael Ryan, John Yang
LLMs for Builders
CS 329Z: Engineering AI Agents

## Slide 2
CS329Z: Engineering AI Agents
CS329Z: Engineering AI Agents
LLM 
Applications
LLM 
Adaptation
LLM 
Engineering
GPU Kernels
Pretraining
Architectures
Post-training
Distributed Compute
Scaling Laws
Finetuning
Chatbots
In-Context Learning
Agents
RAG
Learning from Feedback (RLHF/DPO)
LoRA
Distillation
The LLM Stack
CS336
CS224N
CS329Z
RLTokenizer
Agent Frameworks
Multi Agent
Agent Memory
Proactive Agents
Agent Evals
…Agent Design

## Slide 3
CS329Z: Engineering AI Agents
We are going to operate at the 
highest level of the LLM stack, but 
it is still important to understand a 
bit about how they work…
CS329Z: Engineering AI Agents

## Slide 4
CS329Z: Engineering AI Agents
Learning Objectives
•Understand and explain the core design decisions that go into training and 
inferencing modern Large Language Models (LLMs).
•Synthesize how these design decisions lead to limitations that impact the 
way in which applications leverage LLMs.

## Slide 5
CS329Z: Engineering AI Agents
Lecture Overview
•What is a Language Model? 
•Language Model Architecture 
•Training 
•Inference 
•LLMs for Agents

## Slide 6
CS329Z: Engineering AI Agents
What is a Language Model?
Language Models? Architecture Training Inference LLMs for Agents

## Slide 7
CS329Z: Engineering AI Agents
Probability of a 
sequence of tokensEqualsProduct from the ﬁrst to last token of the probability of the current token given the previous tokens

## Slide 8
CS329Z: Engineering AI Agents
class was about agents .
TheP(                     ) = 0.0377
The
TheP(                     |                  ) = 0.0001class
TheP(                     |                  ,                 ) = 0.0344classwas
…
TheP(                     |                  ,                 ,                ,                ,                )    0.0252class. was about agents
0.0377
0.0001
0.0344
…
x=
1.2e-17*in practice we typically take the sum of the log of the probabilities instead for numerical stability.

## Slide 9
CS329Z: Engineering AI Agents
This is a Language 
Model

## Slide 10
CS329Z: Engineering AI Agents
Generative vs. Discriminative 
Models

## Slide 11
CS329Z: Engineering AI Agents
Learn to Distinguish Classes Learn Distribution of Data
-Naive Bayes
-Diﬀusion models
-Logistic Regression
-SVM
E.g. E.g.
Image Credit: Akanksha Malhotra | medium.com

## Slide 12
CS329Z: Engineering AI Agents
Knowledge CheckAre Language Models that model the probability of a token sequence as shown below 
generative or discriminative?
This isn’t meant to be a trick question, but the notation here can make it tricky.

## Slide 13
CS329Z: Engineering AI Agents
LMs are generative, which means 
we can sample from them.

## Slide 14
CS329Z: Engineering AI Agents
Language Model Sampling

## Slide 15
CS329Z: Engineering AI Agents
class was aboutThe
to
as
the
a
two
“
time
three
getting
how

## Slide 16
CS329Z: Engineering AI Agents
was about
to
as
the
a
two
“
time
three
getting
how
P(               |               ,               ,               ,               ) = 0.3171 The classto was about
P(               |               ,               ,               ,               ) = 0.0491 The classas was about
P(               |               ,               ,               ,               ) = 0.036 The classthe was about
P(               |               ,               ,               ,               ) = 0.033 The classa was about
P(               |               ,               ,               ,               ) = 0.0147 The classtwo was about
P(               |               ,               ,               ,               ) = 0.0124The classhow was about
P(               |               ,               ,               ,               ) = 0.0101The classgetting was about
P(               |               ,               ,               ,               ) = 0.01 The classthree was about
P(               |               ,               ,               ,               ) = 0.0091 The classtime was about
P(               |               ,               ,               ,               ) = 0.0081 The class“ was about

## Slide 17
CS329Z: Engineering AI Agents
was about
to 0.3171 
as 0.0491 
the 0.036 
a 0.033 
two 0.0147 
how 0.0124
getting 0.0101
three 0.01 
time 0.0091 
“ 0.0081

## Slide 18
CS329Z: Engineering AI Agents
was about to
be
begin
go
start
get
graduate
end
take
enter
become
0.1501
0.0855 
0.0627
0.0496 
0.0390
0.0342
0.0313
0.0220 
0.0192 
0.0180 
We don’t always have to pick the most 
likely next token.  There are diﬀerent 
sampling (decoding) strategies.
•Greedy
•Nucleus (top p)
•Top k
•…

## Slide 19
CS329Z: Engineering AI Agents
class was aboutThe to begin .

## Slide 20
CS329Z: Engineering AI Agents
Temperature
Image Credit: https://towardsdatascience.com/
decoding-the-temperature-parameter-in-llms/ 
Divide all the 
probabilities by 
some temperature T 
and then renormalize 
to sum to 1.

## Slide 21
CS329Z: Engineering AI Agents
Beam Search
Image Credit: https://medium.com/@chawthirisan/
beam-search-navigating-possibilities-with-controlled-
exploration-dde901e9baa7

## Slide 22
CS329Z: Engineering AI Agents
Considerations for Sampling
•Each Sampling Strategy has diﬀerent tradeoﬀs
•Temperature and Top-p/Top-k help with diversity
•The strategy you use may depend on your task
•Math/Code are more predictable (lower temperature)
•Creative Writing may beneﬁt from higher diversity
•Your strategy also depends on your budget (beam search has higher time and 
memory complexity)

## Slide 23
CS329Z: Engineering AI Agents
Further Reading
•Decoding Strategies in Large Language Models: https://huggingface.co/
blog/mlabonne/decoding-strategies 
•Tokenizers: https://huggingface.co/learn/llm-course/en/chapter2/4 
•Generative Models: https://deepgenerativemodels.github.io/notes/
introduction/

## Slide 24
CS329Z: Engineering AI Agents
Language Model Architecture
Language Models? Architecture Training Inference LLMs for Agents

## Slide 25
CS329Z: Engineering AI Agents
A brief history of Language Model Architectures
•N-gram Models (Pre 2010s)
•First Neural Language Model (2003) 
•Recurrent Neural Network Language Models (2010)
•Long Short Term Memory (Invented 1997 & popularized for LMs 2014)

## Slide 26
CS329Z: Engineering AI Agents
Transformers
Figure Credit: DeltaNet Explained (Part III) | 
Songlin Yang

## Slide 27
CS329Z: Engineering AI Agents
Transformers: Attention Is All You Need (2017)Ashish Vaswani, Noam Shazeer, Niki Parmar, Jakob Uszkoreit, Llion Jones, Aidan N. Gomez, Lukasz Kaiser, Illia Polosukhin
Image Credit: Attention Is All You Need
Decoder
Encoder

## Slide 28
CS329Z: Engineering AI Agents
Decoder-only Transformer
wasclass aboutThe

## Slide 29
CS329Z: Engineering AI Agents
Decoder-only Transformer
wasclass aboutThe
… … … …
Embedding

## Slide 30
CS329Z: Engineering AI Agents
Decoder-only Transformer
wasclass aboutThe
… … … …… + … + … +
… … … …
… +
Positional 
Embedding

## Slide 31
CS329Z: Engineering AI Agents
Decoder-only Transformer
wasclass aboutThe
… … … …… + … + … +
… … … …
… +
…
…
…
…

## Slide 32
CS329Z: Engineering AI Agents
If you get lost here much of the rest of the lecture will be 
very confusing!
Important!  Pay Close Attention Here!

## Slide 33
CS329Z: Engineering AI Agents
wasclass aboutThe
… … … …… + … + … +
… … … …
… +
…
…
…
…
Attention 
Layer

## Slide 34
CS329Z: Engineering AI Agents
wasclass aboutThe
… … … …… + … + … +
… … … …
… +
…
…
…
…
Layer Norm( )
Attention 
Layer

## Slide 35
CS329Z: Engineering AI Agents
Attention 
Layer
wasclass aboutThe
… … … …
+
… + … + … +
… … … …
Layer Norm( )
WQ WK WV
Q VKT
+ +
… +
Matrix 
Multiply to 
obtain Q, K, V 
activations
…
…
…
…

## Slide 36
CS329Z: Engineering AI Agents
Attention 
Layer
wasclass aboutThe
… … … …
+
… + … + … +
… … … …
Layer Norm( )
WQ WK WV
Q VKT
+ +
X
… +
…
…
…
…

## Slide 37
CS329Z: Engineering AI Agents
Attention 
Layer
wasclass aboutThe
… … … …
+
… + … + … +
… … … …
Layer Norm( )
WQ WK WV
Q VKT
+ +
X
… +
Causal 
Attention 
Mask
…
…
…
…

## Slide 38
CS329Z: Engineering AI Agents
Attention 
Layer
wasclass aboutThe
… … … …
+
… + … + … +
… … … …
Layer Norm( )
WQ WK WV
Q VKT
+ +
X
… +
)÷(
…
…
…
…

## Slide 39
CS329Z: Engineering AI Agents
Attention 
Layer
wasclass aboutThe
… … … …
+
… + … + … +
… … … …
Layer Norm( )
WQ WK WV
Q VKT
+ +
X
… +
)÷(
Softmax( )=
…
…
…
…

## Slide 40
CS329Z: Engineering AI Agents
Attention 
Layer
wasclass aboutThe
… … … …
+
… + … + … +
… … … …
Layer Norm( )
WQ WK WV
Q VKT
+ +
X
… +
)÷(
Softmax( )= X
…
…
…
…

## Slide 41
CS329Z: Engineering AI Agents
)=
Attention 
Layer
wasclass aboutThe
… … … …
+
… + … + … +
… … … …
Layer Norm( )
WQ WK WV
Q VKT
… +
+ +
WO
…
…
…
…
X
X÷
… +
Softmax(
Matrix 
Multiply to 
project back 
to model 
dimensions
…
…
…
…

## Slide 42
CS329Z: Engineering AI Agents
)=
Attention 
Layer
wasclass aboutThe
… … … …
+
… + … + … +
… … … …
Layer Norm( )
WQ WK WV
Q VKT
… +
+ +
WO
…
…
…
…
X
X÷
… +
Softmax(
+
Residual 
Connection
…
…
…
…

## Slide 43
CS329Z: Engineering AI Agents
)=
Attention 
Layer
wasclass aboutThe
… … … …
+
… + … + … +
… … … …
Layer Norm( )
WQ WK WV
Q VKT
… +
+ +
WO
…
…
…
…
X
X÷
… +
Softmax(
+
Multi-Head  
Attention  
Layer
…
…
…
…

## Slide 44
CS329Z: Engineering AI Agents
)=
wasclass aboutThe
… … … …
+
… + … + … +
… … … …
Layer Norm( )
WQ WK WV
Q VKT
+ +
X
X÷
… +
Softmax(
Multi-Head  
Attention  
Layer
1. Multiple 
Weight 
Matrices
…
…
…
…

## Slide 45
CS329Z: Engineering AI Agents
Multi-Head  
Attention  
Layer
wasclass aboutThe
… … … …
+
… + … + … +
… … … …
Layer Norm( )
WQ WK WV
Q VKT
+ +
X
X÷dk)=
… +
WQWQ WKWK WVWV
++ ++ ++
÷dk)=Softmax( ÷.   
)=
1. Multiple 
Weight 
Matrices
…
…
…
…

## Slide 46
CS329Z: Engineering AI Agents
Multi-Head  
Attention  
Layer
wasclass aboutThe
… … … …
+
… + … + … +
… … … …
Layer Norm( )
WQ WK WV
Q VKT
+ +
X
X÷dk)=
… +
WQWQ WKWK WVWV
++ ++ ++
÷dk)=Softmax( ÷.   
)=
1. Multiple 
Weight 
Matrices
2. Concatenate 
Attention 
Outputs
…
…
…
…

## Slide 47
CS329Z: Engineering AI Agents
Multi-Head  
Attention  
Layer
wasclass aboutThe
… … … …
+
… + … + … +
… … … …
Layer Norm( )
WQ WK WV
Q VKT
… +
+ +
WO
…
…
…
…
X
X÷dk)=
… +
WQWQ WKWK WVWV
++ ++ ++
÷dk)=Softmax( ÷.   
+
)=
1. Multiple 
Weight 
Matrices
2. Concatenate 
Attention 
Outputs
3. Bigger 
Projection Matrix
…
…
…
…

## Slide 48
CS329Z: Engineering AI Agents
Multi-Head  
Attention  
Layer
wasclass aboutThe
… … … …
+
… + … + … +
… … … …
Layer Norm( )
WQ WK WV
Q VKT
… +
+ +
WO
…
…
…
…
X
X÷dk)=
… +
WQWQ WKWK WVWV
++ ++ ++
÷dk)=Softmax( ÷.   
+
)=
…
…
…
…

## Slide 49
CS329Z: Engineering AI Agents
Decoder-only 
Transformer
wasclass aboutThe
… … … …… + … + … +
… … … …
Layer Norm( )
… +
…
…
…
…
…
…
…
…

## Slide 50
CS329Z: Engineering AI Agents
Decoder-only 
Transformer
wasclass aboutThe
… … … …… + … + … +
… … … …
Layer Norm( )
… +
Multi-head, Causal 
Self-Attention Layer
…
…
…
…
…
…
…
…

## Slide 51
CS329Z: Engineering AI Agents
Decoder-only 
Transformer
wasclass aboutThe
… … … …… + … + … +
… … … …
Layer Norm( )
… +
Multi-head, Causal 
Self-Attention Layer
…
…
…
…
Layer Norm( )
…
…
…
…

## Slide 52
CS329Z: Engineering AI Agents
Decoder-only 
Transformer
wasclass aboutThe
… … … …… + … + … +
… … … …
Layer Norm( )
… +
Multi-head, Causal 
Self-Attention Layer
…
…
…
…
Layer Norm( )
+
…
…
…
…

## Slide 53
CS329Z: Engineering AI Agents
Decoder-only 
Transformer
wasclass aboutThe
… … … …… + … + … +
… … … …
Layer Norm( )
… +
Multi-head, Causal 
Self-Attention Layer
…
…
…
…
Layer Norm( )
+
Feed Forward
…
…
…
…
…
…
…
…

## Slide 54
CS329Z: Engineering AI Agents
Decoder-only 
Transformer
wasclass aboutThe
… … … …… + … + … +
… … … …
Layer Norm( )
… +
Multi-head, Causal 
Self-Attention Layer
…
…
…
…
Layer Norm( )
+
Feed Forward
…
…
…
…
+
…
…
…
…

## Slide 55
CS329Z: Engineering AI Agents
…
…
…
…
Decoder-only 
Transformer
wasclass aboutThe
… … … …… + … + … +
… … … …
Layer Norm( )
… +
…
…
…
…

## Slide 56
CS329Z: Engineering AI Agents
Decoder-only 
Transformer
wasclass aboutThe
… … … …… + … + … +
… … … …
Layer Norm( )
… +
Transformer 
Block
x N
…
…
…
…
…
…
…
…

## Slide 57
CS329Z: Engineering AI Agents
Decoder-only 
Transformer
wasclass aboutThe
… … … …… + … + … +
… … … …
Layer Norm( )
… +
Transformer 
Block
x N
…
…
…
…
Layer Norm( )
LM Head
…
…
…
…

## Slide 58
CS329Z: Engineering AI Agents
Decoder-only 
Transformer
wasclass aboutThe
… … … …… + … + … +
… … … …
Layer Norm( )
… +
Transformer 
Block
x N
…
…
…
…
Layer Norm( )
LM Head
…
…
…
…
…
…
…
…

## Slide 59
CS329Z: Engineering AI Agents
Decoder-only 
Transformer
wasclass aboutThe
… … … …… + … + … +
… … … …
Layer Norm( )
… +
Transformer 
Block
x N
…
…
…
…
Layer Norm( )
LM Head
…
…
…
…
Softmax( )
…
…
…
…

## Slide 60
CS329Z: Engineering AI Agents
wasclass aboutThe
… … … …… + … + … +
… … … …
Layer Norm( )
… +
Transformer 
Block
x N
…
…
…
…
Layer Norm( )
LM Head
…
…
…
…
Softmax( )
…Softmax( )…Softmax( ) …Softmax( )…Softmax( )
…
…
…
…

## Slide 61
CS329Z: Engineering AI Agents
Attention vs Recurrence
Table Credit: Attention Is All You Need
O(1) Sequential Operations is a huge deal for parallel training on GPUs!
O(n²) Sequence length means long context becomes expensive.

## Slide 62
CS329Z: Engineering AI Agents
Transformers were better and cheaper
Table Credit: Attention Is All You Need

## Slide 63
CS329Z: Engineering AI Agents
Linear Attention
Figure Credit: DeltaNet Explained (Part III) | 
Songlin Yang

## Slide 64
CS329Z: Engineering AI Agents
)=
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
… +
+ +
WO
…
X
X÷
… +
Softmax(
+
…
Attention 
Layer
Linear 
Attention

## Slide 65
CS329Z: Engineering AI Agents
)=
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
… +
+ +
WO
…
X
X÷
… +
Softmax(
+
…
Linear 
Attention

## Slide 66
CS329Z: Engineering AI Agents
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
… +
+ +
WO
…
X
X
… +
+
…
Linear 
Attention
“Drop Softmax”

## Slide 67
CS329Z: Engineering AI Agents
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
… +
+ +
WO
…
X
X
… +
+
…
Linear 
Attention
“Drop Softmax”
Everything here is 
now linear!
We can change the 
associativity.
Let’s Multiply K and 
V instead.

## Slide 68
CS329Z: Engineering AI Agents
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
+ +
… +
…
Linear 
Attention

## Slide 69
CS329Z: Engineering AI Agents
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
+ +
… +
…
Linear 
Attention
X
S1

## Slide 70
CS329Z: Engineering AI Agents
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
+ +
… +
…
Linear 
Attention
X
S1 X

## Slide 71
CS329Z: Engineering AI Agents
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
+ +
… +
…
Linear 
Attention 
X
S1 X
…+
WO
…
+

## Slide 72
CS329Z: Engineering AI Agents
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
+ +
… +
…
Linear 
Attention 
Update 
Rule X
S1 X
…+
WO
…
+

## Slide 73
CS329Z: Engineering AI Agents
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
+ +
… +
Linear 
Attention 
Update 
Rule X
S1 X
…+
WO
+
Clear 
Unimportant 
Memory

## Slide 74
CS329Z: Engineering AI Agents
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
+ +
… +
Linear 
Attention 
Update 
Rule X
S1 X
…+
WO
+
Save the state

## Slide 75
CS329Z: Engineering AI Agents
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
+ +
… +
Linear 
Attention 
Update 
Rule X
X
…+
WO
+
S1
classThe
…… +
…
…

## Slide 76
CS329Z: Engineering AI Agents
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
+ +
… +
Linear 
Attention 
Update 
Rule X
X
…+
WO
+
S1
classThe
…… +
…
…

## Slide 77
CS329Z: Engineering AI Agents
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
+ +
… +
Linear 
Attention 
Update 
Rule X
X
…+
WO
+
S1
classThe
…… +
…
…

## Slide 78
CS329Z: Engineering AI Agents
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
+ +
… +
Linear 
Attention 
Update 
Rule X
X
…+
WO
++
S1
classThe
…… +
…
…
S2
+

## Slide 79
CS329Z: Engineering AI Agents
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
+ +
… +
Linear 
Attention 
Update 
Rule X
X
…+
WO
++
S1
classThe
…… +
…
…
S2
+
…

## Slide 80
CS329Z: Engineering AI Agents
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
+ +
… +
Linear 
Attention 
Update 
Rule X
X
…+
WO
+
Clear 
Unimportant 
Memory
S2
class
…… +
…

## Slide 81
CS329Z: Engineering AI Agents
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
+ +
… +
Linear 
Attention 
Update 
Rule X
X
…+
WO
++
S2
classThe
…… +
…
S3
+
…
was
…… +
…
…

## Slide 82
CS329Z: Engineering AI Agents
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
+ +
… +
Linear 
Attention 
Update 
Rule X
X
…+
WO
++
S3
classThe
…… +
…
S4
+
…
was
…… +
…
…
about
…… +
…

## Slide 83
CS329Z: Engineering AI Agents
Linear Attention is way faster and has a better memory footprint
Figure Credit: Transformers are RNNs Fast 
Autoregressive Transformers with Linear Attention

## Slide 84
CS329Z: Engineering AI Agents
However… it struggles more with longer context
Figure Credit: RULER: What’s the Real Context 
Size of Your Long-Context Language Models?

## Slide 85
CS329Z: Engineering AI Agents
A Note about Context Length
Nothing the Transformer or Linear Attention enforced a strict context length…
except the way the model processes positional embeddings.
In practice we need the model to learn to use the positional embeddings so we are 
limited to the context length that we trained the model with.

## Slide 86
CS329Z: Engineering AI Agents
Bringing it together
Figure Credit: DeltaNet Explained (Part III) | 
Songlin Yang

## Slide 87
CS329Z: Engineering AI Agents
Full Softmax Attention vs Linear Attention
Full Softmax Attention Linear Attention
- O(n²) in context length - O(n) in context length
-All tokens can refer back to all 
prior tokens
-Helps long context
-New tokens interact with a 
compressed state representation
-Harder for long context
- KV Cache (memory) grows O(n) - State representation uses 
constant memory

## Slide 88
CS329Z: Engineering AI Agents
In practice people mix global and linear attention
Figure Credit: DeltaNet Explained (Part III) | 
Songlin Yang

## Slide 89
CS329Z: Engineering AI Agents
In practice people mix global and linear attention
Figure Credit: DeltaNet Explained (Part III) | 
Songlin Yang

## Slide 90
CS329Z: Engineering AI Agents
Kimi K3
Figure Credit:  Kimi K3: Open Frontier 
Intelligence | arxiv 2607.24653 
Feed Forward
Feed Forward
Multi-Head 
(Latent) Attention
Linear Attention

## Slide 91
CS329Z: Engineering AI Agents
Why does all of this matter for agents?
•Agents can deal with extremely long contexts
•Inference eﬃciency is a design consideration in building agentic systems
•Knowing the underlying model architectures can help you select the right 
model for your agentic application
•Developing the harness and scaﬀolding around your particular model’s 
strengths and weaknesses will make you a better agent engineer!

## Slide 92
CS329Z: Engineering AI Agents
LLM Training
Language Models? Architecture Training Inference LLMs for Agents

## Slide 93
CS329Z: Engineering AI Agents
Deﬁning the Loss

## Slide 94
CS329Z: Engineering AI Agents
The class was about how 
agents work, and how to 
build AI systems that use 
tools, retrieve information, 
and carry out tasks across 
multiple steps…
Training Data (Example)
Engineering

## Slide 95
CS329Z: Engineering AI Agents
class was aboutThe
to
as
the
a
two
“
time
three
getting
how

## Slide 96
CS329Z: Engineering AI Agents
about
to
as
the
a
two
“
time
three
getting
how
0.3171 
0.0491 
0.036 
0.033 
0.0147 
0.0124
0.0101
0.01 
0.0091 
0.0081 
The class was about 
how agents work…

## Slide 97
CS329Z: Engineering AI Agents
about
to
as
the
a
two
“
time
three
getting
how
0.3171 
0.0491 
0.036 
0.033 
0.0147 
0.0124
0.0101
0.01 
0.0091 
0.0081 
The class was about 
how agents work…

## Slide 98
CS329Z: Engineering AI Agents
about
how 0.0124
The class was about 
how agents work…

## Slide 99
CS329Z: Engineering AI Agents
about
how 0.0124
The class was about 
how agents work…
Loss = - log(0.0124) =1.907

## Slide 100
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

## Slide 101
CS329Z: Engineering AI Agents
Pretraining

## Slide 102
CS329Z: Engineering AI Agents
Data
HTML
Text 
Extraction
 Deduplication
Lang ID
Final Training 
Data
Rule-Based 
Filters
Quality 
Filters

## Slide 103
CS329Z: Engineering AI Agents
Data
Image Credit: DataComp-LM: In Search of the 
Next Generation of Training Sets for Language 
Models. arXiv:2406.11794.

## Slide 104
CS329Z: Engineering AI Agents
Data
Image Credit: Nemotron-CC-Math: A 133 Billion-
Token-Scale High Quality Math Pretraining 
Dataset. arXiv:2508.15096

## Slide 105
CS329Z: Engineering AI Agents
AnimeSuki Forum (
-   Suggestions (
-   -   trying something new (
tedybearsoka 2013-06-27 00:21
trying something new
anybody know of a hacking anime. ide like it to involve a person who is a legendary hacker or 
something like that.the only other thing is can the anime be dubbed (well actually ide prefer it to be 
dubbed) :)
SeijiSensei 2013-06-27 08:07
Watch the movie Summer Wars. It's been dubbed by Funimation.
All the kids in the extraordinary Dennou Coil are hackers of varying skills. It's only subtitled, though.
Shirow Masamune's Real Drive also has hacking, but it's presented in an very unconventional way. 
Also subtitled.
Of course, there's always the .hack series based on the video game franchise. It was dubbed by 
It's 7 a.m. at the Culinary Institute of America at Greystone. Chef John Diﬁlippo is in front of his 
baking and pastry class, explaining the diﬀerence between a pie and a tart. “This is not a pie, it’s a 
tart,” he tells the students, who are surprisingly alert and maybe even a little hyper for so early in the 
morning. They lean forward in their seats. “A tart is more reﬁned than a pie, while a pie is more rustic,” 
he tells them. RECIPE: Pear ...
Register to view this Article
Why Register for FREE?
Already registered? here.
Next: , Previous: DTIME, Up: Intrinsic Procedures
8.48 EOSHIFT — End-oﬀ shift function
EOSHIFT(ARRAY, SHIFT[,BOUNDARY, DIM]) performs an end-oﬀ shift on elements of ARRAY along 
the dimension of DIM. If DIM is omitted it is taken to be 1. DIM is a scaler of type INTEGER in the 
range of 1 /leq DIM /leq n) where n is the rank of ARRAY. If the rank of ARRAY is one, then all 
elements of ARRAY are shifted by SHIFT places. If rank is greater than one, then all complete rank 
one sections of ARRAY along the given dimension are shifted. Elements shifted out one end of each 
rank one section are dropped. If BOUNDARY is present then the corresponding value of from 
BOUNDARY is copied back in the other end. If BOUNDARY is not present then the following are 
copied in depending on the type of ARRAY.
Array Type Boundary Value
Numeric 0 of the type and kind of ARRAY.
Logical .FALSE..
Character(len) len blanks.
Data
Engineering
Examples of Data from DCLM

## Slide 106
CS329Z: Engineering AI Agents
Data
Image Credit: The Pile: An 800GB Dataset of Diverse 
Text for Language Modeling. arXiv: 2101.00027

## Slide 107
CS329Z: Engineering AI Agents
Data Mixing
Image Credit: Olmix: A Framework for Data 
MixingThroughout LM Development | arxiv 2602.12237

## Slide 108
CS329Z: Engineering AI Agents
Midtraining
Engineering

## Slide 109
CS329Z: Engineering AI AgentsEngineering
Change your data mix to be focused more 
on your target domains (math, code, etc)
Image Credit: Curating 25 Trillion Tokens for LLM 
Pretraining | https://openathena.ai

## Slide 110
CS329Z: Engineering AI AgentsEngineering Image Credit: The Finetuner's Fallacy: When to Pretrain with Your Finetuning Data.  arxiv 2603.16177
Mixing in more of your target domain data 
into “pretraining” tends to help

## Slide 111
CS329Z: Engineering AI AgentsEngineering
 Image Credit: Midtraining Bridges Pretraining and 
Posttraining Distributions.  arxiv 2510.14865

## Slide 112
CS329Z: Engineering AI Agents
Posttraining

## Slide 113
CS329Z: Engineering AI Agents
Instruction Finetuning
Image Credit: Scaling Instruction-Finetuned 
Language Models.  arxiv 2210.11416

## Slide 114
CS329Z: Engineering AI Agents
Learning from Human Preferences
Image Credit: Training language models to follow 
instructions with human feedback.  arxiv 2203.02155

## Slide 115
CS329Z: Engineering AI Agents
Problems with Human Feedback
Slide inspiration: CS329X
•Human annotators can be unreliable
•Everyone has diﬀerent preferences
•Leads to bad incentives for model optimization (sycophancy, 
authoritativeness)
•The data itself can be sourced unethically

## Slide 116
CS329Z: Engineering AI Agents
Reinforcement Learning with Veriﬁable 
Rewards (RLVR)
•Make the reward veriﬁable
•Great for math and code!
•Need to be careful about the veriﬁer 
design
Veriﬁable Rewards
-Unit Tests 
-Lean Proof 
-Exact Match 
-System state 
-…
Image Credit: DeepSeekMath: Pushing the Limits of Mathematical 
Reasoning in Open Language Models | arxiv 2402.03300

## Slide 117
CS329Z: Engineering AI Agents
Agent-Speciﬁc Training (E.g. SWE-Smith)
Image Credit: SWE-smith: Scaling Data for Software 
Engineering Agents | arxiv 2504.21798

## Slide 118
CS329Z: Engineering AI Agents
SWE-Smith
Image Credit: SWE-smith: Scaling Data for Software 
Engineering Agents | arxiv 2504.21798

## Slide 119
CS329Z: Engineering AI Agents
LLM Inference
Language Models? Architecture Training Inference LLMs for Agents

## Slide 120
CS329Z: Engineering AI Agents
Preﬁll and Decode

## Slide 121
CS329Z: Engineering AI Agents
GPUs
Image Credit: https://developer.nvidia.com/blog/cuda-
refresher-reviewing-the-origins-of-gpu-computing/

## Slide 122
CS329Z: Engineering AI Agents
Rooﬂine Performance Model
Image Credit: https://docs.nersc.gov/tools/
performance/rooﬂine/

## Slide 123
CS329Z: Engineering AI Agents
Preﬁll and Decode
Image Credit: https://huggingface.co/blog/tngtech/llm-
performance-preﬁll-decode-concurrent-requests

## Slide 124
CS329Z: Engineering AI Agents
)=
Preﬁll
wasclass aboutThe
… … … …
+
… + … + … +
… … … …
Layer Norm( )
WQ WK WV
Q VKT
… +
+ +
WO
…
…
…
…
X
X÷
… +
Softmax(
+
…
…
…
…

## Slide 125
CS329Z: Engineering AI Agents
)=
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
… +
+ +
WO
…
X
X÷
… +
Softmax(
+
…
Decode

## Slide 126
CS329Z: Engineering AI Agents
)=
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
… +
+ +
WO
X
X÷
… +
Softmax(
+
Clear 
Unimportant 
Memory
Decode

## Slide 127
CS329Z: Engineering AI Agents
)=
classThe
… …
+
… +
… …
Layer Norm( )
WQ WK WV
Q VKT
… +
+ +
WO
…
X
X÷
… +
Softmax(
+
…
Decode

## Slide 128
CS329Z: Engineering AI Agents
)=
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
… +
+ +
WO
X
X÷
… +
Softmax(
+
Clear 
Unimportant 
Memory
class
…… +
…
Decode

## Slide 129
CS329Z: Engineering AI Agents
)=
wasclassThe
… … …
+
… + … +
… … …
Layer Norm( )
WQ WK WV
Q VKT
… +
+ +
WO…
X
X÷
… +
Softmax(
+
…
Decode

## Slide 130
CS329Z: Engineering AI Agents
)=
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
… +
+ +
WO
X
X÷
… +
Softmax(
+
Clear 
Unimportant 
Memory
class
…… +
…
was
…… +
…
Decode

## Slide 131
CS329Z: Engineering AI Agents
)=
wasclass aboutThe
… … … …
+
… + … + … +
… … … …
Layer Norm( )
WQ WK WV
Q VKT
… +
+ +
WO
…
X
X÷
… +
Softmax(
+
…
Decode

## Slide 132
CS329Z: Engineering AI Agents
)=
The
…
+
…
Layer Norm( )
WQ WK WV
Q VKT
… +
+ +
WO
X
X÷
… +
Softmax(
+
Clear 
Unimportant 
Memory
wasclass aboutThe
… … …… + … + … +
… … …
Decode

## Slide 133
CS329Z: Engineering AI Agents
wasclass aboutThe
… … … …… + … + … +
… … … …
… +
KT V KV Cache

## Slide 134
CS329Z: Engineering AI Agents
Rooﬂine Performance Model
Image Credit: https://docs.nersc.gov/tools/
performance/rooﬂine/  
PreﬁllDecode

## Slide 135
CS329Z: Engineering AI Agents
Metrics
Image Credit: https://docs.nersc.gov/tools/
performance/rooﬂine/

## Slide 136
CS329Z: Engineering AI Agents
Speculative Decoding
Image Inspiration: Speed Up LLM Inference with 
Speculative Decoding | medium.com
aupon timeOnce
Draft 
Model
Draft 
Model
Draft 
Model
Draft 
Model
timea thereupon
aupon timeOnce
timea thereupon
Target Model

## Slide 137
CS329Z: Engineering AI Agents
Speculative Decoding
Image Credit: Accelerating Large Language Model 
Decoding with Speculative Sampling | arxiv 2302.01318
Some domains are m

...[truncated for lightweight repo digest; full PDF verified via SHA-256]...