# 0061: README structure

- Status: accepted
- Date: 2026-12-10

## Problem
The project has 60 decision records, 12 phases and many measured numbers. The
README has two readers with different time: a recruiter (about 30 seconds: what
is it, does it work, what is the result) and an engineer (5-15 minutes: how it
was built, why each choice, how to run it). One flat document cannot serve both.

## Options considered
1. Short README for recruiters only: link, problem, results table, diagram. The
   engineer finds no depth; the project looks simpler than it is.
2. Long README walking through every phase: complete, but the main results are
   lost in the text and the quick reader leaves first.
3. Layers: the top for the quick reader (one sentence, demo link, a few headline
   numbers, architecture diagram); below, short sections for the engineer (data
   and evaluation, models, serving, load test, deployment and monitoring,
   limits, how to run); details linked to `docs/decisions/` instead of repeated.

## Decision
Option 3. The README is written in English and replaces the cookiecutter
template text (its project tree was out of date).

## Why
The decision records already hold the details, so the README can be a map to
them instead of a copy. Each choice can be explained in an interview by pointing
to its record.

## Consequences
- Each section stays a few lines and a table; anything longer goes in a decision
  record or `docs/`.
- Numbers in the README must match CLAUDE.md and the decision records, and come
  from clean MLflow runs where they are model results.
