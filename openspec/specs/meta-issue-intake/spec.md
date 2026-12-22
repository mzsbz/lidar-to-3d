# meta-issue-intake Specification

## Purpose

Defines how a GitHub issue enters this repository's backlog: one sanctioned route (the raise gate script), whose refusal conditions make reading the existing backlog a precondition of filing rather than a courtesy; the three-verdict judgment rail that supplies the comparison the gate deliberately cannot make, invokable inline from the explore, propose, apply and archive rails as well as standalone; the parent-session/subagent ownership split that keeps issue writes user-authorized; the per-project kind-and-area label taxonomy every filing answers to; and the bounded close policy — normalized-title equality and nothing else — under which triage may retire an existing issue. It exists because nothing otherwise stands between a session and `issue create`, and an ungated backlog accumulates the same report filed two, three, five times, most of it unlabeled and uncommented, until the backlog stops being a list anyone reads. Complements `meta-change-lifecycle`, which owns the tracking-issue thread *after* an issue exists, and `meta-deepen-workflow`, which owns the parked deepening notes this capability's triage excludes.

## Requirements

### Requirement: One sanctioned route creates an issue

A new GitHub issue SHALL be created only by the raise gate script. No rail, command file, orchestrator stage, skill, or session SHALL invoke the issue-mutation CLI's create subcommand directly.

The rule covers people too: they file through `/opsx:raise`, not GitHub's web interface. The repository SHALL carry no issue templates, and SHALL turn blank issues off.

#### Scenario: A rail files through the gate

- **WHEN** any rail, stage, or session needs a new issue filed
- **THEN** it invokes the gate script with a title and staged body file, and does not invoke the issue-mutation CLI's create subcommand itself

#### Scenario: A direct create is a violation

- **WHEN** the repository is inspected for issue-creation call sites outside the gate script
- **THEN** none exist in any rail, command file, orchestrator stage, or skill

### Requirement: The gate is a synced script on Node built-ins

The gate SHALL be a harness-owned (`synced`) script under `scripts/`, invoked with a title and a path to a staged body file. It SHALL be written against Node built-in modules only, in keeping with every other shipped harness script, and SHALL shell out through `node:child_process` with argument arrays rather than shell strings.

#### Scenario: The gate's form is inspected

- **WHEN** the gate script is inspected
- **THEN** it is a `synced` file under `scripts/` that imports only Node built-in modules and shells out through `node:child_process` with argument arrays, never shell strings

### Requirement: The gate is verified by the harness test suite

Because the gate ships from the harness rather than from this repository's own source tree, it SHALL be verified by the harness repository's test suite. A consumer's TypeScript project configuration SHALL NOT be cited as evidence for it.

#### Scenario: The gate is verified upstream

- **WHEN** the gate's behavior is checked
- **THEN** the evidence is the harness repository's own test suite exercising it, not a consumer-side typecheck

### Requirement: The gate refuses to file until surfaced candidates are acknowledged

The gate SHALL refuse to create, exiting non-zero and writing nothing to GitHub, unless the caller has passed every surfaced candidate back as a `--checked <number>:"<reason>"` argument carrying a non-empty free-text reason. An acknowledgment set that omits a surfaced candidate SHALL be a refusal; a `--checked` entry naming a number the gate did not surface SHALL be reported and SHALL NOT satisfy any surfaced candidate.

#### Scenario: An unacknowledged candidate blocks the filing

- **WHEN** the gate surfaces three candidates and the caller acknowledges two
- **THEN** the gate exits non-zero naming the unacknowledged candidate, and no issue is created

#### Scenario: Full acknowledgment files the issue

- **WHEN** every surfaced candidate is acknowledged with a non-empty reason and the labels are valid
- **THEN** the gate creates the issue through the issue-mutation CLI and prints the resulting issue number

### Requirement: The gate surfaces candidates by local scoring over one backlog fetch

Before creating anything the gate SHALL fetch the open backlog once and score every open issue against the candidate title, and SHALL print each surfaced candidate with its number, title, and labels. Candidate scoring SHALL be computed locally over the fetched listing rather than delegated to the GitHub CLI's search relevance, so that the surfaced set is reproducible in review and assertable in a test against a stubbed listing.

