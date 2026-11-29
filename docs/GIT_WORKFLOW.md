# Git workflow to follow (do these yourself – the marks need YOUR history)

## Setup
```bash
git init && git branch -M main
git add README.md .gitignore requirements.txt && git commit -m "docs: add README and project setup"
git remote add origin https://github.com/<you>/clinic-system.git && git push -u origin main
git checkout -b develop && git push -u origin develop
```

## Branch naming
`feature/patients`, `feature/doctors`, `feature/appointments`, `feature/billing`, `feature/reports`,
`feature/openapi-docs`, `ci/github-actions`, `fix/<bug>`.

## TDD commits (repeat per feature)
```bash
git checkout -b feature/patients develop
# 1. write tests only -> they fail (RED)
git add tests/test_patients_doctors.py && git commit -m "test: add failing tests for patient validation"
# 2. write minimum code -> pass (GREEN)
git add app/patients.py app/db.py app/errors.py && git commit -m "feat: add PatientService with validation"
git push -u origin feature/patients
```
Open a Pull Request into `develop` on GitHub, review it, then merge.

## Required PR evidence
- **Accepted PR:** e.g. `feature/patients` – leave a review comment, Approve, Merge.
- **Revised/rejected PR:** open `feature/appointments`, request changes ("missing double-booking test"),
  push a fix commit, then approve and merge. Screenshot the "Changes requested" review.

## Create a real merge conflict (and resolve it)
```bash
git checkout develop && git checkout -b feature/billing-a
# edit README.md line "## Modules" -> add "(5 modules)" ; commit
git checkout develop && git checkout -b feature/billing-b
# edit the SAME line differently ("## Modules (patients, doctors, ...)") ; commit
git checkout develop && git merge feature/billing-a        # fine
git merge feature/billing-b                                # CONFLICT
# open README.md, keep the right text, delete <<<<<<< ======= >>>>>>> markers
git add README.md && git commit -m "merge: resolve README conflict between billing branches"
```
Write 2 lines in your report: which lines conflicted and how you chose the final text.

## Finish
Merge `develop` -> `main` by PR, confirm the green CI check, tag a release: `git tag v1.0 && git push --tags`.
