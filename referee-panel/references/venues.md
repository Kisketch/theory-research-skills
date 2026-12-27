# Venue profiles: what each kind of venue certifies, and how it decides

Soundness is judged the same way everywhere (`severity.md`): a false or unproved headline is fatal at every
venue. What changes from venue to venue is the bar for significance, what the reader must get from the
first pages, how experiments are judged, and the form the decision takes. `rp.py init` picks a profile from
`--venue` (override with `--profile`); the novelty, presentation and computation seats read only their
profile's section below, and `rp.py report` fills in the venue's own form (`templates/venues.toml`).

Everything here comes from the venues' public reviewer and author pages, read 2026-12 (sources at the end).
Where a venue publishes no form, the profile says so and uses the usual editorial decisions.

## math-top (Annals, Inventiones, JAMS, Acta, Publ. IHÉS, Duke, ...)

- Certifies: a correct, complete result that changes the field: settles a well-known problem, or brings a
  method others will use. "Correct and new" is not enough; significance must be 5/5 to recommend acceptance.
- Referees check: are the results new and interesting; are the proofs correct and detailed enough, or could
  they be substantially simplified; do the abstract and introduction give an adequate overview (JEP's
  instructions to referees, the standard model for mathematics journals).
- Typical reasons to reject: a gap in a main proof; the result follows from known work by standard means;
  a special case of a known theorem; important but not at this journal's level (recommend a journal).
- Report: summary of the results and their place in the field; correctness (each gap located); significance;
  requested changes; a separate confidential recommendation to the editor (accept / minor / major / reject;
  major only if the paper can become acceptable after revision).

## math-journal (other mathematics journals, expository journals)

As math-top, with the bar at "new, correct, interesting to the journal's readers" (significance 3+; for an
expository journal, a clear new exposition, history or connection counts as the contribution).

## tcs-conference (STOC, FOCS, SODA, CCC, ICALP, ...)

- The committee gives most weight to the first ten pages after the title page: they must show the merits,
  the importance relative to prior work, and the key technical and conceptual ideas, for a broad
  theory audience, not only the subarea. Everything after that is read at the committee's discretion.
- Proofs must be provided that let the main mathematical claims be fully verified (full version or appendix).
- Typical reasons to reject: merits or key ideas not clear from the first ten pages; main claims not fully
  verifiable from the submission; incremental over prior work; formatting far from the call's rules
  (rejection without review); already published, or submitted elsewhere with proceedings.
- Presentation seat: check the first ten pages alone. A key idea that appears only in the appendix is a
  presentation point here, and a minor one if the committee could not understand the contribution without it.
- Decision: accept or reject (no public numeric form). A confirmed major point means reject for this round.

## prl (Physical Review Letters)

- Criteria (as the PRL criteria are usually summarised; the APS pages could not be read directly, see
  sources): validity (is the work scientifically sound?), importance (substantial research with significant
  impact on future research), broad interest (a substantial advance, of interest beyond the subfield),
  accessibility (understandable to the broad PRL readership, with a clear introduction, title and abstract).
- A sound paper that fails importance or broad interest is not rejected outright: the recommendation is
  transfer to a Physical Review journal. The report says which criterion fails.
- Report: brief summary showing the paper was read; methodology, logic of the key conclusions, clarity;
  recommendation; essential changes, then suggested changes.

## physrev (Physical Review A-E, X, ...)

Validity and the logic of the conclusions as for PRL; the bar is a sound, useful contribution to the subfield
(significance 3+), not broad interest.

## neurips

- Review form (2025): Quality, Clarity, Significance, Originality, each 1-4 (excellent, good, fair, poor);
  overall 1-6 (6 Strong Accept: technically flawless, groundbreaking; 5 Accept: technically solid, high impact
  in a sub-area; 4 Borderline Accept; 3 Borderline Reject; 2 Reject: technical flaws, weak evaluation,
  inadequate reproducibility; 1 Strong Reject: well-known results or unaddressed ethical concerns);
  confidence 1-5.
- A good review is specific, substantiated and actionable, says what would change the score, and does not
  fixate on minor issues; open discussion of limitations is not penalised.
- Computation seat: claims supported by theory or experiments; evaluation fair (baselines, tuning budget,
  seeds); enough detail for an expert to reproduce. Artifact seat: the 2025 call encourages code and data in
  the supplementary ZIP (anonymised, up to 100 MB) and asks for a paper checklist on reproducibility.

## icml

- Main-track form (2025): claims and evidence (supported? methods and evaluation sensible? proofs checked?
  experimental design checked? supplementary material read?), relation to prior work (missing essential
  related work?), other strengths and weaknesses, questions whose answers would change the evaluation;
  overall 1-5 (Reject, Weak reject, Weak accept, Accept, Strong accept); no numeric sub-scores.
- Major issues are weighed above minor ones. Application-driven papers: methods must fit the real problem;
  originality may be a new combination of existing methods.

## iclr

- Reviewers answer four questions: what problem the paper tackles, whether the approach is well motivated
  and placed in the literature, whether the claims are supported (correct, rigorous), and how significant it
  is; then an initial accept or reject with the key reasons.
- Public reviews carry soundness, presentation and contribution (1-4), a rating on the values 1, 3, 5, 6, 8,
  10, and confidence 1-5 (read off ICLR 2025's public reviews; the labels were not on the guide page).

## patent

Not a venue: the examiner's and an opposing attorney's reading (`seats/patent.md`). Decision words are
"ready to file" down to "not ready to file". Not legal advice.

## Using this skill and venue rules on AI

Run the panel on your own work, or with the authors' permission. Do not run it on a manuscript you are
refereeing: many venues forbid putting a confidential submission into an AI tool (ICML 2025: "Use of
Generative AI tools (such as LLMs) for reviewing is strictly prohibited"; JEP asks referees to read its AI
charter). If the venue requires authors to disclose AI assistance, follow its rules.

## Sources (read 2026-12)

- NeurIPS 2025 Reviewer Guidelines (neurips.cc/Conferences/2025/ReviewerGuidelines); NeurIPS 2025 Call for Papers
- ICML 2025 Reviewer Instructions (icml.cc/Conferences/2025/ReviewerInstructions)
- ICLR 2025 Reviewer Guide (iclr.cc/Conferences/2025/ReviewerGuide); score ranges from ICLR 2025 public reviews
- STOC 2025 Call for Papers (acm-stoc.org/stoc2025/cfp-stoc2025.html); FOCS 2025 Call for Papers
- Journal de l'École polytechnique — Mathématiques, Instructions for referees (jep.centre-mersenne.org)
- PRL criteria as summarised in UIUC PHYS 596 "How to write a referee report" (2024); the APS referee pages
  themselves turned automated readers away
