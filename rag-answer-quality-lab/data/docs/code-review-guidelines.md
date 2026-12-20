# Code Review Guidelines

Status: Current | Owner: Engineering | Last updated: 2025-03-18

## Approvals
Every pull request needs at least 1 approving review from a code owner. Changes to the payments or authentication services need 2 approvals, and one of them must come from the Security team.

## Size
Keep pull requests under 400 changed lines where possible. Pull requests over 1,000 lines should be split unless they are generated code or pure renames.

## Turnaround
Reviewers should respond within 1 business day. Authors may escalate in the #eng-reviews channel after 2 business days without a response.

## Merging
Use squash merge. Continuous integration must pass, including unit tests and linting, and test coverage on changed lines must be at least 80%.
