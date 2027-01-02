---
title: TIVA in practice: propofol pharmacokinetics and target-controlled infusion
type: article
category: Clinical practice
date: 2026-12-28
excerpt: What the TCI pump is actually doing, why Marsh and Schnider disagree by four-fold on the same target, what depth of monitoring to pair with it, and how to run propofol infusions safely when no TCI pump exists, written for trainees and working anaesthetists.
author: anaesthesia.ng editorial
reviewed: 2026-12-28
---
Total intravenous anaesthesia (TIVA) is the maintenance of general anaesthesia entirely with intravenous agents, and in practice that means propofol with an opioid, run either by a target-controlled infusion (TCI) pump or by a manually titrated infusion. The technique has real advantages: no volatile agent, less pollution of the theatre air, less postoperative nausea and vomiting, and a recovery profile that suits procedures where waking fast matters.

The challenge is equally real: unlike a vaporiser, an intravenous anaesthetic has no end-tidal concentration to read, so you are flying a drug whose concentration you can only estimate from a model.

This deep dive walks the physiology the pump relies on, explains what Marsh and Schnider actually disagree about, and closes with how to run propofol safely when no TCI pump exists, which is the situation in most of our operating theatres. For how the intravenous route fits into the wider choice between techniques, see [how the caesarean anaesthetic decision is framed](/library/choosing-an-anaesthetic-technique-for-caesarean-delivery-how-the-decision-is-framed/), and for the patient factors that decide whether this plan suits the person in front of you, see [the pre-anaesthetic assessment structure](/library/the-pre-anaesthetic-assessment-a-structure-to-present-in-vivas/).

> Learn:
> - How propofol behaves in a model simple enough for a pump to solve in real time
> - What a target-controlled infusion is actually doing when you set a target
> - Where Marsh and Schnider disagree, and when each is the kinder choice
> - Why effect-site targeting and depth-of-anaesthesia monitoring belong together

## Why propofol behaves well enough to model

Propofol is a highly lipid-soluble sedative-hypnotic given in a lipid emulsion. It distributes into a large volume, redistributes into fat and muscle as the plasma level falls, and is cleared by metabolism to metabolites of little clinical activity. Its kinetics fit a three-compartment model well enough that the model can be solved continuously by a microprocessor: a central compartment (the plasma and rapidly equilibrating organs, including the brain), a shallow peripheral compartment, and a deep peripheral compartment, with a first-order elimination rate constant from the centre. That predictability is what makes pump-driven anaesthesia possible at all.

> Deep: What the three compartments represent
> The compartments are not physical spaces with fixed borders. The central compartment is the plasma plus the organs that equilibrate with it within seconds, the shallow peripheral compartment behaves like well-perfused muscle, and the deep one behaves like fat, taking up propofol slowly and releasing it slowly too.
> The model assigns each compartment a volume and a clearance so the mathematics can track where the drug is at any moment. That bookkeeping is all a TCI pump does, which is why different published models can describe the same patient with different numbers: each is a different set of fitted constants, not a different truth.

The second kinetic property that makes TIVA work is the context-sensitive half-time (CSHT): the time the plasma concentration takes to halve after an infusion stops, with the context being the duration of the infusion. For most drugs the CSHT grows as peripheral compartments fill, which is why infusions of some agents leave patients sleeping for hours. Propofol and remifentanil are the exceptions: their CSHT stays short even after long infusions, so recovery after hours of TIVA is measured in minutes, not hours. This property is the pharmacological core of the technique, and it is the reason a well-run propofol anaesthesia wakes up cleanly after a long case.

## What a TCI pump actually does

A TCI pump does not measure anything. It holds a pharmacokinetic model, takes the patient's age, weight, height and sex, and solves the three-compartment equations forward in time to work out what infusion profile will produce and hold a chosen target concentration. You choose a target in micrograms per millilitre and the pump delivers an initial bolus, then a declining infusion rate as the peripheral compartments fill.

