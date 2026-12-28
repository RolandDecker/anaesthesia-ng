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
