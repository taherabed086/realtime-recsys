# 0038: How serving loads the model and the tables

- Status: accepted
- Date: 2026-12-08

## Problem
Serving needs four things built from days 1-24: the LightGBM model, the neighbor table (up to 500 neighbors per
product), the transition table and the product table. In training they were Python dicts that disappear when the
script ends. For the whole catalog the neighbor table may hold tens of millions of pairs; in a Python dict a pair
costs about 100 bytes, which may not fit a small cloud machine (budget about $25, likely 2-4 GB of RAM).

## Options considered
1. pickle the dicts: simplest / same large memory, slow to load, tied to Python and library versions, and loading
   an untrusted pickle can run code.
2. Parquet files for the tables and LightGBM's own model file; serving loads the tables into compact numpy arrays
   (about 12 bytes per pair): about 8 times less memory, fast to load, language-neutral, common in industry /
   a small lookup layer must be written and tested to give exactly the same results as the dicts.
3. The tables in Redis: shared by all API processes / hundreds of network reads per request, as much memory or more,
   and Redis is meant for the changing visitor events in our design.

## Decision
Option 2.

## Why
Memory is the real limit of the budget, and only this option fits it. Real systems keep static tables in the
service memory in a compact form and use Redis only for state that changes.

## Consequences
- An export script writes the artifacts to `models/` (never committed).
- The lookup layer must have tests showing the same features as the dict version (no training-serving skew).
- Measured on days 1-24 (whole catalog, 156,383 products): neighbor table 34,172,930 pairs for 152,607 products
  (median 166 neighbors, mean 224; 174 MB as Parquet, about 410 MB as compact arrays, against more than 3 GB as dicts);
  transition table 5,540,648 pairs. The compact tables fit a small machine, so serving keeps 500 neighbors.