The concentration displayed is calculated, not measured: studies comparing estimated with measured plasma concentrations typically find a mean difference under about 25%, but the patient who differs from the population the model was built on can sit well outside that band. The number on the screen is a planning aid, never a truth serum level; titration to clinical effect remains the anaesthetist's job, and the 2019 Association of Anaesthetists and Society for Intravenous Anaesthesia guidelines on safe TIVA practice make the same point.

Two targeting modes exist. Plasma targeting aims at a calculated plasma concentration, which is slower to rise than the brain concentration that actually produces unconsciousness, because propofol must equilibrate across to the effect site.

Effect-site targeting aims directly at the concentration in the brain: the pump briefly overshoots the plasma level (an overpressure) and then pauses until plasma and effect-site concentrations converge, reaching the target effect faster without a huge total dose. The rate constant governing that plasma-to-brain equilibration is ke0.

## Marsh versus Schnider: why the same target gives different doses

Two adult models dominate commercial pumps, and understanding their difference is the practical exam answer and the practical bedside answer alike.

**Marsh** was the first model built for clinical TCI and the one behind the original proprietary pumps. Its central compartment volume is simply proportional to body weight, so everything scales with the weight you enter; the age field is required by the pump but does not enter the calculation. Because its central volume is large, a Marsh pump chasing a given target delivers a generous initial bolus and correspondingly more total drug than a Schnider pump at the same numeric target.

**Schnider** uses a fixed small central volume (about 4.27 litres for an 85 kg patient, against roughly 19.4 litres for Marsh at the same weight), so the same target produces a smaller, faster peak in calculated plasma concentration, and it adjusts elimination with age and lean body mass rather than raw weight. That is kinder to the frail elderly patient, and systematic reviews comparing the models find Schnider better controlled in older patients. It also brings two traps. First, because the central volume is small, Schnider should be used in effect-site targeting mode: used in plasma mode it induces too slowly. Second, its lean-body-mass calculation behaves paradoxically at extremes of obesity, inflating the elimination rate and driving large infusion rates, which is why pumps cap its use in the morbidly obese and why the 2019 TIVA guidelines warn that predicted concentrations are least trustworthy precisely in the obese. Marsh, which scales everything with total body weight, carries its own obesity risk of overdose if actual rather than ideal weight is entered, and its pumps accept a maximum body weight of about 150 kg.

> Quiz: Two pumps are set to the same target of 6 mcg/ml, one on Marsh, one on Schnider. The Marsh pump typically delivers the larger induction dose. Why?
> A. Its central compartment scales with total body weight, so the calculated bolus to reach the target is larger
> B. It eliminates propofol more slowly
> C. It ignores the weight you enter
> D. Its lean-body-mass calculation inflates the infusion rate
> Answer: A
> Why: Marsh's central compartment is proportional to body weight, so chasing a given target produces a generous initial bolus and more total drug than Schnider, whose central volume is small and fixed at about 4.27 litres for an 85 kg patient.

> Pearl: Schnider is the kinder model for the frail elderly, but it must be run in effect-site targeting mode; used in plasma mode it induces too slowly.

The honest summary, which the comparative literature supports: there is no single best model. Choose the model that matches your pump and your patient population, know its traps, and titrate to effect.

The models also disagree about which weight to feed them: Marsh scales with total body weight, Schnider uses lean body mass. For a sense of how much those two numbers differ for one frame, the calculator below works them out.

[[calc:adult-metrics]]

## Effect-site targeting in practice

When you select effect-site targeting, the pump performs the overpressure-and-pause dance described above, so the induction feels like a fast bolus with a brake. Two practical notes.

A higher initial target during induction is a legitimate technique: because effect-site concentration lags plasma, setting a target above the level you expect to need for maintenance accelerates loss of consciousness, and the target is then reduced once induction is complete. And during rapid sequence induction, a TCI pump delivers the induction dose more slowly than a hand-push bolus, a real consideration when speed matters, which the guidelines flag explicitly; many anaesthetists induce with a bolus agent in that setting and use TCI for maintenance.

## Depth of anaesthesia monitoring is part of the technique

