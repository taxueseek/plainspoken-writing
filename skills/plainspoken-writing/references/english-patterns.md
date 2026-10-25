# English AI-ism catalogue

> Companion to `extended-patterns.md`. Load this when the text under audit is English (see SKILL.md §8.3).
>
> **Same method, different data.** The three-step judgement, the root-cause model, the decision tree, and the protected regions are language-independent. What changes here is the pattern list, the density window, and the mechanics rules.
>
> **Window.** English density is measured **per word**, at roughly 4–5× the Chinese character window (Chinese 200 chars ≈ English 800–900 characters). Reusing the Chinese window over-flags English by a wide margin.
>
> **Calibration note.** This catalogue is a starting set, not a measured one. Unlike the Chinese 25 dimensions — which are backed by `rules/ai_patterns.yaml` and a labelled corpus — no false-positive rate has been measured for these entries. Treat matches as candidates, never as findings on their own.

---

## Part 1 — Root causes

Fixing a root cause clears several surface symptoms at once. Look here first.

### R1 — Authoritative tone

**Signals**
- No hedging anywhere: nothing is uncertain, provisional, or contested
- Every claim stated as settled fact; no source, no scope, no counter-case
- Reads like documentation or a textbook rather than a person thinking

**Fix** — Name one genuine uncertainty, or state the claim at the confidence the source actually supports. Do not invent doubt the writer does not hold; if the source is confident and has grounds, leave it confident.

### R2 — Corporate register

**Signals**
- Vocabulary that only survives in decks: *leverage, robust, seamless, synergy, holistic, actionable, impactful, learnings, best practices, at scale, move the needle*
- Noun-stacking instead of verbs (*"the implementation of the optimisation of…"*)
- Abstraction where a concrete noun would do (*"solutions"* for a named thing)

**Fix** — Replace with the plain verb or noun the sentence means. *Leverage* → *use*. *Robust* → *reliable*, or say what it survives. If the term is the domain's actual term of art in technical prose, keep it — *robust* is legitimate in statistics, and the word list is a default, not a mandate.

**Boundary** — Technical and legal writing compresses vocabulary by design. Do not flag a term for being formal in a genre that is formal.

### R3 — Assistant register

**Signals**
- The text addresses the reader as a service provider: *"I hope this helps", "Let me know if you have questions", "Great question", "You're absolutely right"*
- Offers, disclaimers and restatements of the question before answering it
- Warm-up sentences that carry no information

**Fix** — Cut the service frame. Keep a real closing if the genre has one (email, support reply); cut it in an essay or article, where it is an artefact of the assistant that wrote the draft.

---

## Part 2 — Surface patterns

### S1 — Symmetrical structure

**Signals** — *firstly / secondly / finally*; paragraphs of near-identical length; every paragraph ending on a summary sentence; headings that are all grammatically parallel.

**Fix** — Break the symmetry: cut the *secondly* paragraph, or let one paragraph be a single sentence. Let a paragraph end without a summary.

### S2 — Over-generalisation

**Signals** — *overall, in conclusion, broadly speaking, it is clear that*; abstract nouns standing in for scenes (*this situation, many people, in certain cases*); more conclusion than detail.

**Fix** — Replace the generalisation with the instance it came from, or delete it — the conclusion is usually already in the body.

### S3 — Empty emotion

**Signals** — *fascinating, remarkable, it is worth noting, deeply meaningful, truly inspiring* — intensity words with nothing behind them.

**Fix** — Either state what produced the reaction, or cut the reaction word.

### S4 — Uniform sentence shape

**Signals** — Repeated correlatives (*not only… but also*, *both… and*); sentence-length variance collapsed; every sentence the same syntactic shape.

**Fix** — Vary by rewriting the sentences, not by chopping them into fragments (see the staccato guardrail in SKILL.md §6.3).

### S5 — Missing specifics

**Signals** — *studies show, research suggests, many experts, it has been observed*; no name, date, place or number; *a certain user, some companies*.

**Fix** — Use the specific the source supplies. If it supplies none, **flag the gap** — do not supply one.

### S6 — Amplification

**Signals** — *watershed moment, game-changer, pivotal, transformative, seminal, a turning point*; significance asserted rather than shown.

**Fix** — State what changed and by how much.

### S7 — Negative parallelism

**Signals** — *"It's not just X, it's Y"*; *"This isn't about X. It's about Y."*; split-sentence variants.

**Fix** — Say Y. The contrast usually adds nothing.

**Boundary** — One genuine correction (*"it's not a bug, it's a race condition"*) is not a pattern. Flag the frame only when it repeats within three sentences, or when the second half is an abstraction rather than a correction.

### S8 — False scope