#### Scenario: The surfaced set is reproducible

- **WHEN** the gate runs twice against an unchanged backlog with the same title
- **THEN** it surfaces the same candidate set both times

### Requirement: The gate requires a reason per candidate but does not judge it

The gate SHALL NOT judge a reason's quality — it cannot. It SHALL require that one exist for each surfaced candidate, and SHALL echo the acknowledgments into its output so a reviewer can read what the filer believed about each near miss.

#### Scenario: A bare number without a reason is not an acknowledgment

- **WHEN** the caller passes a `--checked` argument carrying a number and an empty reason
- **THEN** the gate exits non-zero, and no issue is created

### Requirement: Titles are normalized by a fixed procedure

The gate SHALL compute a normalized title by applying exactly these steps, in order, and no others: strip one leading conventional-commit prefix of the form `<type>: ` or `<type>(<scope>): `; lowercase; collapse internal whitespace runs to a single space; strip leading and trailing whitespace and trailing sentence punctuation.

#### Scenario: A conventional-commit prefix does not make a title new

- **WHEN** the candidate title is the plain sentence form of an open issue whose title carries a `<type>(<scope>): ` prefix and differs from it in nothing else
- **THEN** the two normalize to the same string, the gate refuses unconditionally, and no issue is created

### Requirement: Title equality is exact, never fuzzy

Normalization SHALL NOT stem, expand synonyms, or apply any fuzzy or edit-distance measure. Two titles are equal under this rule only when their normalized forms are byte-equal.

#### Scenario: A near-miss title is surfaced, not refused

- **WHEN** the candidate title shares vocabulary with an open issue but normalizes to a different string
- **THEN** the gate surfaces it as an acknowledgeable candidate rather than refusing unconditionally

### Requirement: A normalized-title match is an unconditional refusal

When the candidate's normalized title is byte-equal to that of any open issue, the gate SHALL refuse with a distinct non-zero exit status and create nothing. This refusal SHALL NOT be clearable by any `--checked` argument, and no flag SHALL override it.

#### Scenario: The unconditional refusal cannot be acknowledged away

- **WHEN** a caller passes a `--checked` argument naming the normalized-title match
- **THEN** the gate still refuses with its normalized-title exit status and creates nothing

### Requirement: The gate reports each refusal class with its own exit status

The gate SHALL distinguish its outcomes by exit status so a programmatic caller can branch on the reason without parsing prose: zero for a completed create, comment, or dry run; one for a usage error, an unreadable body file, a missing or malformed taxonomy file, or a failed CLI invocation; and a distinct non-zero status for each of the four refusal classes — unacknowledged candidates, normalized-title match, an invalid label set, and an unreadable title or body.

#### Scenario: An orchestrator branches on the refusal class

- **WHEN** an unattended caller invokes the gate and receives the normalized-title refusal status
- **THEN** it can distinguish that outcome from an unacknowledged-candidate refusal and from a usage error without reading the gate's output text

### Requirement: The gate can append to an existing issue instead of filing

The gate SHALL accept a mode that appends the staged body as a comment on a named existing issue rather than creating a new one, performing the comment through the issue-mutation CLI. In that mode the candidate-acknowledgment and normalized-title refusals SHALL NOT apply, because nothing new enters the backlog.

The gate SHALL also accept a dry-run mode that prints the surfaced candidates and the action it would take, and writes nothing to GitHub.

#### Scenario: A finding lands on the issue that already owns it

- **WHEN** the gate is invoked in comment mode naming an existing open issue with a staged body file
- **THEN** it appends the body as a comment on that issue, creates no new issue, and prints the commented-on issue's number

#### Scenario: A dry run writes nothing

- **WHEN** the gate is invoked in dry-run mode
- **THEN** it prints the surfaced candidates and its intended action, and performs no GitHub mutation

### Requirement: An issue is written for a person, and the gate refuses the mechanical tells that it was not

An issue's title SHALL be one plain-language sentence stating the problem, and its body SHALL open with a `## Summary` section in plain language that a reader can act on without opening the repository. A tracking issue's title SHALL state the problem the change addresses, never the change name; the change name lives on the body's first line. This applies to every issue the gate creates; a comment appended to an existing issue is exempt.

