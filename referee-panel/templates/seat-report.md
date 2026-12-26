seat: proof
confidence: 4
rating:
summary: one or two sentences: what the submission claims and whether, from this seat, it holds
checked: what this seat read and ran (claims, sections, scripts, files)
not_checked: what it did not read or could not run, and why
aside: optional, one line: anything outside this seat's job a colleague should look at

## Previous findings
(re-review only: one line per previous fatal or major finding: `<id>: resolved | open: why`)

### F1
severity: fatal
type: logic
claim: T2
location: §3, proof of Theorem 2, from (3.4) to (3.5)
issue: one line: what is wrong
breaks: if this is true, what no longer holds (e.g. "Theorem 2 is unproved; Corollary 3 loses its proof")
propagates: (fatal on a non-headline claim only) which headline claim depends on it, and through what
evidence: the counterexample, the computation you ran (command and output), or the quotation that contradicts it
repair: what would fix it, or what a correct statement would be; "none known" is an answer
confidence: 4

### F2
severity: minor
type: citation
claim: L1
location: §2, Lemma 1
issue: Lemma 1 is the Cauchy–Davenport theorem; cite it
