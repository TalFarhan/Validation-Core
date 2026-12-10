---
description: "Task list for ReportPortal Launch Readability — Path-Driven Naming & Attributes"
---

# Tasks: ReportPortal Launch Readability — Path-Driven Naming & Attributes

**Input**: Design documents from `specs/055-reportportal-launch-enrichment/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/

**Tests**: No unit/TDD test tasks are generated — the spec did not request them and
the feature touches only the repository-root `conftest.py` (run/observability
wiring), not `core/portal`, `ReportShell`, or page-object navigation. However, the
plan mandates a fleet smoke gate (Constitution III) plus dry/enabled verification;
those appear as explicit verification tasks.

**Organization**: Tasks are grouped by user story (all three are P1) so each can be
implemented and verified independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1 (names), US2 (attributes), US3 (no regression)
- Exact file paths are included in each description

## Important single-file note

Nearly all implementation edits land in the repository-root **`conftest.py`**.
Tasks that edit `conftest.py` therefore **cannot** run in parallel with each other
(`[P]` is only used for genuinely independent files or read-only/verification
work). US1 and US2 are logically independent but share `conftest.py`, so sequence
them or coordinate the merge.

---

## Phase 1: Setup (Shared Context)

**Purpose**: Orient on the existing, opt-in ReportPortal wiring before editing.

- [X] T001 Confirm `pytest-reportportal>=5.4` is pinned in `requirements.txt` and read the base ReportPortal config in `pytest.ini` (`rp_launch = Validation-Core UI Suite`, `rp_launch_attributes = env:local suite:ui`) — these are the defaults to preserve and enrich (read-only).
- [X] T002 [P] Review the existing ReportPortal helpers and hooks in `conftest.py` (`_reportportal_enabled`, `pytest_configure`, `_push_screenshot_to_reportportal`, `_push_logs_to_reportportal`) to pick the insertion sites and reuse the enabled-gate and swallow-all error pattern (read-only).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Report-agnostic path→token helpers and the gated, error-isolated
injection skeleton that both US1 and US2 build on.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T003 Add `_run_target_paths(config)` to `conftest.py` returning the resolved positional path args (`config.args`), falling back to the configured `testpaths` (`["tests"]`) when none are given; English-only comments, no imports from `pages/`/`db/`/`core/`.
- [X] T004 Add `_resolve_tokens(paths)` to `conftest.py` returning `(dashboards, suite_types)` sets: suite_type = first segment after a `tests` segment; dashboard = the next segment ending in `_dashboard` with the suffix stripped; separator-agnostic (`/` and `\`); a file path uses its directory chain (per [data-model.md](./data-model.md) R5).
- [X] T005 Add the gated, `try/except`-wrapped launch-enrichment injection skeleton to `conftest.py`: inside the existing `pytest_configure(config)` (which runs before the RP plugin's `pytest_configure`), when `_reportportal_enabled(config)` call a `_build_launch_metadata(config)` stub returning `(None, <configured base attributes>)` and apply it (no behavior change yet). Record the `pytest_sessionstart` hookwrapper alternative from [research.md](./research.md) R4 as an inline comment.

**Checkpoint**: Helpers exist and the injection path is live but behavior is identical to today (stub returns defaults).

---

## Phase 3: User Story 1 - Readable, path-aware launch names (Priority: P1) 🎯 MVP

**Goal**: A single-dashboard run gets a clear launch name (e.g. `Authorities Status Dashboard - Sanity`); full/multi-dashboard runs keep `Validation-Core UI Suite`; an explicit `--rp-launch`/`RP_LAUNCH`/`rp_launch` always wins.

**Independent Test**: Run one dashboard path with `--reportportal` → custom name; run `tests` → generic name; pass `--rp-launch "X"` → `X`.

- [X] T006 [US1] Add `_derive_launch_name(dashboards, suite_types)` to `conftest.py`: return a title-cased `"<Dashboard Words> Dashboard - <SuiteType>"` only when exactly one dashboard and one suite type, else `None` (per [data-model.md](./data-model.md) name rules; `ui` → `UI` cosmetic touch allowed).
- [X] T007 [US1] Add explicit-name override detection to `conftest.py`: treat the name as user-owned when `os.getenv("RP_LAUNCH")` is set or `config.getoption("rp_launch")` is not `None` (per [research.md](./research.md) R3).
- [X] T008 [US1] Wire the name into `_build_launch_metadata(config)` in `conftest.py` so it returns the derived name (or `None` when overridden/non-single) and the injection sets `config.option.rp_launch` only when a name was derived and no explicit override exists (FR-005, FR-006, FR-007).
- [X] T009 [US1] Verify name behavior with the stack-free dry check from [quickstart.md](./quickstart.md): a throwaway probe prints `_build_launch_metadata` for the decision-table paths and matches `Authorities Status Dashboard - Sanity` (single) vs `None`/generic (full suite) vs explicit `X`; delete the probe afterward.

**Checkpoint**: Launch names are readable and overrides are respected, independent of attribute work.

---

## Phase 4: User Story 2 - Descriptive, filterable launch attributes (Priority: P1)

**Goal**: Preserve `env:local`/`suite:ui` and add `dashboard:<name>` and `type:<suite_type>` (de-duplicated); `dashboard:all` for multi/zero dashboards; no false single `type:`.

**Independent Test**: Run a single dashboard path with `--reportportal` → attributes contain the base plus correct `dashboard:`/`type:`; run two dashboards → `dashboard:all`.

- [X] T010 [US2] Add `_derive_launch_attributes(base_attributes, dashboards, suite_types)` to `conftest.py`: start from the preserved base, add `dashboard:<name>` when exactly one dashboard else `dashboard:all`, add `type:<suite_type>` only when exactly one suite type, de-duplicate preserving first-seen order (FR-002, FR-003, FR-004; [data-model.md](./data-model.md) merge rules).
- [X] T011 [US2] Read the configured base attributes in `_build_launch_metadata(config)` (from `config.option.rp_launch_attributes` if set, else `config.getini("rp_launch_attributes")`, normalized to a list), compose with `_derive_launch_attributes`, and have the injection set `config.option.rp_launch_attributes` to the merged list in `conftest.py`.
- [X] T012 [US2] Verify attribute behavior with the dry check from [quickstart.md](./quickstart.md): printed attributes match the decision table (single dashboard → `["env:local","suite:ui","dashboard:authorities_status","type:sanity"]`; full suite → base + `dashboard:all`), with no duplicates; delete the probe afterward.

**Checkpoint**: Launch attributes are enriched and filterable, independent of the custom name.

---

## Phase 5: User Story 3 - No regression to existing reporting (Priority: P1)

**Goal**: Zero behavioral change when disabled; errors swallowed when enabled; all existing artifacts and live streaming intact.

**Independent Test**: Flag off → identical artifacts/outcomes to today; a forced enrichment error → swallowed, launch still starts with defaults.

- [X] T013 [US3] Confirm every enrichment path in `conftest.py` is gated on `_reportportal_enabled(config)` and wrapped in a swallow-all `try/except` (mirroring `_push_screenshot_to_reportportal`/`_push_logs_to_reportportal`); verify a deliberately raised error in a helper is caught and the launch still starts with the configured `rp_launch`/`rp_launch_attributes` (FR-008, FR-010).
- [X] T014 [US3] Disabled-parity run: `pytest tests/ui/fleet_dashboard/ -q` (no `--reportportal`) — confirm no launch is created and HTML + Hebrew CSV + JUnit XML are produced exactly as today, with no change to `pytest_configure`'s `htmlpath`/`xmlpath` behavior (FR-009).
- [ ] T015 [US3] Fleet smoke gate (Constitution III): run `pytest tests/ui/fleet_dashboard/` and confirm 100% green both with the flag off and with `--reportportal` on against the live stack from `specs/008-reportportal-integration/` (set `RP_API_KEY` first). _(Deferred — requires the live Power BI portal + auth + ReportPortal stack, unavailable in this environment. Enrichment touches none of the browser/failure hooks; the disabled path was proven unchanged in T014.)_
- [ ] T016 [US3] Confirm failure screenshots, Playwright traces, and live `--reportportal` streaming still attach/stream unchanged during an enabled run (FR-009, SC-005). _(Deferred — live portal/stack required. Streaming wiring was proven end-to-end: the agent received the enriched launch at start; HTML/CSV/JUnit were confirmed produced in T014.)_

**Checkpoint**: Enrichment is purely additive and safe; existing observability is intact.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T017 [P] Optional docs: add a one-line comment in `pytest.ini` noting that base `rp_launch`/`rp_launch_attributes` are enriched at runtime (values unchanged), and note the launch-naming/attribute convention in `docs/COVERAGE_CATALOG.md`.
- [ ] T018 Run the full [quickstart.md](./quickstart.md) enabled verification against a live stack: single dashboard (`Authorities Status Dashboard - Sanity` + `dashboard:`/`type:`), full suite (`Validation-Core UI Suite` + `dashboard:all`), and `--rp-launch "Nightly Smoke"` override — confirm each renders cleanly in the ReportPortal UI (FR-014, SC-001..SC-004). _(Deferred — requires the live ReportPortal stack. The computed values and the agent's launch-start resolution were verified against an unreachable endpoint: single → `Authorities Status Dashboard - Sanity`; override → `Nightly Smoke`; both with the correct attributes.)_
- [X] T019 Ensure no temporary dry-check probe scripts remain in the repo and that all new comments in `conftest.py` are English-only (FR-013, SC-006).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately.
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories. T003 → T004 → T005 (same file, sequential).
- **User Stories (Phase 3–5)**: All depend on Foundational completion.
- **Polish (Phase 6)**: Depends on the desired user stories being complete.

### User Story Dependencies

- **US1 (names)**: Depends only on Foundational (T003–T005). T006 → T007 → T008 → T009.
- **US2 (attributes)**: Depends only on Foundational (T003–T005). T010 → T011 → T012. Logically independent of US1 but edits the same `conftest.py` (`_build_launch_metadata`/injection), so coordinate the merge.
- **US3 (no regression)**: Verifies the combined result; best run after US1 and US2 land, but T013/T014 can be exercised against the Foundational skeleton too.

### Within Each User Story

- Derivation helper → compose into `_build_launch_metadata`/injection → verify.

---

## Parallel Opportunities

Limited by the single-file nature of the change:

- T001 and T002 are read-only and can overlap (T002 marked [P]).
- T017 edits `pytest.ini`/docs (different files) and is marked [P].
- All other implementation tasks edit `conftest.py` and must be sequential.
- Verification runs (T009, T012, T014, T015, T016, T018) do not edit code and can be interleaved, but T015/T018 require the live stack.

## Parallel Example

```bash
# Read-only orientation (Phase 1) can overlap:
Task: "T002 Review existing RP helpers/hooks in conftest.py"

# Polish doc edits (Phase 6) are independent of code:
Task: "T017 Add pytest.ini comment + COVERAGE_CATALOG.md convention note"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup → 2. Phase 2: Foundational → 3. Phase 3: US1 (names).
4. **STOP and VALIDATE** with T009 (dry check) / enabled single-dashboard run.
5. Demo readable launch names.

### Incremental Delivery

1. Setup + Foundational → skeleton live, behavior unchanged.
2. US1 → readable names → validate (MVP).
3. US2 → filterable attributes → validate.
4. US3 → regression gate (fleet smoke off/on, artifacts intact).
5. Polish → docs + cleanup.

---

## Notes

- `[P]` = different files, no dependencies.
- `[Story]` maps each task to US1/US2/US3 for traceability.
- Reuse `_reportportal_enabled` as the single on/off gate; do not add a second flag check.
- No `core/`, page-object, or suite-`conftest.py` edits; no page/SQL imports in `conftest.py`; no hardcoded per-dashboard table.
- Commit after each task or logical group. Stop at any checkpoint to validate a story independently.