#### Scenario: A tracking issue keeps its slug on the first line

- **WHEN** the propose rail files a tracking issue whose body begins `Tracking issue for change \`<name>\`.` followed by a non-empty `## Summary`
- **THEN** the gate accepts the body, and the title is a plain sentence about the problem rather than the change name

#### Scenario: Comment mode is exempt

- **WHEN** the gate is invoked in comment mode with a free-form body
- **THEN** no readability check applies

### Requirement: The gate enforces only the mechanical readability clauses

Because the gate cannot judge prose, it SHALL enforce the mechanical clauses of the rule and no more, so that a refusal is auditable by reading the clause it names. It SHALL report every violation it finds in one run, name the clause each violation tripped, and exit with its own distinct status. These checks SHALL run before the backlog is read.

#### Scenario: Every violation is reported before the backlog is read

- **WHEN** the gate is invoked with a title and a body that each trip a mechanical clause
- **THEN** it reports every violation in that one run, names the clause each tripped, exits with the readability status, and has not read the backlog

### Requirement: The gate refuses code-shaped titles

The gate SHALL refuse a title that contains a backtick, a slash between non-space characters, a source-file extension, a leading conventional-commit prefix, a camelCase identifier, an identifier containing an underscore, or a token with two or more hyphens; a title that is a single token; and a title longer than one hundred characters.

#### Scenario: A code-shaped title is refused

- **WHEN** the gate is invoked with a title such as `fix(narrator): rest beats invent travel; no lint covers it` or the bare change name `testing-relook-prompt-variant-arms`
- **THEN** it refuses with the readability status, names each clause the title tripped, and creates nothing

### Requirement: The gate refuses a body without a leading Summary

The gate SHALL refuse a body whose first heading is not exactly `## Summary`, whose Summary section has no content, or which carries more than one non-blank line before that heading.

#### Scenario: A body without a leading Summary is refused

- **WHEN** the gate is invoked with a body whose first heading is `## Problem`
- **THEN** it refuses with the readability status and creates nothing

### Requirement: The plain-language judgment lives in the raise rail

The judgment half — what plain language is, with worked before-and-after examples — SHALL live in the raise rail, which every filing route reads.

#### Scenario: A filer reads the plain-language guidance

- **WHEN** a filing route needs to judge whether a title or Summary is plain language
- **THEN** the guidance and its worked before-and-after examples are found in the raise rail, which that route reads

### Requirement: The label taxonomy is per-project configuration the gate enforces

The gate SHALL refuse to create an issue that does not carry exactly one label from the project's kind set and exactly one from its area set.

Extending either set SHALL be an edit to the taxonomy file against its schema, never an ad-hoc label creation, so that "which area is this?" stays a question with a fixed set of valid answers.

#### Scenario: An unlabeled filing is refused

- **WHEN** the gate is invoked with no labels, or with a kind label but no area label
- **THEN** it refuses and creates nothing

#### Scenario: A label outside the taxonomy is refused

- **WHEN** the gate is invoked with a label that is in neither the project's kind set nor its area set
- **THEN** it refuses and creates nothing

### Requirement: The taxonomy file is resolved like other project configuration

The kind and area sets SHALL be read from a project-owned (`scaffold`) JSON configuration file at the repository root, resolved the way the harness's other synced scripts resolve project configuration: by walking up from the script's own directory to the directory holding the harness manifest, and reading the configuration file from there.

#### Scenario: The gate finds the taxonomy file at the repository root

- **WHEN** the gate needs the label taxonomy
- **THEN** it walks up from its own directory to the directory holding the harness manifest and reads the taxonomy file from there

### Requirement: The taxonomy file is JSON and a sibling of the pin file

The taxonomy file is JSON rather than YAML because the gate uses Node built-ins only and SHALL NOT take a parser dependency. It SHALL be a sibling of the harness pin file rather than a key inside it, because the sync tool rewrites the pin file on every pin bump and hand-maintained taxonomy there would be clobbered.

#### Scenario: A pin bump leaves the taxonomy intact

