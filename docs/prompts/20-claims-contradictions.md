# 20 · Construction claims, contradiction detector, execution-risk score, precedent search (A5 I2 I4 I6)

**Do:**
1. Claims (FIDIC-style and KZ contracts): detect instructions/changes on site meetings; compute the notice deadline from the contract clause; draft the notice letter; build a claim evidence pack (quotes, timestamps, audio clips, hashes, related documents).
2. Contradiction detector: new statement vs prior decisions, contract clauses (documents from 15), and disclosures; precision-first with a false-positive rate tracked in eval.
3. Execution-risk score per поручение: owner load, past slippage, vague wording, dependencies; explainable features, no black box.
4. Precedent search: similar past decisions and their outcomes.

**Accept:** eval cases for contradictions (true and false pairs, KK/RU/EN); the risk score is unit-tested on synthetic histories.
