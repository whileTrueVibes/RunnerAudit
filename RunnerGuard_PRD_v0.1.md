# RunnerGuard --- Product Requirements Document

**Document status:** Draft v0.1\
**Product type:** Open-source, local-first CLI security auditor\
**Target platform:** GitLab Runner using the Docker Executor\
**Implementation language:** Python 3.12+\
**Initial interface:** Command-line interface (CLI)\
**Proposed license:** Apache License 2.0\
**Working name:** RunnerGuard (subject to name, package, domain, and
trademark checks)

------------------------------------------------------------------------

## 1. Executive Summary

RunnerGuard is a local-first command-line tool that audits a GitLab
Runner `config.toml` file for potentially unsafe Docker Executor
configuration.

It helps self-managed GitLab administrators identify risky runner
settings, understand why each setting matters, and receive practical
remediation guidance. The first release focuses only on GitLab Runner
with the Docker Executor. It does not connect to GitLab, contact a
Docker daemon, modify configuration, or transmit configuration data.

The MVP is intentionally narrow: parse a configuration file, evaluate a
curated set of security rules, and produce actionable terminal and JSON
reports.

## 2. Problem Statement

Self-managed GitLab Runner installations can expose the runner host,
other workloads, or sensitive resources when Docker Executor settings
are overly permissive. Examples include privileged containers, dangerous
host mounts, Docker socket exposure, host namespace sharing, and
excessive Linux capabilities.

Administrators may not know which settings are risky, why they matter,
or how to reduce the risk without breaking their build workloads.
Existing general-purpose configuration checks may not provide focused,
understandable guidance for this specific configuration surface.

RunnerGuard aims to make a first-pass review fast, repeatable, local,
and understandable.

## 3. Product Goals

1.  Detect a focused set of high-impact security risks in GitLab Runner
    Docker Executor configuration.
2.  Explain each finding in plain language, with evidence and
    remediation guidance.
3.  Run locally without GitLab credentials, network access, or a Docker
    daemon.
4.  Produce both human-readable terminal output and machine-readable
    JSON.
5.  Be safe by default: read-only, no automatic remediation, and no
    configuration upload.
6.  Establish a reliable open-source foundation with tests,
    documentation, CI, and a transparent rule catalogue.

## 4. Non-Goals for MVP

The MVP will not:

-   Audit GitLab Runner executors other than Docker.
-   Audit `.gitlab-ci.yml`, GitLab projects, groups, or repository
    source code.
-   Connect to GitLab APIs or require a GitLab token.
-   Connect to or inspect a Docker daemon, host, container, or live
    runner process.
-   Perform penetration testing, exploit validation, runtime monitoring,
    or compliance certification.
-   Automatically edit `config.toml`, restart services, or apply
    remediations.
-   Scan secrets, environment variables, job logs, container images, or
    dependencies.
-   Provide a web UI, hosted service, dashboard, or multi-user server.
-   Guarantee that a configuration is secure or that all possible risks
    are detected.

## 5. Target Users and Primary Use Cases

### Primary users

-   Administrators of self-managed GitLab instances.
-   DevOps and platform engineers responsible for GitLab Runner.
-   Small teams using GitLab Runner with Docker Executor who need a
    quick configuration review.
-   Security engineers performing an initial review of CI runner
    isolation.

### Core use cases

1.  An administrator runs RunnerGuard against a local copy of
    `config.toml` before deploying a runner.
2.  An engineer checks a proposed configuration change during review.
3.  A security engineer runs the scanner in a local or CI workflow and
    archives the JSON report.
4.  A team uses rule IDs to discuss, track, and remediate specific
    configuration risks.

## 6. Scope and Supported Environment

### In scope

-   GitLab Runner `config.toml`.
-   One or more `[[runners]]` entries.
-   Runner-level `executor = "docker"` selection.
-   Docker Executor configuration under `[runners.docker]`.
-   Global settings only where they materially affect interpretation of
    a Docker Executor finding.
-   TOML syntax and structural validation.
-   Local file input and report output.

### Initial compatibility target

-   Python 3.12 or newer.
-   Windows, macOS, and Linux where supported by the chosen Python
    dependencies.
-   GitLab Runner configuration format documented for supported GitLab
    Runner versions.
-   GitLab Runner installed on a self-managed host; RunnerGuard itself
    does not need to run on that host.

The first release should document the GitLab Runner versions used to
validate fixtures. Compatibility must be tested against representative
configuration examples rather than assumed from the Python version.

## 7. Functional Requirements

### FR-01: Read configuration safely

