# evidence (evidence area)

One folder per claim (`evidence/C007/`): the proof, scripts, outputs, certificates, and your answers to reviews
(`response-BT###.md`).

While the claim is open, correct its proof in place: a change after a review asks for one re-review of the changed
lines, and the earlier versions stay in the backup store (`keep.py history PATH`). A changed script is run and
recorded again. Once the claim is verified its evidence is frozen; to correct it, `ledger.py demote` the claim first.