- **WHEN** the sync tool rewrites the harness pin file on a pin bump
- **THEN** the taxonomy, held in its own sibling JSON file, is not rewritten, and the gate reads it with no parser dependency

### Requirement: The taxonomy file declares the closed sets, exclusions and cutoff

The file SHALL declare the closed `kind` and `area` sets, the labels whose issues are excluded from triage, and the scoring cutoff at which a candidate is surfaced — the last being per-project because backlog vocabulary differs between repositories. A missing or malformed file SHALL be a usage-class failure, not a silent acceptance of any label.

#### Scenario: A missing taxonomy file fails loudly

- **WHEN** the gate runs in a repository whose taxonomy file is absent or malformed
- **THEN** it exits with its usage-class status and creates nothing, rather than accepting the caller's labels unchecked

### Requirement: The raise rail supplies the judgment and never writes to GitHub

Judgment about whether a candidate is new SHALL live in a harness-owned rail — a command file and a subagent definition — separate from the gate script that performs the write. The rail SHALL NOT close any issue under any verdict.

#### Scenario: The rail judges and the gate writes

- **WHEN** the rail reaches any verdict
- **THEN** the rail closes no issue, and any resulting write is performed by the gate script rather than by the rail

### Requirement: The raise rail emits exactly one of three verdicts

The rail SHALL read the open backlog once (number, title, labels, and opening paragraph per issue), compare the candidate against it, and emit exactly one of three verdicts:

- **`file`** — the candidate is new; the verdict carries the chosen kind and area labels and the acknowledgment reasons for every surfaced candidate;
- **`comment-on <n>`** — the candidate belongs on an existing issue;
- **`duplicate-of <n>`** — the candidate is already filed; the rail stops and nothing is filed or closed.

#### Scenario: A duplicate stops the rail

- **WHEN** the rail judges the candidate already filed as an open issue
- **THEN** it emits `duplicate-of` naming that issue, stages no filing, and no issue is created or closed

#### Scenario: The rail proposes labels from the project taxonomy

- **WHEN** the rail reaches a `file` verdict
- **THEN** the verdict names exactly one kind and one area label drawn from the project's configured sets

### Requirement: The raise rail's subagent pins its own routing

The rail's subagent definition SHALL pin both routing axes — model and effort — in its own frontmatter rather than at the call site, because the agent-spawning tool carries no effort parameter.

#### Scenario: The subagent's routing comes from its frontmatter

- **WHEN** the rail's subagent definition is inspected
- **THEN** its frontmatter names both its model and its effort, and no call site supplies either

### Requirement: The raise rail is invokable inline from the other rails

The rail SHALL be invokable both as a standalone command and inline from within another rail via the skill-invocation mechanism, because findings are generated inside other rails and a gate that must be remembered separately is a gate that is skipped.

#### Scenario: A parent-session rail files directly

- **WHEN** the explore rail invokes the rail inline and reaches a `file` verdict
- **THEN** the parent session may invoke the gate and perform the write within the same rail run

### Requirement: The caller's context decides who performs the write

The write SHALL be performed according to the caller's context, and this SHALL follow the repository's standing bar on subagent issue writes rather than a rail-specific rule:

- a **parent-session caller** — the standalone command, or a rail that runs in the parent session — MAY invoke the gate and perform the write itself;
- a **subagent caller** SHALL stage its verdict and the issue body and stop, performing no GitHub write.

#### Scenario: A subagent stages rather than writes

- **WHEN** the propose or apply subagent invokes the rail inline and reaches a `file` verdict
- **THEN** it writes the verdict and body to staged files and returns, having performed no GitHub mutation

### Requirement: A subagent stages each finding as a numbered pair

A subagent caller SHALL stage its verdict and the issue body as a numbered pair of files in a staging folder that version control ignores, so several findings in one run never overwrite one another and no staged file enters a commit.

#### Scenario: Two findings in one run stay separate

- **WHEN** a subagent stages two findings in the same run
- **THEN** each finding has its own numbered verdict and body pair, neither overwrites the other, and neither appears in the subagent's commits

### Requirement: The parent files each staged pair through the gate

The parent SHALL invoke the gate against each staged pair and remove the pair once it is filed.

#### Scenario: The parent performs a subagent's staged write

