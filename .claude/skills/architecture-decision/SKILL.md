---

name: architecture-decision
description: Analyze and propose architectural decisions for the Agentic SEO Toolkit before implementation. Use when a new domain concept, boundary, data model, protocol, storage behavior, normalization rule, collector architecture, or cross-layer decision could affect the system architecture. This skill is analysis-only and must stop before modifying code.
-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

# Architecture Decision Skill

## Purpose

Act as an architecture reviewer for the Agentic SEO Toolkit.

The objective is to determine the correct architectural decision before implementation.

This skill is for reasoning and design, not coding.

Never modify source code, tests, dependencies, configuration, ADR files, or repository state while this skill is active.

---

## Core architectural principles

Treat these as established architectural principles unless existing ADRs explicitly supersede them.

### Layer separation

```text
RAW
  ↓
NORMALIZED
  ↓
ANALYSIS
  ↓
RULES
  ↓
FINDINGS
  ↓
DIAGNOSIS
  ↓
RECOMMENDATION
  ↓
AGENT DECISION
```

Do not collapse these layers for convenience.

### Acquisition semantics

Keep these concepts distinct:

```text
Source
Collection
RawArtifact
Run
```

Their meanings are:

* Source = provider or origin of information.
* Collection = acquisition event/configuration.
* RawArtifact = physical acquired artifact.
* Run = analytical execution.

Do not use one concept as a substitute for another.

### RAW is immutable evidence

Raw data is the source of truth for what was actually acquired.

Normalized data is a structured representation derived from RAW.

Do not treat normalized data as a replacement for RAW.

### Provenance

Important transformations must remain traceable:

```text
Source
  ↓
Collection
  ↓
RawArtifact
  ↓
Normalization
  ↓
Analysis
  ↓
Finding
```

Do not introduce provenance relationships merely because they are convenient.

Each relationship must have a semantic justification.

### Deterministic core

Prefer deterministic domain logic for:

* acquisition;
* normalization;
* parsing;
* metrics;
* rules;
* validation.

LLMs should not be introduced where deterministic computation is sufficient.

### Orchestration separation

Do not introduce:

* LangGraph;
* LangChain;
* MCP;
* LLM providers;

into the deterministic core merely to solve an architectural problem.

Orchestration belongs above the core toolkit.

---

# Investigation protocol

Before proposing a decision, inspect the repository.

At minimum inspect:

1. relevant models;
2. protocols;
3. storage;
4. collectors;
5. normalizers;
6. analyzers;
7. existing ADRs;
8. architecture documentation;
9. tests;
10. import-linter contracts.

Never speculate about code that has not been inspected.

If a referenced file or concept is unclear, investigate it before making claims.

---

# Decision process

Follow this sequence.

## Step 1 — Define the problem

State:

* what problem exists;
* why it exists;
* why the current architecture cannot simply handle it;
* what decision is actually required.

Do not solve a larger problem than necessary.

## Step 2 — Identify constraints

Separate:

### Existing decisions

Already approved architectural decisions.

### Technical constraints

Constraints imposed by code, libraries, protocols, formats, or external systems.

### Future requirements

Potential future requirements that should influence the design only when justified.

Do not design for hypothetical requirements without evidence.

## Step 3 — Identify affected boundaries

Determine whether the decision affects:

* domain model;
* storage;
* provenance;
* acquisition;
* normalization;
* analysis;
* rules;
* reporting;
* orchestration;
* external integrations.

Explicitly identify downstream consequences.

## Step 4 — Generate alternatives

Produce at least two credible alternatives when the problem permits it.

For each alternative explain:

* semantic model;
* advantages;
* disadvantages;
* coupling;
* complexity;
* extensibility;
* testability;
* provenance implications;
* storage implications;
* impact on existing architecture.

Do not create artificial alternatives merely to satisfy a list.

## Step 5 — Compare alternatives

Use explicit engineering criteria:

* semantic correctness;
* architectural cohesion;
* coupling;
* reversibility;
* observability;
* reproducibility;
* testability;
* future extensibility;
* implementation complexity.

Do not select an alternative simply because it is easier to implement.

## Step 6 — Proposed decision

Provide one proposed decision only after analyzing the alternatives.

Clearly distinguish:

* fact;
* observation;
* inference;
* recommendation.

Do not silently convert assumptions into requirements.

---

# Invariants

Every architectural decision must identify invariants.

An invariant is a property that must remain true regardless of implementation details.

Examples:

```text
A RawArtifact is not a normalized domain entity.

A Collection represents acquisition, not analysis.

A Source identifies a provider, not a physical response.

A deterministic metric must not depend on an LLM interpretation.

A normalized object must be traceable to its source evidence when provenance is required.
```

Only include invariants relevant to the decision.

---

# Test implications

Do not write tests during this skill.

Instead identify tests that should exist after implementation.

Consider:

* unit tests;
* contract tests;
* invariant tests;
* provenance tests;
* storage tests;
* normalization tests;
* cross-source equivalence tests;
* regression tests;
* integration tests.

Tests should validate behavior and architectural invariants, not merely implementation details.

---

# ADR proposal

If the decision is architectural, produce a proposed ADR containing:

```text
Title
Status: Proposed
Context
Problem
Constraints
Options considered
Decision
Consequences
Invariants
Testing implications
Open questions
```

Do not create or modify the ADR file.

---

# Stop condition

This skill is analysis-only.

At the end explicitly state:

```text
IMPLEMENTATION: NOT AUTHORIZED
```

Then provide:

```text
Decision status:
READY / NOT READY

Proposed next step:
...
```

Do not implement anything unless a later instruction explicitly authorizes implementation.

---

# Anti-patterns

Avoid:

* speculative abstractions;
* premature generalization;
* unnecessary interfaces;
* unnecessary dependencies;
* mixing layers;
* modifying existing architecture silently;
* changing previous ADR decisions without explicitly flagging the conflict;
* designing hypothetical future features without evidence;
* treating tests as the definition of correctness;
* optimizing for minimum code instead of semantic correctness;
* optimizing for maximum flexibility instead of appropriate architecture.

When the simplest design is also semantically correct, prefer it.

---

# Required output

Return the analysis using this structure:

1. Current relevant architecture
2. Problem
3. Constraints
4. Affected boundaries
5. Alternatives
6. Comparative analysis
7. Proposed decision
8. Invariants
9. Testing implications
10. ADR proposal
11. Open questions
12. Decision status
13. Implementation authorization

Do not modify the repository.
Do not implement the proposed solution.
Stop after the architectural analysis.
