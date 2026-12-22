# Data for a modelling paper

## Primary sources

A measured number is cited from the place that measured it: the benchmark's leaderboard or paper, the
supplier's documentation or price page, the statistics office. Aggregators, blogs, news articles and
"developer guides" copy numbers, often from different versions, and change them without notice. Use them to
find the primary source; cite the primary source. If no primary source exists, the value is an estimate:
mark it so and say how you obtained it.

## Comparable conditions

Two numbers belong in one column only if they were measured the same way: the same benchmark version or
date window, the same settings (reasoning on or off, number of samples, tools), models of the same date.
Record this in the `version` field of the data sheet; `datasheet.py check` (S3) flags columns that mix
conditions. Fast-moving subjects (AI models, prices) also need the date each value was read, and the paper's
title or first paragraph should give the snapshot date.

## Rubric scores

A 0-100 score that the authors assign is a rubric score. It is legitimate when the rubric is published
(levels, what earns each level, the evidence per alternative) and when every table marks it. It is never
"verified". `datasheet.py table` marks rubric, estimated and derived cells and adds the footnote.

## Sources about organisations

Describe a real organisation (a company, a university) only by what its own public documents say. Do not
attribute security, defence or confidentiality requirements to it from assumption; state them as the
scenario's assumptions.