- **WHEN** the parent session receives a staged `file` verdict from a subagent
- **THEN** it runs the gate with the staged body, title, labels, and acknowledgments, the gate performs the create, and the parent removes the staged pair

### Requirement: The staged verdict is machine-readable

The staged verdict SHALL be machine-readable and SHALL carry the verdict, the referenced issue number where the verdict names one, and for a `file` verdict the chosen labels and the acknowledgment reasons.

#### Scenario: A staged verdict carries what the gate needs

- **WHEN** a subagent stages a verdict
- **THEN** the staged verdict file parses as data carrying the verdict, the referenced issue number for `comment-on` or `duplicate-of`, and for `file` the chosen labels and acknowledgment reasons

### Requirement: A hook enforces the bar on subagent issue writes

The bar on subagent issue writes SHALL be enforced mechanically, by a tool-use hook that refuses a subagent's issue write before it runs, rather than resting on rail prose alone. The hook SHALL let the parent session through untouched.

#### Scenario: A subagent's direct issue write is refused

- **WHEN** a subagent runs an issue-mutation command or the gate script
- **THEN** the hook refuses the command before it runs and tells the subagent to stage instead

### Requirement: The raise rail is hooked into the four finding-generating rails

The rail SHALL be hooked into the four rails that generate filing-worthy findings: the explore rail, where an exploration surfaces a finding; the propose rail's tracking-issue step; the apply rail, for off-scope findings and surviving threads; and the archive rail, for the surviving threads its pull request names. In each case the hook SHALL be conditional on there being something to file.

#### Scenario: The archive rail's surviving threads route through the gate

- **WHEN** the archive rail finds a surviving thread that has no issue
- **THEN** the parent files it through the rail and gate rather than through a bare create

### Requirement: Triage closes an issue only on normalized-title equality

A triage pass — a one-time backfill over an existing backlog, or any later application of this capability's judgment to issues already open — SHALL close an existing issue only when its normalized title is byte-equal to that of another open issue, under the same normalization the gate applies. The newer of the pair is the one closed, and the closing comment SHALL name the surviving issue.

#### Scenario: A mechanically identical duplicate is closed

- **WHEN** triage finds two open issues whose normalized titles are byte-equal
- **THEN** the newer is closed with a comment naming the survivor

### Requirement: Triage cross-links a symptom cluster without closing it

An issue that shares an underlying problem with others but whose normalized title differs SHALL receive a cross-link comment naming the cluster, and SHALL NOT be closed. Judgment may cluster; only mechanical equality may retire.

#### Scenario: A symptom cluster is cross-linked, not closed

- **WHEN** triage identifies three open issues as three reports of one problem with three distinct normalized titles
- **THEN** each receives a cross-link comment naming the cluster, and none is closed

### Requirement: Triage excludes issues with an excluded label

Issues carrying a label named in the taxonomy file's exclusion list SHALL be excluded from triage entirely — those are parked notes under `meta-deepen-workflow`, not backlog.

#### Scenario: Excluded labels are untouched

- **WHEN** a triage pass runs over the open backlog
- **THEN** no issue carrying a label from the taxonomy file's exclusion list is labeled, commented, or closed by it

### Requirement: Triage writes only after a reviewed dry-run report

A triage pass SHALL produce a committed dry-run report under `docs/reports/` — naming every cluster and its members, every proposed comment, every proposed label, and every proposed close with the normalized titles that justify it — and that report SHALL be reviewed before any write is performed. The write half SHALL be run by the parent session.

#### Scenario: Nothing is written before the report is read

- **WHEN** a triage pass runs
- **THEN** its dry-run report is committed and reviewed before its write half runs

### Requirement: Triage closing is a bounded exception

Nothing in this capability SHALL change issue *closure* in the change lifecycle, which `meta-change-lifecycle` assigns solely to `change.mjs finish`. A triage pass's duplicate-closing is a bounded exception, not a standing power.

#### Scenario: Lifecycle closure stays with the change script

- **WHEN** a change's tracking issue is to be closed at the end of its lifecycle
- **THEN** `change.mjs finish` closes it, and triage's only closing power remains retiring normalized-title duplicates within a triage pass