**Signals** — *from X to Y* pairing unrelated endpoints; *across a range of, covering multiple domains, end-to-end, full-stack*; breadth claimed with no instances.

**Fix** — Name the two or three things actually covered.

### S9 — Platform register (LinkedIn / newsletter)

**Signals** — *I'm humbled to announce, let that sink in, this changed everything, here's what I learned, agree?*; one-line paragraphs staged for effect; a hook before every point.

**Fix** — Write the point in the first sentence instead of the hook.

### S10 — RLHF hedging stack

**Signals** — *it's important to note that, it's worth mentioning, generally speaking, in many cases, to some extent* stacked in one paragraph; a claim buried under three qualifiers.

**Fix** — Keep the qualifier that is load-bearing; cut the rest. **Boundary** — academic and legal hedging is often required. Do not strip a hedge that carries a real limitation.

### S11 — Flowery metaphor

**Signals** — *tapestry, symphony, beacon, nestled, bustling, vibrant, thriving, delves into, embarks on*; metaphor where a literal word exists.

**Fix** — Use the literal word, or describe the thing.

### S12 — Perspective drift

**Signals** — I / we / you / one switching without a reason; *we* meaning the writer in one sentence and the reader in the next.

**Fix** — Pick the stance the source established and hold it.

### S13 — False causal link

**Signals** — *therefore, thus, hence, as a result, consequently* joining clauses with no causal relation; *and that's why* after an unrelated observation.

**Fix** — Either name the mechanism or drop the connective.

### S14 — Fake numbers

**Signals** — Precision without provenance (*"73.2% of users"*, *"3× faster"*); round numbers presented as measurements; percentages with no base.

**Fix** — Flag the gap. Never round, retarget, or invent a figure. Keeping the source's exact wording is the correct action when the number cannot be verified.

### S15 — Closing formula

**Signals** — *In conclusion, Ultimately, At the end of the day, The future looks bright, Only time will tell*; a closing paragraph that restates the introduction.

**Fix** — End on the last substantive point.

### S16 — Speculative opener

**Signals** — *In a world where…, Imagine if…, What if everything you knew about X was wrong?*

**Fix** — Start with the actual subject.

### S17 — Manufactured stakes

**Signals** — *now more than ever, the stakes have never been higher, in an age of, at this critical juncture*.

**Fix** — Say what is actually at risk, or cut the framing.

### S18 — Performed candor

**Signals** — *Let's be honest, real talk, here's the thing, I'll be blunt, if I'm being honest*.

**Fix** — Cut the announcement. Be direct without narrating the directness.

### S19 — Forced contrarianism

**Signals** — *Everyone says X, but they're wrong*; *the conventional wisdom is backwards*; a foil the source never argued against.

**Fix** — Keep only if the source actually engaged that position. Inventing a foil invents a claim.

### S20 — Concept-naming ritual

**Signals** — Three or more coined names for the writer's own ideas; capitalised labels (*"the Velocity Trap", "the Clarity Loop"*) doing work the sentence should do.

**Fix** — Describe the thing once; drop the label.

### S21 — Sycophantic framing

**Signals** — Praise before content (*"That's a great question"*, *"You've identified something important"*); flattery aimed at a named person; *"I'd value your take on this"* cold-openers.

**Fix** — Start at the substance.

### S22 — Staccato conversion

**Signals** — A run of very short sentences used as rhythm (*"That's it. That's the takeaway."*); sentence fragments as emphasis; one-line paragraphs in sequence.

**Fix** — Restore the sentences and vary length properly. This one is a **rewrite-time** failure as often as a source tell: do not create it while editing.

---

## Part 3 — False-positive warnings

Cross-language rules that fire harder in English:

| Rule | Why it over-fires | How to hold it back |
|------|-------------------|---------------------|
| S10 hedging | Academic, medical and legal prose requires qualification; uncertainty is the finding | Strip a hedge only when it carries no real limitation |
| S5 missing specifics | Many valid genres are anonymous by design (editorials, personal essays) | Ask whether a source exists at all before flagging |
| S13 false causal link | *Therefore* is ordinary in mathematics, logic and argument | Require that the two clauses admit a mechanism |
| S4 uniform sentences | Technical documentation and legal text are deliberately regular | Genre first, then pattern |
| S2 generalisation | Abstracts and summaries are supposed to generalise | Do not flag a summary for being a summary |

**Second-language writing.** Non-native English prose shows many of these shapes for reasons that have nothing to do with machine generation — restricted vocabulary, transferred syntax, defensive formality. Flag the pattern, never the authorship. This catalogue is a signal, not proof.

**Quoted material.** Examples of AI writing quoted on purpose (in an article *about* AI writing, in documentation like this file) are exempt. Words inside quotation marks or blockquotes do not count against the writer — report and move on.
