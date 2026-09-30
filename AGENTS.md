# AGENTS.md

## Purpose

This repository is the Agentic SEO Toolkit.

It is a specification-driven, evidence-oriented system for enterprise SEO and AI Visibility auditing.

The repository must preserve:

- semantic correctness;
- provenance;
- reproducibility;
- source authority;
- architectural integrity;
- auditability;
- deterministic behaviour where applicable.

The system is designed to evolve from deterministic data processing into agentic orchestration.

Agents must operate within the architecture and specifications defined by the repository.

---

# 1. Core Principle

## No implementation without specification.

Do not implement a capability merely because:

- a source provides a field;
- an API exposes an endpoint;
- a tool has a feature;
- a model could represent the concept;
- an implementation appears technically convenient.

Before implementation, establish:

1. the audit problem;
2. the required evidence;
3. the source;
4. the source authority;
5. the semantics;
6. the provenance requirements;
7. the canonical representation;
8. failure and absence semantics;
9. validation criteria.

---

# 2. Specification-Driven Development

The project follows this lifecycle:

DISCOVER
→ SPECIFY
→ VERIFY
→ DECIDE
→ AUTHORIZE
→ IMPLEMENT
→ TEST
→ VALIDATE
→ FREEZE / REVISE

A capability must not skip these stages.

## Specification states

### DRAFT

The specification is being developed.

Implementation is forbidden.

### UNDER_REVIEW

The specification is being critically reviewed.

Implementation is forbidden.

### BLOCKED

A required dependency, verification, decision or evidence is missing.

Implementation is forbidden.

### VERIFIED

The specification has sufficient evidence and its semantics have been verified.

This does not automatically authorize implementation.

### AUTHORIZED

The specification has passed the required architecture and verification gates.

Implementation is permitted.

### IMPLEMENTED

The authorized specification has been implemented.

Implementation is not considered complete until validation succeeds.

### VALIDATED

Implementation has passed its defined validation criteria.

### FROZEN

The specification and implementation are considered stable.

Changes require a new decision/revision.

---

# 3. Implementation Gate

Before writing code, determine the specification status.

Allowed:

VERIFIED
+
AUTHORIZED

Not allowed:

DRAFT
UNDER_REVIEW
BLOCKED

A task explicitly marked:

IMPLEMENTATION: NOT AUTHORIZED

must not result in implementation.

Do not circumvent the gate by creating:

- temporary code;
- experimental collectors;
- partial models;
- provisional adapters;
- "just to test" implementations.

If implementation is blocked, continue with analysis, verification or specification only.

---

# 4. Source Integration Principle

For every external source or tool:

audit question
→ required evidence
→ source
→ collection
→ raw artifact
→ normalized data
→ analysis
→ finding
→ diagnosis
→ recommendation

Do not begin with the source's schema.

The source does not define the canonical model.

The audit problem defines the required evidence.

---

# 5. Source Authority

Always identify the authoritative source for a concept.

Examples:

GSC
→ Google Search performance and Google indexing information

GA4
→ analytics

CrUX
→ real-user field performance

Crawler / HTTP source
→ HTTP response and fetched representations

Screaming Frog
→ observations and interpretations produced by Screaming Frog

The Toolkit must not silently convert a tool interpretation into a canonical fact.

Example:

Screaming Frog Indexability
≠
Google indexing state

---

# 6. Data Classification

External data must be evaluated using these categories:

## RAW

Original source evidence preserved without assigning canonical semantics.

## NORMALIZED

Semantically stable evidence represented in the Toolkit's canonical model.

## ANALYSIS

Derived measurements or relationships calculated by the Toolkit.

## TOOL-SPECIFIC

Interpretations, proprietary metrics, heuristics or classifications belonging to the source/tool.

## NOT NEEDED

Data that has no justified role in the current audit architecture.

Do not normalize a field merely because:

- it exists in a source;
- a model could contain it;
- it looks useful.

Normalization requires semantic justification.

---

# 7. Canonicalization Rule

Use:

audit concept
=
evidence
+
semantics
+
authority
+
reproducibility

A canonical model must not become a mirror of a vendor's export schema.

One source column does not imply one canonical field.

---

# 8. RAW First

When semantics are uncertain:

preserve evidence as RAW.

Do not guess.

Use explicit unknown/unavailable semantics where required.

If a value cannot be interpreted safely, mark it as unknown or retain it as RAW rather than inventing meaning.

---

# 9. Provenance

