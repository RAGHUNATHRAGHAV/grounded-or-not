# Grounded or Not

A small Python package and command line tool for checking claims against a reference document. It uses sentence splitting, simple claim extraction, text normalization, and lexical evidence matching. It requires no paid APIs or external LLM services.

## Setup

Python 3.10 or newer is recommended. There are no third-party runtime dependencies. From this directory, run the automated tests with:

```powershell
python -m unittest discover -s tests -v
```

## CLI

One-command example:

```powershell
python -m grounded_or_not.cli --reference examples/reference.txt --claims examples/mixed.txt
```

The `--claims` value can be literal text or a path to a UTF-8 text file. JSON output includes each original claim, its aggregate verdict, each independently checked clause and clause verdict, verbatim evidence sentences, and explanations.

## Example cases

Use `examples/reference.txt` with `examples/supported.txt`, `examples/unsupported.txt`, or `examples/mixed.txt` to see supported, unsupported, and mixed results. The corresponding verified commands are:

```powershell
python -m grounded_or_not.cli --reference examples/reference.txt --claims examples/supported.txt
python -m grounded_or_not.cli --reference examples/reference.txt --claims examples/unsupported.txt
python -m grounded_or_not.cli --reference examples/reference.txt --claims examples/mixed.txt
```

## Verification logic

The verifier preserves each input sentence as the original claim, then splits simple conjunctions (`and`, `but`, `while`, `whereas`) into clauses. Every clause is checked independently against reference sentences. A clause is `SUPPORTED` only when one sentence contains every normalized content term from that clause, including names and numbers. Supported clause evidence is copied directly from that sentence in the reference. Missing evidence never produces `CONFLICTING`.

Aggregate verdicts follow the clause results: all supported gives `SUPPORTED`; a mix of supported and unsupported gives `PARTIALLY_SUPPORTED`; an explicit contradiction gives `CONFLICTING`; all unsupported gives `NOT_SUPPORTED`. Contradictions require strong shared proposition terms plus a detected negation or numeric mismatch.

## Verdicts and limitations

- `SUPPORTED`: clear evidence matches the complete claim.
- `NOT_SUPPORTED`: no evidence was found; this does not establish that the claim is false.
- `PARTIALLY_SUPPORTED`: some parts match but the complete claim is not established.
- `CONFLICTING`: strong lexical overlap and a simple explicit negation mismatch were detected.

This is a deterministic standard-library lexical baseline, not a semantic reasoner. It cannot reliably understand paraphrases, morphology, negation scope, or complex claims. Conjunction splitting is heuristic, and the requirement that all content terms occur in one sentence can miss valid evidence spread across sentences. Conversely, matching terms in one sentence does not prove their relationship or factual meaning. Contradiction detection is deliberately limited and may miss real contradictions or flag numeric/polarity differences that need context. Ambiguous evidence is `NOT_SUPPORTED`; the tool does not infer falsity from missing evidence or fabricate evidence. Review consequential results.
