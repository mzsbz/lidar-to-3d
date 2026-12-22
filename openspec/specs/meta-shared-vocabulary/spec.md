# meta-shared-vocabulary Specification

## Purpose

Ensures every closed vocabulary — a finite set of string literals consumed as both a static type and a runtime list or schema enum — has exactly one definition site, with all other representations derived from it. Hand-writing the same enum twice (a union type beside a schema enum, an inline enum in a wire schema beside its type, a const declared in three files) is a silent-drift hazard: widen one copy, forget the other, and the mismatch ships. This capability fixes the single definition site per closed vocabulary, places each vocabulary in the module that already owns its domain, and pins the member lists with a characterization test so a transcription slip fails loud.

## Requirements

### Requirement: Closed vocabularies have exactly one definition site

Every closed vocabulary (a finite set of string literals consumed as both a static type and a runtime list or schema enum) SHALL have exactly one definition site, with all other representations derived from it. Vocabularies that already satisfy the invariant are members of it, not exceptions.

#### Scenario: Widening a vocabulary is a one-site edit

- **WHEN** a new member is added to a single-sourced vocabulary at its definition site
- **THEN** every consumer — the derived type, the consuming wire schema, and any runtime iteration — reflects the new member with no second edit site, and no hand-written copy exists to fall stale

### Requirement: The definition site is a shared module

The project SHALL designate one shared definition site per closed vocabulary: the module that owns that vocabulary's domain. This capability fixes the *rule*, not a hard path; which module that is follows from `Vocabulary placement follows the existing owner module`.

#### Scenario: A new vocabulary gets its site

- **WHEN** a closed vocabulary is added
- **THEN** in a monorepo its site is normally a module inside the shared package that both the runtime and the consuming apps import
- **AND** in a single-package repository it is a single module under the package's source root

### Requirement: The definition uses one idiom that serves both uses

A vocabulary SHALL be defined once in a form that yields both the static type and the runtime list. A language with a native enum that serves both uses defines it there. In TypeScript two idioms are admitted, chosen by consumer need: schema-first and const-tuple-first.

#### Scenario: Schema-first in TypeScript

- **WHEN** the authoritative consumer is a schema
- **THEN** a runtime-schema enum (e.g. a `z.enum` under Zod) is the source and the static type is inferred from it (`z.infer<typeof XSchema>`)

#### Scenario: Const-tuple-first in TypeScript

- **WHEN** a runtime list is iterated
- **THEN** an `as const` tuple is the source, the type is `(typeof X)[number]`, and any schema enum derives from it (`z.enum(X)`)

### Requirement: A vocabulary is never restated by hand

A hand-written union type that restates a vocabulary defined elsewhere SHALL NOT exist. Consuming schemas (wire/persistence schemas, command-argument schemas) SHALL import the vocabulary's source rather than inlining an equivalent enum.

#### Scenario: A second hand-written copy is a defect

- **WHEN** a review finds a union type, an inline schema enum, or an app-local const restating a vocabulary that has a definition site elsewhere
- **THEN** that copy is a violation of this capability and SHALL be replaced with a derivation from (or an import of) the single source

### Requirement: Vocabulary placement follows the existing owner module

A vocabulary's single source SHALL live in the module that already owns its domain, honoring the shared package's existing import direction. Placement SHALL NOT invert an existing import edge: when the owning module sits *below* a module that needs the vocabulary's type, the lower module keeps the definition and the higher one derives the type from it (a type-only import or indexed access), rather than the definition moving up and creating a cycle.

#### Scenario: Command-argument vocabulary is consumable without a cycle

- **WHEN** an upper module needs a vocabulary's type and an application needs the same vocabulary's runtime member list, while the vocabulary's owning module sits below the upper module in the import graph
- **THEN** both derive from the owning module — the upper module via a type-only import, the application via a value import — and no module imports from above it

### Requirement: Placement conventions are recorded

Where a project fixes placement conventions per vocabulary family (primitives, wire/log shapes, command arguments), those conventions SHALL be recorded in this specification, so a later change places a new vocabulary the same way.

#### Scenario: A later change adds a vocabulary to a known family

- **WHEN** a change adds a vocabulary to a family whose placement is recorded here
- **THEN** the vocabulary is placed as the recorded convention says

### Requirement: Vocabulary characterization pins guard the member lists
The shared package SHALL carry a characterization test (e.g. `<shared>/__tests__/vocabularies.test.ts`) that pins each single-sourced vocabulary's exact member list against a hard-coded expected array, and asserts the cross-source identities that would otherwise be duplicate hand-copies (each consuming schema's enum options equal the source vocabulary's members). Widening a vocabulary SHALL update the corresponding pin in the same change — the red pin is the intentional-edit acknowledgment.

#### Scenario: Transcription slip during a vocabulary edit fails loud

- **WHEN** a vocabulary's member list changes (a member added, removed, or reordered) without the matching pin update
- **THEN** the characterization test goes red naming the drifted vocabulary, and CI blocks the change until the pin is deliberately updated
