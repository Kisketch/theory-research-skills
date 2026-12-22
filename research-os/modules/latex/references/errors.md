# Common errors and fixes

The first 5 rows were actually encountered while building the examples of this skill.

How to use this table: find the first error in the log (`latexmk` prints the log file name; search it for
lines starting with `!`). Fix the first error first and recompile; later errors are often consequences of it.

| Error / symptom | Cause | Fix |
|---|---|---|
| `Missing \begin{document}` (amsart) | The `abstract` environment was placed before `\begin{document}` | In amsart the abstract goes after `\begin{document}` and before `\maketitle` |
| `File 'binhex.tex' not found` | newtx depends on binhex from plain-generic | Install the plain-generic part of TeX Live (Debian/Ubuntu: `texlive-plain-generic`) |
| `auto expansion is only possible with scalable fonts` | microtype hit a bitmap font (commonly a T1-encoded typewriter font) | Install `cm-super`, or load `lmodern`, or use `\usepackage[expansion=false]{microtype}` |
| `Command \openbox already defined` | amsthm loaded after newtxmath | Load `\usepackage{amsthm}` first, then newtxmath |
| standalone + `varwidth`: a large blank gap after a displayed equation | Known behaviour of the varwidth environment with displayed equations | Use a fixed-width `minipage` instead of the `varwidth` option |
| `File 'fig1.pdf' not found` | Wrong image path, or the figure has not been generated yet | Check `\graphicspath{{figures/}}`; as a placeholder use `example-image` (mwe package) |
| `Undefined control sequence` | A package is not loaded or a command is misspelled | Read the command name on the offending line in the log; look up usage with `texdoc <package>` |
| `Overfull \hbox` | A line is too long, usually because of a long URL, a long formula or a long word | URLs: use `\url` (load `xurl`); formulas: switch to `multline` or break with `align` (see `math-and-theorems.md` §6); words: mark break points with `\-` |
| `Citation 'x' undefined` | bibtex/biber was not run, or the key is misspelled | Use `latexmk`; check the key in the .bib file |
| `Float too large for page` | The figure is taller than the page | Re-export the figure at the journal column width; MUST NOT squeeze it with `height=` |
| `Too many unprocessed floats` | Too many figures, or placement options too strict | Remove `[h!]`, use `[tbp]`; if necessary add `\clearpage` |
| `Option clash for package xcolor` | The same package is loaded twice with different options | Before `\documentclass`, add `\PassOptionsToPackage{table}{xcolor}` |
| cleveref prints `??` | cleveref loaded before hyperref | Load cleveref last |
| `Package siunitx Error: Invalid number` | An `S` column contains text | Wrap the text in braces: `{n/a}` |