-   Accept a path to a `config.toml` file.
-   Read the file without modifying it.
-   Parse TOML using Python's standard-library `tomllib` where possible.
-   Report missing files, permission errors, invalid TOML, and
    unsupported structures clearly.
-   Never print secret-like values or dump the complete configuration in
    error output.

### FR-02: Identify Docker Executor runners

-   Support multiple `[[runners]]` entries.
-   Identify each runner by a safe display label, preferring a
    non-sensitive name or a generated index.
-   Evaluate Docker-specific rules only for runners whose executor is
    `docker`.
-   Report non-Docker runners as skipped, not as secure.
-   If a runner's executor is missing or malformed, report that it could
    not be evaluated.

### FR-03: Evaluate security rules

-   Use a versioned rule catalogue.
-   Each rule must define: stable ID, title, severity, description,
    rationale, detection logic, evidence format, remediation, and
    references.
-   Findings must identify the runner index or safe runner label and the
    relevant configuration key.
-   Findings must distinguish a definite unsafe setting from a
    context-dependent recommendation.
-   A rule must not claim exploitability solely from a configuration
    value unless that conclusion is justified.

### FR-04: Terminal report

Display:

-   Number of runners discovered, scanned, and skipped.
-   Counts by severity.
-   Findings grouped by severity.
-   Rule ID, affected runner, configuration key, concise evidence, and
    remediation summary.
-   A clear result when no findings are detected, with a note that this
    is not proof of security.

### FR-05: JSON report

-   Support writing a JSON report to a specified file.
-   Include tool version, scan timestamp, input file identifier (not
    file contents), summary counts, findings, and rule metadata needed
    for downstream processing.
-   Use a documented schema version.
-   Do not include raw configuration contents, credentials, tokens, or
    unrelated values.
-   Ensure stable field names and deterministic ordering where
    practical.

### FR-06: Exit codes

Proposed exit-code contract:

  -----------------------------------------------------------------------
                                      Code Meaning
  ---------------------------------------- ------------------------------
                                         0 Scan completed; no findings at
                                           or above the configured
                                           failure threshold

                                         1 Scan completed; findings meet
                                           or exceed the configured
                                           failure threshold

                                         2 Input, parsing, or usage error

                                         3 Internal scanner error
  -----------------------------------------------------------------------

The default failure threshold should be `high` or higher. The exact
default must be finalized before v0.1.0 and documented. A successful
scan with warnings only should not fail by default.

### FR-07: Rule selection and suppression

For MVP:

-   Allow listing available rules.
-   Allow selecting a minimum severity threshold for display and
    exit-code evaluation.
-   Do not implement broad inline suppression or ignore files in the
    first release.
-   If suppression is later added, require a reason and make suppressed
    findings visible in the report.

### FR-08: Read-only guarantee

-   No command may write to the source `config.toml`.
-   No automatic fix or mutation feature in MVP.
-   Output files may be created only when the user explicitly requests a
    report destination.
-   Tests must verify the input file hash is unchanged after a scan.

## 8. Initial Security Rule Catalogue

The following are candidate rules for v0.1.0. Final severity and
detection semantics must be reviewed against official GitLab Runner and
Docker documentation before release.

  -----------------------------------------------------------------------------------------------
  Rule ID           Setting / condition                Initial severity  Detection intent
  ----------------- ---------------------------------- ----------------- ------------------------
  RG001             `privileged = true`                Critical          Flag privileged Docker
                                                                         containers because they
                                                                         substantially weaken
                                                                         container isolation.

  RG002             Docker socket bind mount, such as  Critical          Flag access to the host
                    `/var/run/docker.sock`                               Docker daemon through a
                                                                         mounted socket.

  RG003             Sensitive host path bind mounts    High or Critical  Flag host filesystem
                                                                         paths mounted into build
                                                                         containers; severity
                                                                         depends on source path
                                                                         and access mode.

  RG004             `pid = "host"` or equivalent host  High              Flag host PID namespace
                    PID namespace setting                                sharing.

  RG005             `network_mode = "host"`            High              Flag host network
                                                                         namespace sharing.

  RG006             Dangerous Linux capabilities in    High              Flag high-risk
                    `cap_add`                                            capabilities such as
                                                                         `SYS_ADMIN`; rule list
                                                                         must be documented and
                                                                         justified.

  RG007             Unconfined security profile in     High              Flag settings such as
                    `security_opt`                                       `seccomp=unconfined` or
                                                                         `apparmor=unconfined`.

  RG008             `services_privileged = true`       High              Flag privileged service
                                                                         containers; consider
                                                                         allow-listed privileged
                                                                         services separately.

  RG009             Container configured to run as     Warning           Flag explicit root
                    root                                                 execution where it can
                                                                         be reliably identified;
                                                                         do not infer a default
                                                                         image user without image
                                                                         inspection.

  RG010             `pull_policy = "if-not-present"`   Informational /   Explain image freshness
                                                       Warning           and tag-mutability
                                                                         considerations; do not
                                                                         classify this alone as a
                                                                         vulnerability.
  -----------------------------------------------------------------------------------------------