Every transformation must preserve sufficient lineage to answer:

- where did this data come from?
- which collection produced it?
- which raw artifact produced it?
- which transformation produced it?
- which version/configuration was involved?
- what did the system know at that time?

Never discard provenance for convenience.

---

# 10. Source ≠ Collection ≠ RawArtifact ≠ Collector

These concepts must remain separate.

### Source

Persistent provider/source identity.

### Collection

A logical acquisition of evidence from a source using a capability and parameter set.

### RawArtifact

The physical evidence acquired during a Collection.

### Collector

The software responsible for acquiring evidence.

A provider/tool must not be represented as a RawArtifact.

---

# 11. Collection and Run

RAW acquisition belongs to a Collection.

Analysis belongs to a Run.

Do not store raw acquisition data under a Run merely because the Run triggered the acquisition.

Architecture:

Collection
→ RawArtifact

Run
→ consumes Collections
→ produces observations, metrics, findings and reports

---

# 12. Append-Only Data

Historical evidence must not be silently overwritten.

Use revisions where the architecture requires versioned entities.

Raw evidence is immutable.

Historical revisions must remain auditable.

Never mutate historical state merely to make the current state convenient.

---

# 13. Architecture Changes

Do not silently modify architecture.

If a task requires changing:

- data models;
- invariants;
- lifecycle;
- provenance;
- storage;
- source authority;
- absence semantics;
- cross-layer dependencies;
- architectural contracts;

stop implementation and use the architecture-decision process.

Architecture decisions must be explicit and traceable.

---

# 14. Skills

Before performing specialized work, inspect the relevant skill.

Examples:

- source integration;
- architecture decisions;
- testing;
- research methodology.

The `source-integration-protocol` must be followed for new external sources/tools.

Do not duplicate or override architectural rules inside individual source integrations.

---

# 15. Verification

Distinguish:

[F] documented fact
[O] observation from real data
[I] inference
[H] hypothesis
[VR] verification required
[R] recommendation

Never silently promote:

[H] → [F]

or:

[I] → [F]

If evidence is insufficient, explicitly state the uncertainty.

---

# 16. Tests

Implementation must include appropriate validation.

Prefer:

- deterministic unit tests;
- contract tests;
- fixture-based integration tests;
- invariants;
- idempotency tests;
- provenance tests;
- schema validation.

Tests must validate the specification, not merely increase coverage.

---

# 17. External Sources

When reviewing an external tool:

1. inspect official documentation;
2. inspect the actual dataset/API schema;
3. inspect real examples where available;
4. determine source capabilities;
5. determine semantic meaning;
6. identify source authority;
7. identify limitations;
8. classify evidence;
9. identify gaps;
10. define verification requirements.

Never assume a current vendor feature existed in an older version.

---

# 18. No Premature Agentic Architecture

Do not introduce:

- LLM agents;
- LangGraph;
- LangChain;
- autonomous decision loops;
- dynamic tool selection;

until the deterministic foundations and specifications require them.

Agentic orchestration is a later architectural layer.

---

# 19. Repository State

Before starting substantial work:

1. read `PROJECT_STATE.md`;
2. inspect relevant architecture documentation;
3. inspect relevant decisions;
4. inspect relevant specifications;
5. inspect the current git state;
6. identify the current implementation gate.

Do not rely solely on conversation history.

The repository is the project's durable source of truth.

---

# 20. Updating Project State

When a significant decision, verification, implementation or gate changes project status:

update `PROJECT_STATE.md`.

Do not record every conversation.

Record changes to:

- architecture;
- specifications;
- decisions;
- verification status;
- implementation status;
- blockers;
- authorized next actions.

---

# 21. Commits

Do not commit automatically.

A commit is appropriate only after:

- implementation is authorized;
- tests pass;
- validation passes;
- repository state is understood;
- requested documentation/state updates are complete.

Never push unless explicitly requested.

---

# 22. Final Rule

When uncertain:

STOP.

Do not guess.

Do not implement around the uncertainty.

Identify:

1. what is unknown;
2. why it matters;
3. what evidence is needed;
4. how it can be verified;
5. whether an architecture decision is required.

The objective is not speed of implementation.

The objective is correctness of the system.

---

# 23. Confidentiality and Data Governance

Confidentiality and data-handling rules are defined in `docs/DATA_GOVERNANCE.md`.

That document is the normative source for this repository. Read it before handling client data, real exports, crawls, credentials or any public output.