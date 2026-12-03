# runner-probe

A second repository on this account, holding nothing but the concurrency probe.

It exists to answer one question: is the GitHub Actions concurrent-job ceiling
per repository or per account? Running the same probe here and in
`gguf-runner-smoke` at the same time and adding the peaks answers it. If the
total is about the same as one repository's peak, the ceiling is the account's.

GitHub's own documentation says it is per billing entity, so the expected
answer is "no change". This repository is the check, not the hope.