### Rule design safeguards

-   Do not treat every host volume as equally dangerous. Parse source
    and destination paths and classify only documented sensitive
    patterns.
-   Do not assume `user` is always a Docker Executor field with
    identical semantics across all supported Runner versions; validate
    the actual configuration schema and behavior.
-   Treat unknown values and unsupported syntax as `not evaluated`, not
    as safe.
-   Do not report a rule as passed when its required input is absent or
    cannot be interpreted.
-   Rules that depend on runtime image metadata, host state, or GitLab
    project policy must be deferred or explicitly marked out of scope.
-   Include official documentation references in each rule's
    documentation.

## 9. CLI Interface

Proposed commands:

``` text
runnerguard scan --config ./config.toml
runnerguard scan --config ./config.toml --format json --output report.json
runnerguard rules list
runnerguard version
```

Proposed options:

``` text
--config PATH           Path to GitLab Runner config.toml
--format FORMAT         terminal or json
--output PATH           Write report to this path
--severity LEVEL        Minimum severity to display
--fail-on LEVEL         Minimum severity that returns exit code 1
--no-color              Disable terminal colors
--quiet                 Reduce non-finding output
--version               Show version
--help                  Show help
```

The final command syntax may be adjusted during implementation, but it
must remain consistent and documented.

## 10. Proposed Architecture

Use a small modular Python package:

``` text
runnerguard/
  __init__.py
  cli.py
  config/
    loader.py
    models.py
  engine/
    scanner.py
    finding.py
    severity.py
  rules/
    __init__.py
    base.py
    docker_executor.py
  reporters/
    terminal.py
    json_report.py
  data/
    rules/
tests/
  fixtures/
    safe/
    vulnerable/
    malformed/
  unit/
  integration/
docs/
  rules/
  security-model.md
  supported-versions.md
```

### Processing flow

1.  CLI validates arguments and input path.
2.  Loader parses TOML into a structured representation.
3.  Normalizer identifies runner entries and Docker Executor settings.
4.  Rule engine evaluates applicable rules.
5.  Findings are normalized and sorted.
6.  Reporter renders terminal output or writes JSON.
7.  CLI returns the documented exit code.

### Design principles

-   Separate parsing, rule evaluation, and reporting.
-   Keep rules deterministic and side-effect free.
-   Avoid network calls in the scanning path.
-   Avoid requiring a database.
-   Prefer Python standard library for TOML and core parsing.
-   Keep dependencies small and pinned within supported ranges.
-   Make rules independently unit-testable.

## 11. Non-Functional Requirements

### Security and privacy

-   Local-only processing by default.
-   No telemetry or analytics in MVP.
-   No outbound network requests during a scan.
-   No execution of shell commands, Docker commands, or
    configuration-defined commands.
-   No automatic file changes.
-   Avoid logging raw configuration values.
-   Treat the scanned configuration as untrusted input.
-   Protect against path traversal when writing reports.
-   Document that users should scan a copy of sensitive production
    configuration where appropriate.

### Reliability

-   Malformed input must fail safely with a useful error.
-   One malformed runner entry must not silently cause the rest of the
    file to be reported as secure.
-   Rule exceptions must be isolated and surfaced as scanner errors or
    unevaluated checks, not silently ignored.
-   Output ordering and JSON schema must be stable.

### Performance

-   Target scan time under 1 second for ordinary configuration files up
    to 1 MB on a typical developer machine.
-   No need for parallel scanning in MVP.
-   Enforce a documented maximum input size to avoid resource
    exhaustion.

### Accessibility and usability

-   Terminal output should remain readable without color.
-   Severity must be conveyed by text, not color alone.
-   Error messages should state the corrective action.
-   Provide copyable remediation snippets only when their correctness is
    clear.

## 12. Testing and Acceptance Criteria

### Test coverage

-   Valid TOML with one Docker runner.
-   Valid TOML with multiple Docker runners.
-   Mixed Docker and non-Docker executors.
-   Missing executor and missing Docker section.
-   Malformed TOML.
-   Missing file and permission denied.
-   Each rule's positive and negative fixture.
-   Multiple findings on one runner.
-   JSON schema and deterministic output.
-   Exit-code behavior at each threshold.
-   Input file unchanged after scan.
-   Sensitive values are not exposed in terminal output or JSON.
-   Unknown fields and unsupported values are handled safely.