TIVA has no end-tidal agent to glance at, so depth assessment is deliberately built in. Clinical signs remain the baseline, but when TIVA is combined with neuromuscular blockade, clinical signs are suppressed and the 2019 guidelines recommend processed EEG monitoring to reduce the risk of awareness. If no monitor is available and blockade is in use, the honest mitigations are to keep the volatile-free plan under strict review, prefer techniques that allow clinical signs, and know that this is one of the settings where the risk calculation genuinely changes.

Pump artefacts also live here: a kinked line, an empty syringe or a pump that quietly stopped delivering produces a displayed concentration that keeps rising while the patient's real one falls. Never let the screen replace the drip check.

## Running propofol without a TCI pump

Most of our theatres have good syringe pumps but no TCI software, so manual TIVA is the daily reality. The pharmacology above translates directly into a declining-rate regimen, and the classic one is the Roberts (or Bristol) scheme for propofol maintenance: about 10 mg/kg/h for the first ten minutes, about 8 mg/kg/h to the two-hour mark, then about 6 mg/kg/h, always titrated against clinical effect and the drug's co-anaesthetics. The declining rate is not arbitrary; it mirrors exactly what a TCI pump does, replacing drug as peripheral compartments fill so the plasma level holds rather than climbs.

Two safety points travel with any manual scheme. First, induction is a separate event: bolus or short fast infusion, then connect the maintenance infusion without a gap, because the twilight between an IV induction agent wearing off and the infusion being established is a classic awareness window. Second, a fixed rate that is never revisited is not a regimen, it is a habit; the scheme above is a starting structure that gets adjusted upward or downward within the first minutes by what the patient shows you.

The co-analgesic matters as much as the hypnotic. Propofol alone produces what looks like anaesthesia with immobility but provides no analgesia, so an opioid runs alongside throughout, with remifentanil the pharmacological ideal because its own context-sensitive half-time is the shortest in the class.

Propofol infusion syndrome, the rare but lethal complication of prolonged high-dose propofol (classically beyond about 48 hours at doses above 4 mg/kg/h, seen in critical care), is mentioned for completeness; the perioperative durations of surgical TIVA sit far inside that territory.

## Five takeaways

1. TIVA works because propofol has metabolites of little activity and a context-sensitive half-time that stays short; recovery is a property of the drug, not the pump.
2. The TCI pump is a model, not a monitor: its displayed concentration is a calculated estimate, typically within about 25% of measured, and titration to clinical effect or processed EEG remains yours.
3. Marsh scales its central volume with weight and gives the larger bolus at the same numeric target; Schnider uses a small fixed central volume, adjusts for age and lean body mass, belongs in effect-site mode, and both models grow unreliable in the morbidly obese.
4. Pair TIVA with neuromuscular blockade only alongside processed EEG monitoring; if no monitor exists, the plan itself needs revisiting.
5. Manual TIVA is a declining-rate regimen (the Roberts scheme is the classic), connected immediately after induction and titrated continuously, with an opioid running alongside from the start.

## References

* [Guidelines for the safe practice of total intravenous anaesthesia (TIVA): Joint guidelines from the Association of Anaesthetists and the Society for Intravenous Anaesthesia, Anaesthesia (2019)](https://associationofanaesthetists-publications.onlinelibrary.wiley.com/doi/10.1111/anae.14428)
* [Principles of total intravenous anaesthesia: basic pharmacokinetics and model descriptions, BJA Education (2016)](https://www.bjaed.org/article/S2058-5349(17)30085-9/fulltext)
* [Pharmacokinetic models for propofol: defining and illuminating the devil in the detail, British Journal of Anaesthesia (2009)](https://academic.oup.com/bja/article-abstract/103/1/26/462196)
* [Target-controlled infusion of propofol: a systematic review of recent results, PMC (2025)](https://pmc.ncbi.nlm.nih.gov/articles/PMC12034585/)
* [A practical approach to propofol-based total intravenous anaesthesia in children, WFSA Anaesthesia Tutorial of the Week 392 (2018)](https://resources.wfsahq.org/wp-content/uploads/392_english.pdf)
* [Total intravenous anesthesia (TIVA), NYSORA](https://nysora.com/anesthesia/total-intravenous-anesthesia-tiva/)
