# anaesthesia.ng authoring conventions

The build script (`build.py`) turns these markdown conventions into the site's
article features. Every feature must teach something; nothing is decorative.

## Callout boxes

A blockquote line starting with `Label:` becomes a styled callout box. Labels
(case-insensitive, each on its own line, consecutive lines group into one box):

- `Pearl:` or `Clinical pearl:` — practical bedside insight
- `Myth:` followed by `Fact:` on the next line — myth-vs-fact pair in one box
- `Did you know:` — surprising, relevant fact
- `Warning:` or `Caution:` — complication and safety callouts
- `Mistake:` or `Common mistake:` — frequently encountered errors
- `Exam tip:` / `Tip:` — examination pointers and traps
- `Mnemonic:` — memory aids
- `Case:` — short case vignette

Any `> ` blockquote line without a recognised label renders as a pull quote.

Example:

```
> Myth: Antibiotic prophylaxis covers the whole case.
> Fact: The redosing interval matters more than the initial dose.
```

## Tables

Standard pipe tables render as styled comparison tables:

```
| Feature | Marsh | Schnider |
| --- | --- | --- |
| Central volume | scales with weight | fixed, small |
```

## Structure the build adds automatically

- H2 headings get anchor ids and feed the "On this page" table of contents
  (sticky panel on wide screens, collapsible list on narrow ones).
- The References section becomes a collapsible, numbered list.
- Reading time is computed and shown in the byline (about 200 words per minute).
- A reading progress bar and a back-to-top button attach to every article.

## Standing rules

- Short paragraphs, two to four sentences.
- Descriptive section headings.
- Numbered references with DOI or landing-page links.
- No personal identifiers anywhere.
- Every clinical claim must be one the editorial policy can stand behind.

## Interactive questions

A `> Quiz:` block renders as a clickable multiple-choice question with instant
feedback. Format, each on its own blockquote line:

```
> Quiz: The question, phrased so the answer is not given away.
> A. First option
> B. Second option
> C. Third option
> D. Fourth option
> Answer: C
> Why: One or two sentences on why C is right (and, where useful, why the
distractors are wrong).
```

Rules: two to five options; the answer may sit at any letter; make distractors
plausible; ground the question and explanation in the article's own content; no
patient-identifiable details. A malformed quiz block falls back to a pull quote,
so check the built page.

## Calculators

A line of the form `[[calc:id]]` embeds a live calculator, rendered from the
CALCULATORS registry in build.py. Available ids:

- fluid-421 - paediatric maintenance fluids, 4-2-1 rule
- ett-size - paediatric ETT starting size and oral-depth estimates
- apls-weight - APLS estimated weight by age
- adult-metrics - BMI, Devine IBW, adjusted body weight, Janmahasatian lean mass

Rules: place the embed after the paragraph that motivates it; calculators work in
articles, clinical notes and news posts (the engine injects their script there
automatically); the /calculators/ page lists every calculator with its sources;
a new calculator needs the formula, its source named in the note, and range
validation before it ships.

## Learn and Deep blocks

Two more quote-block conventions.

`> Learn:` opens the objectives box that sits after the intro of every article.
First line is `Learn:` alone (or `Learn: <first objective>`), then one objective
per line, dashes optional. Three to five objectives, each a capability the reader
walks away with, not a table of contents.

`> Deep: <summary>` opens an expandable deep-dive. The line after the summary
starts the body; each further quote line is one paragraph. Use at most one per
article, inside the section it explains, for the mechanism or derivation a subset
of readers wants but most can skip. The summary must read like a promise ("Why the
leak can take hours to announce itself"), not a label ("More detail").

`> Remember:` renders a Worth-remembering callout for a one-sentence micro-summary
at the end of a major section.

## Writer's craft

- Open with a hook, not a definition: a short clinical scenario, a question or a
  paradox. Name the clinical stakes in the first two sentences.
- Carry a case through the article where one exists: introduce it early, return to
  it in later sections, and use the `> Case:` callout for it. Never
  patient-identifiable details.
- Mark evidence strength in words: "well shown in trials", "widely taught but
  weakly studied", "expert consensus". Never dress opinion as evidence.
- End each major section with a one-sentence micro-summary; use
  `> Remember:` when it deserves a box.