### MVP acceptance criteria

The MVP is ready for v0.1.0 when:

1.  `runnerguard scan --config <path>` works against documented sample
    configurations.
2.  The scanner correctly identifies Docker Executor entries and skips
    other executors.
3.  All released rules have positive and negative tests.
4.  Terminal output includes actionable findings and a summary.
5.  JSON output validates against a published schema.
6.  Exit codes match the documented contract.
7.  The source file remains unchanged.
8.  No scan-time network access or external command execution occurs.
9.  CI runs linting, type checking where adopted, and tests on every
    pull request.
10. README, installation guide, usage examples, rule documentation,
    security model, and limitations are published.

## 13. Delivery Plan

Indicative plan for one developer familiar with Python:

  -----------------------------------------------------------------------
  Milestone               Work                    Exit condition
  ----------------------- ----------------------- -----------------------
  M0 --- Specification    Confirm rules,          PRD and rule catalogue
                          severity, supported     reviewed
                          Runner versions, and    
                          CLI contract            

  M1 --- Foundation       Package skeleton, CLI,  Valid and invalid
                          TOML loader, normalized fixtures parse
                          models                  correctly

  M2 --- Rule engine      Implement first 8--10   Every rule has positive
                          rules with tests        and negative tests

  M3 --- Reporting        Terminal output, JSON   Output contract tests
                          schema, exit codes      pass

  M4 --- Release          Documentation, CI,      Clean CI and
  readiness               packaging, license,     reproducible install
                          security review         

  M5 --- Public beta      Publish v0.1.0 and      Issues and feedback
                          request external        process are active
                          feedback                
  -----------------------------------------------------------------------

An 8-day implementation target may be used as a planning estimate, not a
delivery guarantee. Rule accuracy and documentation quality take
priority over meeting the date.

## 14. Risks and Mitigations

  -----------------------------------------------------------------------
  Risk                    Impact                  Mitigation
  ----------------------- ----------------------- -----------------------
  Incorrect rule          False positives or      Validate against
  semantics across Runner missed risks            official documentation
  versions                                        and versioned fixtures

  Overly broad host-mount Noisy findings          Classify paths
  detection                                       carefully; explain
                                                  context and uncertainty

  False sense of security Users assume a clean    Prominent scope and
                          scan means secure       limitation statements
                                                  in every report

  Sensitive config        Credential or           Redact values, avoid
  leakage                 infrastructure exposure raw config output, add
                                                  privacy tests

  Scope creep into        Delayed release         Keep MVP limited to
  general CI scanning                             Runner `config.toml`
                                                  and Docker Executor

  Existing tools already  Weak differentiation    Focus on clear
  cover some checks                               evidence, local
                                                  privacy, actionable
                                                  remediation, and tested
                                                  rules

  Rule changes in         Stale detection         Maintain
  upstream Runner                                 supported-version
                                                  matrix and review
                                                  upstream changes
  -----------------------------------------------------------------------

## 15. Success Metrics

Initial goals for the first public release cycle:

-   A reproducible v0.1.0 release.
-   100% of shipped rules covered by positive and negative tests.
-   CI green on the default branch.
-   At least 3 external users or maintainers provide actionable
    feedback.
-   At least 1 external contribution or independently reproduced issue.
-   No known critical defects in parsing, redaction, or report
    generation at release time.

These are project goals, not guarantees or official eligibility criteria
for any grant or program.

## 16. Open Decisions

The following decisions must be closed before implementation is
considered complete:

1.  Exact supported GitLab Runner version range for v0.1.0.
2.  Final severity and detection semantics for each rule.
3.  Default `--fail-on` threshold.
4.  Whether to support both `config.toml` global and runner-specific
    Docker settings in the first release.
5.  Package and command naming availability.
6.  Final dependency selection and supported operating systems.
7.  Whether the project name `RunnerGuard` is legally and operationally
    available.

## 17. References

Use official documentation as the source of truth when implementing and
reviewing rules:

-   GitLab Runner Docker Executor:
    https://docs.gitlab.com/runner/executors/docker/
-   GitLab Runner security: https://docs.gitlab.com/runner/security/
-   GitLab Runner configuration:
    https://docs.gitlab.com/runner/configuration/advanced-configuration/
-   Docker Engine security: https://docs.docker.com/engine/security/

Before release, verify that each cited page and each rule's behavior
matches the supported GitLab Runner versions.

------------------------------------------------------------------------

**Document owner:** Project maintainer\
**Next step:** Review and approve the MVP rule catalogue and CLI
contract, then create the repository skeleton and automated test
fixtures.
