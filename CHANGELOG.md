# Changelog

## [0.76.0-evolv.9.1] - 2026-12-16 — PROPERTY GRAPH object type

- **New object type `PROPERTY GRAPH`** (Snowflake Graph, private preview), for OIE-2789. Config path
  `<database>/<schema>/property_graph/<name>.yaml`; vertex and edge tables over tables, views or
  subqueries, with `key`, `label`/`default_label`, `properties`/`no_properties`, and edge
  `source`/`destination` key references. `grants:` works as on every other schema object.
- Snowflake has no ALTER, COMMENT ON, COPY GRANTS or INFORMATION_SCHEMA view for graphs, and GET_DDL
  normalises the text. The resolver stores a hash of its CREATE text in COMMENT and replaces on any
  change, including a comment-only change; grants are reapplied in the same apply. Probed on the oie
  account 2026-12-16: `SHOW PROPERTY GRAPHS` round-trips COMMENT exactly; `SHOW OBJECTS` does not
  list graphs.
- Runs after views in both resolve sequences. Skipped when no graph is declared.
- FUTURE grants are not enabled for the type (untested on Snowflake).
- MINOR: opt-in, no change for configs without a `property_graph/` directory.
  `test_evolv_property_graph.py` adds 26 tests.

## [0.76.0-evolv.9.0] - 2026-12-11 — upstream SnowDDL 0.67.5 → 0.76.0 merged

- **Merges upstream `0.67.6` through `0.76.0`** (26 commits, 2026-07-24 to 2026-12-07); their entries
  follow the fork's below. The tag prefix moves to the new base: `0.76.0-evolv.9.0`.
- **⚠ Every FUNCTION and PROCEDURE is replaced once on the first apply.** Upstream `0.75.0` adds
  `COPY = (GRANTS)` to their CREATE statements, which changes every short hash. Upstream's own entry
  says so. Measured offline against OIE's config at target `OIE`: 317 of 633 hashed objects change,
  all 260 procedures and all 57 functions; the only text difference is the `COPY = (GRANTS)` line.
  Views and tasks do not change. Dynamic tables compare by text, not hash, so `0.76.0`'s
  `COPY = (GRANTS)` there forces no replace. Grants survive the replace because of the clause
  itself. Plan the first apply like any mass REPLACE: suspend task roots that call these procedures.
- **FUNCTION `depends_on` reconciled.** Upstream `0.68.0` and fork `evolv.7` both added it under the
  same key with different meanings: upstream names other functions (one SQL UDF calling another);
  the fork names views. Both now work, mixed freely:
  - a function whose every dependency, transitively, is another such function stays in
    `FunctionResolver`, ordered by those edges, as upstream does;
  - a function that reaches a view, directly or through another function, is deferred to
    `ViewDependentFunctionResolver`, after views, and ordered there by its function edges;
  - `FunctionValidator` accepts a view or a function, and refuses any other name.
  `test_evolv_function_depends_on.py` adds six tests; four fail on the `evolv.8.0` code.
- **Fork patches kept across the merge:**
  - patch #11 (unparseable database name skipped, not fatal) stays as the general guard behind
    upstream `0.70.1`'s explicit `DROPPED_USER$` skip, which now also logs, like every other skip;
  - patch #10 object `grants` added to upstream's new `MCP_SERVER` parser, as on every other schema
    object. Upstream calls MCP_SERVER not production-ready and patched its grant naming in `0.74.1`,
    so test object grants on it before relying on them.
- MAJOR because of the mass replace and the upstream merge. Python and dependency floors stay at
  `evolv.8.0`'s, which are ahead of upstream's (`>=3.9`, connector `~=4.0`).

## [0.67.5-evolv.8.0] - 2026-12-11 — Python 3.11–3.15, connector 5.x

- **Python floor raised from 3.9 to 3.11.** 3.9 and 3.10 are end of life (3.10 on 2026-10-01), and
  `snowflake-connector-python` 5.x requires 3.11. Classifiers now list 3.11–3.15.
- **`snowflake-connector-python` `~=4.0` → `~=5.1`**, including the `sso-caching` extra. SnowDDL passes
  none of the connect arguments 5.0 removed or renamed. The floor is 5.1, not 5.0: 5.0.0 sent
  `CLIENT_SESSION_KEEP_ALIVE=false` whenever the argument was omitted, overriding the account or user
  setting; 5.1 restored the 4.x behaviour of leaving it to that setting.
- Floors raised to current releases: `jsonschema~=4.26`, `pydantic~=2.14`. `pyyaml~=6.0` already
  admits 6.0.4. Build backend `setuptools>=77`, the first release that accepts the SPDX `license`
  expression this `pyproject.toml` already uses.
- Ruff settings moved under `[tool.ruff.lint]`; the top-level `ignore` / `per-file-ignores` keys are
  deprecated in current ruff.
- CI: `fork_tests.yml` runs on Python 3.11 and 3.15 on Linux, plus 3.15 on Windows, because the connector
  ships a native module per platform and Python version. The Windows job enables git `core.longpaths`
  first: upstream's `test/_config` holds file names past Windows' 260-character limit. The upstream workflows move 3.10 → 3.11 and
  3.14 → 3.15. All workflows use `actions/checkout@v7` and `actions/setup-python@v7`.
- **For downstream pins:** a project still on Python 3.9 or 3.10 cannot install this release. That is why
  it is a MAJOR bump under the tag convention: from `evolv.7.1`, the only change is this one.

## [0.67.5-evolv.7.1] - 2026-12-11 — the `evolv.6.x` line rejoins `main`; one tag convention

- `evolv.6.1`–`evolv.6.4` (OIE-2314 item 75, `--ignore-unreadable-view-definitions`) were cut from
  `evolv.6` on a side branch, not from `main`, so from 2026-10-09 the fork again had two release lines:
  a `6.x` pin lacked `evolv.7`'s function `depends_on`, and an `evolv.7` pin lacked the view flag. This
  release merges `evolv.6.4` into `main` and carries both. No code conflicts; only this CHANGELOG.
- The flag is off by default, so for a caller that does not pass it this release behaves exactly as
  `evolv.7`. That is why it is a minor bump.
- **New tag convention**, see the README: `0.67.5-evolv.MAJOR.MINOR`, every tag cut from `main`. The
  older one-number tags (`evolv.1`–`evolv.7`) read as `N.0`, and `oie.*` and `evolv.6.x` stay in place
  so existing pins keep resolving.

## [0.67.5-evolv.6.4] - 2026-10-09 — accept errno 3001 (insufficient privileges) alongside 2003 in the describe probe

- `evolv.6.3`'s fix (read `self.engine.settings`, not `self.settings`) let the
  flag run for real for the first time. Against the live `OBSERVABILITY.V_SIGNAL_GOLD_READING`
  (SECURE) object the flag now works (run 37944740290), but
  `V_SIGNAL_SENSITIVITY_GOLD_COMPARISON` (non-secure, `OIE_CI_MIGRATION` holds
  `REFERENCES` only, no `SELECT`) still REPLACEd. Text matches config byte for byte
  (confirmed live via `SHOW VIEWS` as a role that can read it), so the describe
  probe is raising something other than 2003.
- `ViewResolver.compare_object` now also accepts errno 3001 ("SQL access control
  error: Insufficient privileges to operate on X") as the same "cannot reach this
  object, not a broken view" class as 2003 -- the same pair this repo's own
  `src/oie/retrieval/errors.py` `_UNREACHABLE_ERRNOS` already treats as equivalent,
  verified live against this account 2026-08-14. 2003 is Snowflake's one error for
  "does not exist" and "this role cannot see it at all"; 3001 is what Snowflake
  raises when the object IS visible (e.g. via a REFERENCES grant) but the specific
  operation needs a privilege the role does not hold -- exactly the REFERENCES-only
  shape this flag exists for. Neither is a compilation error against the view body
  (e.g. 904 "invalid identifier" is not accepted).
- Also logs the describe errno at INFO (not just DEBUG) whenever the flag is on, so
  a real `snowddl-singledb plan` dispatch shows which errno fired without a
  separate log-level change.
- `snowddl/resolver/view.py`. `test_oie_view_references_only_visibility.py` adds
  3001-under-the-flag coverage (NOCHANGE, ALTER-on-comment-change) alongside the
  existing 2003 cases, and a control proving 904 still REPLACEs.

## [0.67.5-evolv.6.3] - 2026-10-09 — ViewResolver reads engine.settings, not a nonexistent resolver attribute

- `evolv.6.1`/`.6.2`'s two new branches read `self.settings`, but
  `AbstractResolver.__init__` only ever sets `self.engine` -- no resolver has a
  `settings` attribute of its own. Every real dispatch of a REFERENCES-only plan
  raised `AttributeError: 'ViewResolver' object has no attribute 'settings'` (137
  views, run 37943536586) -- the flag never ran once outside a unit test.
  `test_oie_view_references_only_visibility.py`'s own `_resolver()` helper set
  `resolver.settings` directly on the stub, a path real code never takes, so its
  11 tests passed while the real dispatch failed.
- Fixed both reads to `self.engine.settings`, matching every other resolver
  (`abc_resolver.py`, `table.py`, `stage.py`, ...). Rewrote the test stub to carry
  `settings` on the engine instead of the resolver.
- `snowddl/resolver/view.py`, `test_oie_view_references_only_visibility.py`.

## [0.67.5-evolv.6.1] / [0.67.5-evolv.6.2] - 2026-10-09 — a REFERENCES-only role no longer force-REPLACEs a view it cannot SELECT (OIE-2314 item 75)

- _Header corrected 2026-12-11: this entry was written as `evolv.8`, but shipped as `evolv.6.1`; `evolv.6.2` registered the
  same flag on `snowddl-singledb` too. No `evolv.8` tag was ever cut._

- **New opt-in flag `--ignore-unreadable-view-definitions`.** `ViewResolver.compare_object`
  had two ways to read "REPLACE" off a role holding REFERENCES but not SELECT, neither of
  which is drift:
  - A **SECURE** view's `text` comes back `""` from `SHOW VIEWS` for any role that does not
    own it, regardless of privilege, so the text-equality check always fails.
  - A non-secure view's `text` matches config byte for byte, but the `describe_meta("SELECT *
    FROM ...")` liveness probe raises errno 2003 ("does not exist or not authorized") for a
    role without SELECT -- the identical errno a genuinely broken underlying object raises.
- Off by default: byte-identical to `evolv.6` for a role that holds SELECT everywhere it
  plans. Neither new branch is reachable for it, because `text` is never empty and the
  probe never raises 2003 on an unchanged view.
- On, under the flag: a SECURE view whose text is withheld is treated as present with an
  unknown body (NOCHANGE, or ALTER for a comment-only difference, never REPLACE); a
  non-secure view that matches text but fails the SELECT-only probe with errno 2003 is
  treated the same way. Any other errno still REPLACEs, same as upstream -- the flag only
  closes the specific "cannot tell privilege from drift" case.
- Measured on OIE: Layer-1 CI conformance plans as `OIE_CI_MIGRATION`, which holds
  REFERENCES and not SELECT on `OBSERVABILITY.V_SIGNAL_GOLD_READING` (SECURE) and
  `V_SIGNAL_SENSITIVITY_GOLD_COMPARISON` by a standing SC ruling (D-291/D-293) -- both
  objects match prod byte for byte, and Layer-1 reported `Suggested 4` on every push to
  `main` since 2026-10-08 while the full-access Layer-2 plan was green on the same commit.
- `snowddl/resolver/view.py`, `snowddl/app/base.py` (new CLI flag), `snowddl/settings.py`
  (new `ignore_unreadable_view_definitions` field). `test_oie_view_references_only_visibility.py`
  pins both branches, the flag-off fallback to upstream behaviour, a non-2003 errno still
  REPLACEing, and a role with SELECT still catching real drift.

## [0.67.5-evolv.7] - 2026-10-05 — a function declares `depends_on` on the views it reads

- **A function whose body reads a view is created after that view.** A SQL UDF resolves the
  objects its body names at CREATE time, and `FunctionResolver` runs before `ViewResolver`
  (views can select a UDF). A fresh one-pass apply therefore failed on such a function and
  only a second apply worked. Measured by the catalyst-mdm team on `MDM_DEV`, 2026-10-05:
  `F_DECISION_RISK_BAND ... ERROR ... Object 'V_DECISION_RISK' does not exist`.
- FUNCTION accepts `depends_on: [VIEW_NAME, SCHEMA.VIEW_NAME]`, same syntax as VIEW.
  `FunctionBlueprint` gains `DependsOnMixin`, so singledb remaps the names like a view's.
- A new `ViewDependentFunctionResolver` runs right after `ViewResolver` in both resolve
  sequences and creates or compares only the functions that declare `depends_on`.
  `FunctionResolver` leaves them out of its batches but keeps them as blueprints, so it never
  drops one, and the second pass drops nothing.
- `FunctionValidator` refuses a `depends_on` name that is not a VIEW in config. Only a view
  edge is honoured; a table edge is already covered by evolv.2's sequence placement.
- **A config with no function `depends_on` runs exactly what it ran before:** the second pass
  is skipped before it reads Snowflake (`skip_on_empty_blueprints`), and `FunctionResolver`
  batches every function at once, as before. `test_evolv_function_depends_on.py`.
- Not covered: a view that selects a function which itself declares `depends_on`. That view
  is created before the function. No config needs it today.

## [0.67.5-evolv.6] - 2026-09-30 — the `oie.*` and `evolv.*` lines rejoin

- `0.67.5-oie.13` and `oie.14` were cut from `oie.12` on a side branch, not from `main`, so from
  2026-09-27 the fork had two release lines. An `oie.*` pin had neither `is_unmanaged` nor the task
  predecessor fix; an `evolv.*` pin had neither masking-policy fix. This release merges `oie.14`
  (which contains `oie.13`) into `main`, so `evolv.6` carries **everything** in both lines.
- No code conflicts: the two lines touch disjoint files. Only this CHANGELOG conflicted.
- **For OIE:** moving an `oie.*` pin to `evolv.6` also brings `is_unmanaged` (see `evolv.4`), which
  changes what `is_sandbox` alone does — it no longer suppresses create/compare. A schema that relied
  on `is_sandbox` to be skipped (D-218) must add `is_unmanaged: true` in the same change as the bump.
- The `oie.*` series is closed at `oie.14`. New releases are `evolv.N` only.

## [0.67.5-evolv.5] - 2026-09-30 — task predecessor drift is reconciled

- **A task whose `AFTER` link is lost now plans as `ALTER`, not `NOCHANGE`.** `SHOW TASKS` returns
  `predecessors` as a JSON string, so an unlinked task reads `"[]"` — truthy — and upstream's
  re-link check (`if bp.after and not row["predecessors"]`) could never fire. `GRANT OWNERSHIP` on a
  root task detaches its children this way; the child has no schedule and never runs. Reproduced
  twice on catalyst_dev by the catalyst-mdm team.
- Predecessors are now parsed and compared **as a set** against `after`: missing ones get
  `ADD AFTER`, ones not in config get `REMOVE AFTER`. Losing one of several predecessors is caught
  too. A task declaring no `after` is left alone, as upstream did.
- Upstream bug, not a fork regression. Name format confirmed against live `SHOW TASKS` output on
  `MDM_DEV`. Still, as before, Snowflake requires the root task to be suspended for the `ALTER`.

## [0.67.5-oie.14] - 2026-09-27 — a column's masking policy changes with FORCE (OIE-1930)

- Moving a column from one masking policy to another is now one statement:
  `ALTER TABLE ... MODIFY COLUMN c SET MASKING POLICY p USING (...) FORCE`. Before, the new
  policy's resolver emitted a plain `SET`, which Snowflake refuses while another policy is
  attached, and the old policy's resolver emitted `UNSET` for the reference it lost. The
  resolvers run in parallel, so the column was either unmasked between the two statements or
  the apply failed. OIE-1930 PR-4 moves `MART.SIGNAL.RAW_REF` this way, and a window there
  exposes removal-request and audience bodies.
- Two halves, both in `snowddl/resolver/masking_policy.py`:
  - a new reference on a column that carries a DIFFERENT masking policy gets `FORCE`. The check
    is one `policy_references(ref_entity_name => ...)` metadata read, made only for a reference
    about to be set;
  - a lost reference is not `UNSET` when another masking-policy blueprint claims the same object
    and first column, because that blueprint's `FORCE` replaces it.
- Everything else emits oie.13's statements byte for byte: a new reference on an unmasked
  column, an unchanged reference, a reference nobody claims. `test_oie_masking_policy_force.py`
  pins both halves, both resolver orders of a swap, and the unchanged cases. Against oie.13 the
  5 behaviour tests fail and the 6 unchanged-case tests pass.
- Not changed: `drop_object` still unsets every reference before it drops a policy, and a
  changed `USING` list on the same policy is still invisible (the reference key is the object
  and the first column).
- Cut from `0.67.5-oie.13`, not from `main`: it carries this patch and nothing else.

## [0.67.5-oie.13] - 2026-09-27 — VECTOR policy signature (OIE-1930)

- A masking policy with a VECTOR argument or return type is no longer dropped and re-created on
  every plan. `DESC MASKING POLICY` reports `(VAL VECTOR(FLOAT, 1536), KINDS ARRAY)` and
  `VECTOR(FLOAT, 1536)`. The compare expected `(VAL VECTOR, KINDS ARRAY)` and `VECTOR(FLOAT,1536)`.
  Measured on OIE_UG2_REH, MART.MSK_CORPUS_VECTOR_BY_KINDS: the post-apply plan re-proposed a DROP
  plus CREATE two minutes after the CREATE.
- New module `snowddl/resolver/policy_signature.py`, used by both the masking-policy and the
  row-access-policy compare. VECTOR only: every other type keeps oie.12's exact strings, pinned
  by `test_oie_policy_signature.py`.
- Cut from `0.67.5-oie.12`, not from `main`: it carries this patch and nothing else.
## [0.67.5-evolv.4] - 2026-09-16 — document `is_unmanaged`

- **`is_unmanaged` split out of `is_sandbox` (ADR-005).** One key had been carrying two meanings.
  Upstream `is_sandbox` only suppresses drops of undeclared objects; D-218 had extended it to also
  mean "never reconcile anything here", which silently stopped creating objects a sandbox schema
  legitimately declared.
- `is_sandbox` now keeps the drop-skip alone, with upstream semantics unchanged. The new
  `is_unmanaged` key carries recognize-but-do-not-manage: blueprints in such a schema resolve to
  `SKIP` instead of create/compare. A schema needing both behaviors sets both.
- Valid on `DATABASE` and `SCHEMA` params, inherits database → schema, same as `is_sandbox`.
- Existing configs are unaffected — no config using `is_sandbox` changes behavior.

## [0.67.5-oie.12] - 2026-08-20 — apply-revision guard (OIE-819 / D-333)

- An apply now refuses to write an object whose recorded revision is not an **ancestor** of the
  revision being applied. Several clones of a config repo can share one Snowflake identity, and an
  apply from a stale clone silently overwrote a newer clone's work and exited 0 with a clean plan
  of its own. Objects are overwritten, not dropped, so every existence check kept passing and only
  the bodies moved backwards: measured on the OIE account, 30 revert-and-restore triples across 15
  objects in 30 days, production carrying the reverted body 5 minutes to 46 hours.
- New module `snowddl/revision_guard.py`. New CLI option `--allow-revision-override REASON` —
  takes a reason, not a bare flag, and the reason is recorded.
- The guard fires from the `_create_object_entry_point` / `_compare_object_entry_point` seam added
  by patch #10. **The calls live in BOTH `AbstractResolver` and `AbstractSchemaObjectResolver`**,
  because the subclass overrides them without calling `super()` and nearly every managed object is
  a schema object. `test_every_entry_point_override_calls_the_revision_guard` holds that.
- `plan` never refuses: the verdict is computed and logged, so a pre-apply plan shows what an apply
  would refuse without red-lining a conformance gate.
- Self-disabling. Without `OBSERVABILITY.V_SNOWDDL_OBJECT_REVISION` in the target database the guard
  warns and behaves exactly as before, so a fork user who has not created it is unaffected.
- Cost is two round trips per apply — one read at startup, one insert at the end — independent of
  the number of objects.
- **Labelled by name, never by number.** Patch `#9` was applied twice by two different changes and
  the second silently reverted the first for about four weeks.


## [0.76.0] - 2026-12-07

- Added `COPY = (GRANTS)` for `DYNAMIC_TABLE`.
- Added `INITIALIZATION_WAREHOUSE` parameter for `DYNAMIC_TABLE`.

## [0.75.0] - 2026-12-02

- Added `COPY = (GRANTS)` for `FUNCTION` and `PROCEDURE` create or replace statements. All functions and procedures will be re-created after update due to short hash mismatch.

## [0.74.2] - 2026-11-25

- Added `CORTEX_AGENT` object type for grants.

## [0.74.1] - 2026-11-12

- Added workaround for Snowflake bug related to incorrect object type naming in `MCP_SERVER` grants.

## [0.74.0] - 2026-11-12

- Introduced initial version of `MCP_SERVER` object type implementation. Likely not ready for production yet, use with care.

## [0.73.0] - 2026-11-11

- Removed automatic `CREATE OR REPLACE` for existing secrets with types `SYMMETRIC_KEY` and `WORKLOAD_IDENTITY_FEDERATION` when running SnowDDL with CLI option `--refresh-secrets` (thanks to @jbylina).
- Fixed `relationship_identifier` in `SEMANTIC_VIEW` being defined as `str` instead of `Ident` (thanks to @nigel-gott).

## [0.72.0] - 2026-11-06

- Added `ICEBERG_VERSION_DEFAULT` property for `DATABASE` and `SCHEMA`.

## [0.71.0] - 2026-10-30

- Added `ERROR_LOGGING` property for `TABLE` (thanks to @shogo-soracom).

## [0.70.1] - 2026-10-24

- Added explicit skip for recovered databases of deleted users (starting with `DROPPED_USER$`).

## [0.70.0] - 2026-10-17

- Added policy reference support for `MATERIALIZED_VIEW` object type.

## [0.69.1] - 2026-10-07

- Prevented transfer of OWNERSHIP for `WORKSPACE` objects.

## [0.69.0] - 2026-09-29

- Added `max_query_performance_level` and `query_throughput_multiplier` for `WAREHOUSE`, to configure Adaptive warehouses (`type: ADAPTIVE`). `size` is now optional for this warehouse type, since `WAREHOUSE_SIZE` is not a valid property for it (thanks to @JefStat).
- Moved `WAREHOUSE` parameter validation (`size` required, `max_query_performance_level` / `query_throughput_multiplier` only valid for `ADAPTIVE`) from the YAML parser to `WarehouseValidator`, so it also catches blueprints built programmatically (thanks to @JefStat).
- Fixed tests for `AUTHENTICATION_POLICY` changing `MFA_ENROLLMENT` metadata.
- Fixed incorrect re-application of grants for `EXTERNAL_VOLUME`.

## [0.68.0] - 2026-09-02

- Added `depends_on` for `FUNCTION` to guarantee correct creation order (thanks to @JefStat).

## [0.67.7] - 2026-08-22

- Fixed `GRANT ... ON HYBRID TABLE` statements failing with `Unsupported feature 'UNKNOWN'`.

## [0.67.6] - 2026-07-24

- Fixed detection of NUMBER data type changes which involve precision only and can be processed with ALTER TABLE instead of REPLACE TABLE (thanks to @TB99930).

## [0.67.5] - 2026-07-07

- Added workaround for Snowflake-managed `SNOWSERVICE-*` integrations (auto-created for Snowpark Container Services / Cortex features) appearing as "does not conform to SnowDDL standards" warnings in `SHOW GRANTS` output.
- Prevented reset of user parameters starting with `CORTEX_CODE_`. These parameters do not behave normally and require `ACCOUNTADMIN` to change.
- Removed `xgboost` from test Python UDFs to prevent `pkg_resource` import errors.
- Upgraded all test Python UDFs to version "3.13".

## [0.67.4] - 2026-06-12

- Added workaround for Snowflake bug with Cortex Search objects bleeding into `SHOW GRANTS` output.

## [0.67.3] - 2026-06-02

- Added CLI option `--detailed-exitcode`. It changes returned exitcode to 2 when any changes were suggested or executed.
- Enforced parameters `ENABLE_QUERY_ACCELERATION` and `QUERY_ACCELERATION_MAX_SCALE_FACTOR` to be always present when creating a `WAREHOUSE`. Lack of these parameters becomes a problem since Snowflake decided to silently enable query acceleration for new Gen2 warehouses.

## [0.67.2] - 2026-05-30

- Prevented SnowDDL from dropping automatically created Snowflake Streaming pipes managed by Snowflake (thanks to @zaza).

## [0.67.1] - 2026-05-27

- Adjusted compare condition for `target_lag` to run only when scheduler is set to "ENABLE".

## [0.67.0] - 2026-05-27

- Implemented `scheduler` property for `DYNAMIC_TABLE`.
- Property `target_lag` is no longer required for `DYNAMIC_TABLE` as long as scheduler is set to "DISABLE".

## [0.66.6] - 2026-05-16

- Prevented reset of `WORKSHEETS_MIGRATED` user parameter if it was not specified in config.
- Bumped `snowflake-connector-python` dependency to 4.0+.
- Switched tests to Python 3.14.

## [0.66.5] - 2026-05-07

- Fixed `STAGE` credentials refresh incorrectly depending on `--refresh-stage-encryption` instead of `--refresh-stage-credentials` CLI option.

## [0.66.4] - 2026-04-17

- Removed unintended debug output when parsing permission models.

## [0.66.3] - 2026-04-13

- Fixed issue with permission models not working in SingleDB mode. Placeholders and permission models are now being copied when building SingleDB config.

## [0.66.2] - 2026-04-09

- Added parameters `endpoint` and `credentials` for `STAGE` in order to support external S3-compatible storages. This change is intended for testing only. Not documented and not ready for production yet.

## [0.66.1] - 2026-04-03

- Added normalisation for SQL parameters in `ALERT` condition and action, similar to `VIEW`, `FUNCTION`, `PROCEDURE`, etc.
- Added `STANDARD_GEN_2` to list of ignored resource constraint values. As long as new only `generation` parameter is being used, as Snowflake requires to do in the upcoming [2026_02](https://docs.snowflake.com/en/release-notes/bcr-bundles/2026_02/bcr-2225) bundle, this should not cause any issues.

## [0.66.0] - 2026-03-24

- Added logging parameters `log_level`, `log_event_level`, `metric_level`, `trace_level` for object types `DATABASE` and `SCHEMA` (thanks to @MerlinVeritas).
- Added parameter `quoted_identifiers_ignore_case` for `DATABASE` and `SCHEMA`. It only makes sense to set if for "sandbox" schemas. All SnowDDL generated identifiers are created in upper-case by design.
- Improved database and schema parameters cache logic. It now supports parameters with types BOOLEAN and NUMBER, not only STRING.
- Added parameter `generation` for `WAREHOUSE` object type.
- Removed option to set `WAREHOUSE` generation using `resource_constraint` parameter. It is required due to upcoming changed in bundle `2026_02`. You may read more about this breaking change [here](https://docs.snowddl.com/breaking-changes-log/0.66.0-march-2026).

## [0.65.2] - 2026-03-14

- Added missing reset of `database_params` / `schema_params` in schema cache during `.reload()`.

## [0.65.1] - 2026-03-14

- Parameters `EXTERNAL_VOLUME` and `CATALOG` are now set for `DATABASE` and `SCHEMA`. Previously these parameters were applied only for unmanaged Iceberg tables directly.
- Implemented parameter `CATALOG_SYNC` for `DATABASE` and `SCHEMA`. Currently, it can affect only managed Iceberg tables created by external tools.

## [0.65.0] - 2026-03-14

- Implemented `JOIN_POLICY` object type. It works similar to other policies.
- Implemented event table reference to `DATABASE` via "delayed" database resolver. This approach should help to fix "chicken-egg" problem. Database is created first, followed by creation of event table, followed by delayed creation of event table reference to database.

## [0.64.0] - 2026-03-10

- **(Major change)** Swapped execution order of resolvers. `DROP` commands for removed objects are now executed before `CREATE` and `ALTER` commands. It helps to alleviate some collision issues with `FUNCTION`, `PROCEDURE` and policies.
- Removed workaround for Snowflake bug with `STREAM` attached to `STAGE` not returning fully qualified name in metadata. This bug was fixed by Snowflake.

## [0.63.2] - 2026-03-02

- Improved error message for data types with incorrect number of properties, e.g. `TIMESTAMP_NTZ` or `TIMESTAMP_NTZ(9,1)`. Each data types now expects specific number of properties.

## [0.63.1] - 2026-03-02

- Added `external_volume` and `catalog` parameters to `DATABASE` object type in order to support Iceberg tables on database level.

## [0.63.0] - 2026-02-04

- Introduced support for `UUID` data type.
- Added `WORKSPACE` object type, which can be used for `owner_create_grants` parameter. Workspaces do not seem to support future grants at this moment.

## [0.62.2] - 2026-01-27

- Added logic to prevent drop of automatically generated `UNIQUE_KEY` objects with name `SYS_CONSTRAINT_DERIVED_PK`.

## [0.62.1] - 2026-01-21

- Added `DYNAMIC_TABLE` support for streams (thanks to @nigel-gott).
- Added grant check for share access roles. Grant should be restored when underlying inbound share was dropped and re-created.
- Prevented reset of `WORKSPACE_USER_SETTINGS` user parameter if it was not specified in config. We have to wait for documentation describing this parameter in order to make final decision.

## [0.62.0] - 2026-01-13

- Added `application_roles` parameter form `BUSINESS_ROLE` object type. It is now possible to grant application roles directly to business roles. Env prefix is currently not supported, applications are supposed to be managed via different means for now.

## [0.61.0] - 2025-12-29

- Added `DECFLOAT` data type. You should never find yourself using it, but it exists nonetheless.
- Renamed `SNAPSHOT_POLICY`, `SNAPSHOT_SET` object types to `BACKUP_POLICY`, `BACKUP_SET`. Config paths should be updated from `snapshot_*` to `backup_*`.
- Added parameter `CLIENT_POLICY` for authentication policies.

## [0.60.0] - 2025-11-11

- Replaced regular expression in `VIEW` converter with sqlglot tokenizer.
- Introduced new category for optional dependencies: "convert". Example: `pip install snowddl[convert]`. It is only required if you plan to use converters.

## [0.59.1] - 2025-10-25

- Fixed issue with optional `mfa_enrollment` parameter for `AUTHENTICATION_POLICY`.

## [0.59.0] - 2025-10-24

- All `AUTHENTICATION_POLICY` parameters are now optional.
- Added parameters `mfa_policy`, `pat_policy`, `workload_identity_policy` for `AUTHENTICATION POLICY`.
- Switched `AUTHENTICATION_POLICY` to short-hash approach instead of comparing each individual parameter.
- Switched `AUTHENTICATION_POLICY` to `CREATE OR ALTER` approach instead of `ALTER`.
- Switched `AUTHENTICATION_POLICY` new references to `FORCE` mode instead of explicitly finding and dropping currently existing references.
- Fixed `STAGE_FILE` path delimiter issue for existing files on Windows.

## [0.58.2] - 2025-10-16

- Excluded all non-standard `DATABASE` objects while processing `SHOW DATABASES` for "schema cache". It includes personal databases, inbound shares and application databases.

## [0.58.1] - 2025-10-06

- Removed `:` from workload identity `SUBJECT` when env prefix is empty.

## [0.58.0] - 2025-10-06

- Introduced `workload_identity` authenticator and relevant CLI options (thanks to @jbylina).
- Introduced `workload_identity` parameter for `USER` object type and `--refresh-workload-identity` CLI option.
- Made `object_type` and `object_name` mandatory for `SNAPSHOT_SET`.

## [0.57.1] - 2025-09-19

- Fixed typo in `SHARE` object type definition (thanks to @rex911).
- Update AbstractRoleResolver to not transfer ownership of notebooks and shares (thanks to @rex911).

## [0.57.0] - 2025-09-16

- Introduced workaround for user type `NULL` being replaced with `PERSON` in bundle `2025_05`.
- Implemented initial logic for `SNAPSHOT POLICY` and `SNAPSHOT SET` object types.

## [0.56.0] - 2025-09-02

- Reworked and extended drop intention cache logic to table columns.
- Prevented generation of `DROP PRIMARY KEY`, `DROP UNIQUE KEY` and `DROP FOREIGN KEY` commands if relevant tables or columns are about to be dropped.
- Removed unused resolver for `TAG` object type.

## [0.55.1] - 2025-07-23

- Prevented errors for outbound shares with organization listings.

## [0.55.0] - 2025-06-26

- Reworked `DYNAMIC_TABLE` to use `SHOW AS RESOURCE DYNAMIC TABLES` command.
- Implemented additional dynamic table checks for column comments, transient, retention_time, refresh_mode.
- Added explicit "replace reasons" comments for `DYNAMIC_TABLE`, similar to `TABLE`.
- `TABLE` comments can now be fully "unset" to NULL instead of empty string.

## [0.54.2] - 2025-06-25

- Added check for `cluster_by` parameter for existing dynamic tables (thanks to gcv-epalmer).

## [0.54.1] - 2025-06-24

- Added `unique` parameter for `SEMANTIC_VIEW` table. Semantic views should now be fully supported.

## [0.54.0] - 2025-06-11

- Introduced basic `oauth` authenticator and `--oauth-token` CLI argument. It is different from currently existing `oauth_snowpark`.

## [0.53.0] - 2025-05-26

- Added policies for `DYNAMIC_TABLE` config.
- Fixed incorrect object type names while dropping policy references.
- Added CLI option `--clone-source-env-prefix`. It allowed to clone tables from another environment with env prefix. Previously it was possible to clone only from databases without prefix.

## [0.52.0] - 2025-05-23

- Reworked data type parsing logic for `SHOW FUNCTIONS` and `SHOW PROCEDURES` to prepare for bundle `2025_03` [changes](https://docs.snowflake.com/en/release-notes/bcr-bundles/2025_03/bcr-1944).
- Parameter `resource_constraint` is now required for `SNOWPARK-OPTIMIZED` warehouse. It is necessary to protect from future random changes in default values.
- Added `Active bundles` to context and logging.
- Skipped some checks in tests until bundle `2025_03` is fully deployed. Proposed change is so problematic, I expect it to be partially reverted.

## [0.51.1] - 2025-05-20

- Added temporary workaround for potential new default `resource_constraint=STANDARD_GEN_1` for `STANDARD` warehouses. Previously it was `null`.

## [0.51.0] - 2025-05-15

- Introduced `DATABASE_ROLE` object type. Currently, it can be used for outbound shares only.

## [0.50.0] - 2025-05-09

- Introduced `future_grants` for technical roles.
- Added extra validation to prevent `OWNERSHIP` privilege being assigned via technical roles.
- Reworked mechanism of cross-checking existing grants vs. future grants defined in config. It no longer creates new objects in large quantities.

## [0.49.2] - 2025-04-23

- Introduced explicit `object_type` to `source_type` mapping for `STREAM`. It should help to reduce naming inconsistency presented in output of `SHOW STREAMS` command.
- Added `STREAM` tests targeting `EXTERNAL_TABLE` and `STAGE` (directory table).
- Added workaround for Snowflake bug related to `SHOW STREAMS` command returning not fully qualified names for `STAGE` targets.

## [0.49.1] - 2025-04-23

- Added explicit `.rstrip(";")` call when reading `text` from `VIEW` and `MATERIALIZED_VIEW` metadata. Other object types should not be affected by trailing semicolon problem.
- Fixed issue with lower-cased encryption type causing forced replace for `STAGE` objects.

## [0.49.0] - 2025-04-23

- Added initial implementation for `SEMANTIC_VIEW` object type.
- Reworked grants checking mechanism for outbound shares. Existing grants created by external tools and matching grant patterns in config will not be dropped.
- Reworked building of grant names. Now it tries to detect current env_prefix and put it into corresponding argument.
- Adjusted destroy sequence. Moved outbound share above `DATABASE` in order to mitigate shares blocking database and role drops.
- Bumped minimum Python version from 3.8 to 3.9.
- Bumped maximum Python version in tests from 3.11 to 3.12.

## [0.48.1] - 2025-04-16

- Added explicit `.rstrip(";")` call when reading `text` from `DYNAMIC_TABLE` metadata. It should help to prevent re-creation of dynamic tables.

## [0.48.0] - 2025-04-15

- Added `FILE` data type.
- Added `DATASET` object type. It is currently not managed by SnowDDL, but can be used for create and future grants in permission models.
- Added parameter `is_aggregate` for `FUNCTION` object type. It works with Python user-defined aggregate functions.

## [0.47.0] - 2025-04-09

- All parameters are now required for authentication policy. Snowflake has changed defaults recently. Hardcoding defaults is no longer a viable strategy.
- Added parameters `scheduling_mode`, `success_integration`, `log_level`, `target_completion_interval`, `serverless_task_min_statement_size`, `serverless_task_max_statement_size` for `TASK` object type.
- Added test for `TASK` with multi-statement Snowflake script.

## [0.46.0] - 2025-03-25

- Parameter `value_list` for `NETWORK_RULE` is no longer required.
- Added parameter `algorithm` for `SECRET`. Type `SYMMETRIC_KEY` is now supported.

## [0.45.0] - 2025-03-24

- Separated `DatabaseAccessRoleResolver` into `DatabaseOwnerRoleResolver`, `DatabaseReadRoleResolver`, `DatabaseWriteRoleResolver`.
- Separated `SchemaAccessRoleResolver` into `SchemaOwnerRoleResolver`, `SchemaReadRoleResolver`, `SchemaWriteRoleResolver`.
- Separated `WarehouseAccessRoleResolver` into `WarehouseMonitorRoleResolver`, `WarehouseUsageRoleResolver`.
- Moved creation of database owner roles and schema owner roles after creation of read and write roles in execution sequence order.
- Removed dependency checks from database owner roles and schema owner roles, no longer needed.
- Added `owner_schema_read`, `owner_schema_write` parameters for `DATABASE` object type. It is now possible to grant individual schema access to database owners.
- Removed permission model restrictions from `owner_database_read`, `owner_database_write` parameters of `DATABASE` object type. It is now possible to grant database access regardless of its permission model settings.

This change aims to eliminate inconsistencies related to interactions between database roles and schema roles. It should help to simplify introduction of new role types in the future.

## [0.44.4] - 2025-03-20

- Added explicit validator preventing technical roles from using `ALL` privilege. Each individual privilege must be defined explicitly.

## [0.44.3] - 2025-03-08

- Enabled `client_store_temporary_credential` for authenticator `externalbrowser`.

## [0.44.2] - 2025-03-03

- Added support for serverless alerts. Parameter `WAREHOUSE` for object type `ALERT` is now optional.
- Fixed tests for object type `USER` related to recent changes in output of `SHOW USERS` command.

## [0.44.1] - 2025-02-13

- Added workaround for `AWS_SNS_TOPIC` DIRECTORY parameter not being present in output of `DESC STAGE` command. It should be possible to use this parameter without triggering `ValueError`.

## [0.44.0] - 2025-02-12

- Reworked `OUTBOUND_SHARE` resolver. Now it supports more than 3 accounts per share. `SET ACCOUNTS` command was replaced with `ADD ACCOUNTS` and `REMOVE ACCOUNTS`, since `SET ACCOUNTS` no longer supports `SHARE_RESTRICTIONS` parameter.

## [0.43.0] - 2025-01-31

- Introduced action `validate`. It prepares and validates config, but stops right before connecting to Snowflake. It might be helpful for automated checks and git hooks.
- Removed `self.engine` from application classes. Now engine is created and closed only during `execute()` call, but not during `__init__`.

This change should not have any impact, unless you have custom application classes. In this case replace `with self.engine` call with `with self.get_engine()`. Some output functions now also accept `engine` argument instead of relying on `self.engine`.

## [0.42.1] - 2025-01-30

- Prevented SnowDDL from trying to change `OWNERSHIP` of Notebook object. This change is explicitly [not supported](https://docs.snowflake.com/en/user-guide/ui-snowsight/notebooks-limitations) by Snowflake.

## [0.42.0] - 2025-01-29

- Introduced logic to `.lstrip(" \n\r\t").rstrip(" \n\r\t;")` from object config parameters containing SQL snippets:
  - AGGREGATION_POLICY: `body`;
  - DYNAMIC_TABLE: `text`;
  - MASKING_POLICY: `body`;
  - MATERIALIZED_VIEW: `text`;
  - PROJECTION_POLICY: `body`;
  - ROW_ACCESS_POLICY: `body`;
  - TASK: `body`;
  - VIEW: `text`;

This change should help to prevent issues with these characters causing SnowDDL to re-create object constantly. Affected objects might be re-created once after the update.

FUNCTION and PROCEDURE are not affected by this change, since their bodies may contain code which is not SQL.

## [0.41.0] - 2025-01-26

- Changed naming for some roles automatically created by SnowDDL to prevent collisions with native Snowflake entities, specifically `DATABASE ROLES`:
  - `DatabaseRole` -> `DatabaseAccessRole`
  - `SchemaRole` -> `SchemaAccessRole`
  - `ShareRole` -> `ShareAccessRole`
  - `WarehouseRole` -> `WarehouseAccessRole`

This change affects SnowDDL internals only. Config format and business logic remains the same. Names of roles in Snowflake account remain the same. Only names of files, classes and constants were changed.

## [0.40.0] - 2025-01-08

- `VIEW` object type is now supported as a valid target for `STREAM`. Streams are resolved AFTER views.
- Added `change_tracking` parameter for views.
- Added validation of `change_tracking=True` for `EVENT_TABLE`, `TABLE` and `VIEW` targeted by `STREAM`.
- Reworked `STREAM` replace conditions. Now resolver should react to changes in `object_type` and `object_name` properly.
- Stale streams will be suggested for replacement even if all other parameters are the same. It is especially important for streams on views.
- Added "replace reasons" comments before `CREATE OR REPLACE STREAM` for better clarity. It is similar to "replace reasons" on tables.
- Renamed technical object type `EXTERNAL_VOLUME` into `VOLUME`. It is necessary for grants to operate properly.
- Added tests for streams.

## [0.39.1] - 2025-01-06

- Fixed error when `TableResolver` tries to run `DESCRIBE SEARCH OPTIMIZATION` on `TABLE` which does not exist yet.
- Fixed error when `AuthenticationPolicyResolver` tries to run `POLICY_REFERENCES()` on `USER` which does not exist yet.

These changes take effect mostly during `plan` action and should not have noticeable impact on `apply`.

## [0.39.0] - 2025-01-01

- Increased default number of workers from 8 to 32.
- Introduced basic benchmark to estimate how number of workers impacts final performance.
- Added dependency validations for DYNAMIC_TABLE, HYBRID_TABLE, TASK, VIEW.

## [0.38.0] - 2024-12-17

- Introduced initial implementation of `ICEBERG_TABLE` object type. Currently only unmanaged Iceberg tables are supported.
- Added parameters `external_volume` and `catalog` for `SCHEMA` object type, required for Iceberg tables to work.
- Split `run_test.sh` script into two scripts: `run_test_full.sh` and `run_test_lite.sh`. The Lite version does not run tests which require complicated setup for external resources. At this moment it skips Iceberg tables.
- Added `iceberg_setup.sql` for tests, helps to prepare environment for Iceberg table tests.

Managed Iceberg tables will be implemented if we see a sufficient interest from users.

## [0.37.4] - 2024-12-06

- Relaxed argument validation for `oauth_snowpark` authenticator.

## [0.37.3] - 2024-12-06

- Added `oauth_snowpark` authenticator to simplify running SnowDDL inside Snowpark containers.

## [0.37.2] - 2024-12-05

- Improved handling of new columns with default values during replace table.

## [0.37.1] - 2024-12-05

- Fixed issue with database role grants pointing to database with `schema_owner` ruleset.

## [0.37.0] - 2024-12-04

This is a major update to config parsing and validation, which introduces some breaking changes. [Read more about it](https://docs.snowddl.com/breaking-changes-log/0.37.0-december-2024).

- Moved parsing errors from `SnowDDLConfig` class into individual `Parser` classes, now works similar to `Resolvers`.
- Introduced a concept of `IdentPattern`. It is a special class used to define patterns to match object names in config.
- Introduced a concept of `GrantPattern`. It is a special class used to define grants for objects defined by `IdentPattern`.
- Significantly reworked `BusinessRoleBlueprint`, `TechnicalRoleBlueprint`, `DatabaseBlueprint`, `SchemaBlueprint`, `OutboundShareBlueprint`. Moved grant generation logic from parsers to resolvers. Programmatic config update is required.
- Introduced concept of `Validators` running after all parsers and programmatic config to validate an entire config.
- Moved some validations from existing parsers to validators.
- Improved error handling while parsing config files with multiple entities. Now each entity is processed separately and may raise a separate exception.
- Switched all calls of `information_schema.policy_references()` table function to `SNOWFLAKE` database. Other databases may not exist, especially during very first `plan` action.
- Moved database role grants for shares from `global_roles` to `share_read` parameter. Currently, there are no more uses for database role grants, so thematically it makes sense.
- Reworked `StageFileBlueprint` to operate using `Path` objects instead of strings. It helps to improve general compatibility with Windows OS.

## [0.36.2] - 2024-11-28

- Added `CORTEX_SEARCH_SERVICE` object types for grants.
- Added skip logic for virtual columns when replacing table with CTAS.

## [0.36.1] - 2024-11-25

- Attempted to fix directory separator issues inside `DirectoryScanneer` on Windows.

## [0.36.0] - 2024-11-23

- Introduced support for both `.yml` and `.yaml` config file extensions. Previously it was only `.yaml`.
- Implemented lists as possible placeholder values. Previously only scalar values were supported.
- Changed default values for `FileFormat.format_options`, `User.session_params`, `Warehouse.warehouse_params` from `None` to `{}`. It should help to prevent errors when blueprints are created dynamically in code.
- Removed `.grep()` calls and improved performance of config directory traversing.

## [0.35.1] - 2024-11-11

- Added skip for stage DIRECTORY property `DIRECTORY_NOTIFICATION_CHANNEL`. It is an informational property, should not be compared.

## [0.35.0] - 2024-11-08

- Added explicit notice when `CREATE OR REPLACE TABLE` is about to drop a column from table.
- It is now possible to set `is_sandbox: false` on schema level when `is_sandbox: true` on database level.
- Fixed ENV variable name `SNOWFLAKE_ROLE`.

## [0.34.4] - 2024-11-03

- Added missing conversion logic for `DatabaseBlueprint` when operating in SingleDB mode. It no longer prevents schemas from being dropped in this mode.

## [0.34.3] - 2024-10-18

- Added `ICEBERG_TABLE` object type to make it available for grants and permission models.

## [0.34.2] - 2024-10-18

- Added parameters `owner_database_read`, `owner_database_write` to `DATABASE` config. It only works if both current database and target database has permission model with `database_owner` ruleset.

## [0.34.1] - 2024-10-14

- Fixed issue with ACCOUNT-level policy references.

## [0.34.0] - 2024-10-13

- Introduced CLI option `--env-prefix-separator` which allows to choose separator for env prefix from one of three pre-defined variants: `__`, `_`, `$`. Default is `__`.
- Implemented `AUTHENTICATION_POLICY` object type. It can be referenced from `ACCOUNT_POLICY` and `USER` configs.
- Reworked `WAREHOUSE` resolver, implemented `resource_constraint` parameter for Snowpark-optimized warehouses.

## [0.33.0] - 2024-10-11

This is a major update to policies, which introduces some breaking changes. [Read more about it](https://docs.snowddl.com/breaking-changes-log/0.33.0-october-2024).

- Introduced `ACCOUNT_POLICY` config to set ACCOUNT-level policies. Currently only `NETWORK_POLICY` is supported, but more policy types will be added in the future.
- Reworked `NETWORK_POLICY` object type. Now it behaves similarly to other policies.
- Setting `NETWORK_POLICY` on `ACCOUNT` now requires `account_policy.yaml`. Setting it via `account_params.yaml` no longer works.
- Setting `NETWORK_POLICY` on `USER` now requires explicit `network_policy` parameter. Setting it via `session_params` no longer works.
- It is now possible (and recommended) to assign `AGGREGATION_POLICY`, `MASKING_POLICY`, `PROJECTION_POLICY`, `ROW_ACCESS_POLICY` via config of specific `TABLE` or `VIEW` instead of mentioning all references in policy config. Old `references` will keep working, but marked as "deprecated" in documentation.
- Introduced separate sequence for "destroy" action. Previously we used "apply" sequence for "destroy", but it may cause issues with some policies. Also, "destroy" sequence is much shorter overall.
- Introduced logic to remove `NETWORK_RULE` references before dropping object itself. Rule cannot be dropped if it still has references.
- `NETWORK_RULE` can now be ALTER-ed if only VALUES_LIST was changed. Previously network rules were always REPLACED.
- Added `type` parameter for `USER`.

## [0.32.0] - 2024-09-24

- Introduced basic "elapsed timers" for performance debugging. Can be enabled with `--show-timers` CLI parameter.
- Added basic support for `VECTOR` type. It can be used for `TABLE`, but not for `FUNCTION` or `PROCEDURE` due to issues with overloading.
- Converting tables with auto-increment now recognizes `ORDER` and `NOORDER` flags.
- Converting views without newline after `AS` is now possible.

## [0.31.2] - 2024-09-05

- Implemented custom `__eq__` method to check `Grants`. It helps to take into account edge case for `INTEGRATION` object grants not returning specific integration type from `SHOW GRANTS` command.

## [0.31.1] - 2024-09-05

- Fixed grants on `EXTERNAL ACCESS INTEGRATION` trying to use full object name instead of simplified object name.
- Reworked how simplified object type names are implemented internally. Now we have normal `singular` name, `singular_for_ref` used in context of policy references, `singular_for_grant` used in context of granting permissions.
- Added more specific identifier type for `ExternalAccessIntegrationBlueprint.full_name` to prevent issues with env prefix and testing.
- Fixed test for `TASK` related to Snowflake changing minimum value of `USER_TASK_MINIMUM_TRIGGER_INTERVAL_IN_SECONDS` parameter.

## [0.31.0] - 2024-08-16

- Implemented `share_read` parameter for `BUSINESS ROLE` and `owner_share_read` parameter for `DATABASE` and `SCHEMA`.
- Using `share_read` parameter now automatically generates `SHARE_ROLES` with `IMPORTED_PRIVILEGE` on specific share.
- `global_roles` parameter can now accept database roles in addition to normal roles, e.g. `SNOWFLAKE.OBJECT_VIEWER`.

## [0.30.5] - 2024-08-15

- Added missing parameters for `TASK`.
- Removed unused code and objects related to inbound `SHARES`. Such shares should be created manually by `ACCOUNTADMIN` and granted to business roles via `global_roles`.
- Skipped data metric functions when reading metadata of existing `FUNCTIONS`.

## [0.30.4] - 2024-08-05

- Added logic to actually remove blueprints from config on `remove_blueprint()` call.

## [0.30.3] - 2024-07-17

- Added `NOTEBOOK` object type, so now it can be used for grants.

## [0.30.2] - 2024-07-17

- Allowed passing raw private key with `SNOWFLAKE_PRIVATE_KEY` environment variable for convenience of GitHub actions. This is an addition to original `SNOWFLAKE_PRIVATE_KEY_PATH`, but does not require creation of file.

## [0.30.1] - 2024-07-15

- Added missing `__init__.py` to `fernet` package. Make sure this package is included by `find:` during build process.

## [0.30.0] - 2024-07-14

- Introduced built-in Fernet encryption for values in YAML configs, which is mostly useful for user passwords and various secrets.
- Added YAML tags `!encrypt` and `!decrypt`.
- Added ability to rotate keys for all config values encrypted with Fernet.
- Made `business_roles` optional for `USER` object type.

## [0.29.2] - 2024-07-11

- Fixed parsing error of `secrets` parameter for `PROCEDURE`.

## [0.29.1] - 2024-07-08

- Implemented parameters `match_by_column_name` and `include_metadata` for `PIPE` object type.
- Adjusted grant name parsing logic to extract arguments only from object types which support overloading.
- Included currently unknown data types to graceful warning logic for non-conforming identifiers. It should prevent SnowDDL from terminating with exception in case of encountering manually created `FUNCTION` or `PROCEDURE` with data type like `VECTOR` or `MAP`.

## [0.29.0] - 2024-06-12

- Implemented `AGGREGATION_POLICY`, `PROJECTION_POLICY` object types.
- Added property `exempt_other_policies` for `MASKING_POLICY`.
- Added CLI option `--apply-all-policy` to execute SQL for all types of policies.
- Prepared test objects for all types of policies.

## [0.28.3] - 2024-06-08

- Implemented graceful warning when encounter identifier which does not conform to SnowDDL standards while processing existing role grants. Previously it caused SnowDDL to stop with hard error.

## [0.28.2] - 2024-05-28

- Relaxed view parsing regexp in `VIEW` converter.

## [0.28.1] - 2024-05-21

- Refactored default permission model to init into `Config` class directly. No longer depends on parser.
- Refactored `DatabaseBlueprint` and `SchemaBlueprint` to make `permission_model` back to string and make it optional. It should help to simplify dynamic config generation scenarios when permission models do not matter.

## [0.28.0] - 2024-05-16

- Implemented more advanced pattern matching with wildcards, which is used primarily for business roles.
- Added new parameters for `DYNAMIC_TABLE` which were introduced when this object type went into General Availability.

## [0.27.2] - 2024-05-09

- Restored `USAGE` future grant on `STAGE` object type for default permission model. `READ` grant is still not enough to access external stages properly.

## [0.27.1] - 2024-05-08

- Granted schema OWNERSHIP privilege to DATABASE OWNER role. Unfortunately, it seems to be the only way to allow external tools to DROP schemas.

## [0.27.0] - 2024-05-06

This is a major update to permissions and SnowDDL internals, which introduces some breaking changes. [Read more about it](https://docs.snowddl.com/breaking-changes-log/0.27.0-may-2024).

- Introduced a concept of "Permission model", which allows to customize create grants and future grants. Previously these grants were hardcoded.
- Permission model can operate using default "schema owner" ruleset or new "database owner" ruleset, which is designed specifically for external ETL tools which try to create their own schemas, like Fivetran and Airbyte.
- Changed `OWNERSHIP` of the following object types to schema owner role: `ALERT`, `DYNAMIC_TABLE`, `EVENT_TABLE`, `STAGE`. Previously these object types were owned by SnowDDL admin role.
- Added new parameters for `SCHEMA` related to  permission management: `owner_warehouse_usage`, `owner_account_grants`, `owner_global_roles`.
- Added new parameters for `DATABASE` related to permission management: `owner_integration_usage`, `owner_warehouse_usage`, `owner_account_grants`, `owner_global_roles`.
- Added new parameters for `BUSINESS_ROLE` related to permission management: `database_owner`, `database_write`, `database_read`.
- Renamed `TECH_ROLE` to `TECHNICAL_ROLE`. Old configs with `tech_roles` parameter are still supported, no need to change anything.
- Introduced a concept of "account grants" - special type of grants on entire account. The main difference is lack of grant "name".
- Added an option to set custom `account_grants` for `TECHNICAL_ROLE`.
- Reworked internals regarding future grants. Future grants are now automatically applied to existing objects on creation. Future grants on `DATABASE` are now supported. Previously it was only supported on `SCHEMA`.
- Reworked check for exotic table types in `TABLE` resolver. Now it should no longer fail when Snowflake keeps adding and removing columns about exotic table types in `SHOW TABLES` output.
- When trying to revoke `OWNERSHIP`, it will be transferred to SnowDDL admin role instead of skipping this change altogether.
- Fixed future grants for `ALERT` object type.
- Fixed blueprint class reference for `HYBRID_TABLE`.
- Added better error messages when trying to convert `TRANSIENT` `DATABASE` or `SCHEMA` to non-`TRANSIENT`, or vice versa.

## [0.26.0] - 2024-04-16

- Introduced the concept of "intention cache". Initially it will be used to store and check intentions to drop or replace parent objects, so child objects can be properly resolved during "plan" action. For example, `DROP TABLE` command implicitly drops all table constraints, so there is no need to generate SQL commands to drop constraints.
- Reverted explicit setting to destroy schemas in SingleDB. It should be handled automatically by "intention cache" checks.
- Reworked `HYBRID_TABLE` to apply all constraints on table creation. Wait for Snowflake to resolve `FOREIGN KEY` issues with Hybrid Tables.

## [0.25.3] - 2024-04-11

- Added explicit setting to destroy schemas. Use it in SingleDB mode only. Do not attempt to destroy schemas in normal mode.
- Set `TARGET_DB` automatic placeholder earlier, but only if `--target-db` argument was specified.

## [0.25.2] - 2024-04-03

- Added CLI options `--refresh-stage-encryption` and `--refresh-secrets` to SingleDB mode.

## [0.25.1] - 2024-03-21

- Prevented SingleDB mode from asking for `--destroy-without-prefix` CLI option which is not possible to set on "destroy" action.
- Ensured schemas are correctly "destroyed" even when `DatabaseResolver` is not present in resolver sequence. Most schema objects are still being ignored.

## [0.25.0] - 2024-03-20

- Added browser-based SSO authentication (thanks to Joseph Niblo).

## [0.24.0] - 2024-03-11

- Implemented `HYBRID_TABLE` object type using short hash.
- Switched `depends_on` implementation from list to set, which should help to avoid deduplication problem entirely.
- Added SQL comment with specific replace reasons when replace table is required.
- Adjusted replace table logic to avoid unnecessary type casting when data type was not changed.
- Added some tests for `HYBRID_TABLE`.

## [0.23.2] - 2024-03-08

- Skipped all new fancy table types while working on normal `TABLE` in resolver, converter and during cloning.
- Added explicit `MONITOR`, `OPERATE` and `SELECT` privileges for `DYNAMIC_TABLE` for schema owner role.
- Added explicit `SELECT` privilege for `DYNAMIC_TABLE` for schema read role.
- Updated handling of metadata for optional arguments in `FUNCTION` and `PROCEDURE`. Snowflake replaced brackets-syntax `[, NUMBER]` with more traditional `, DEFAULT NUMBER`.

You may have to run SnowDDL with flag `--refresh-future-grants` to apply new privileges to existing dynamic tables.

## [0.23.1] - 2024-01-17

- Added `owner_integration_usage` parameter for `SCHEMA`. It grants usage privilege to schema owner role on integrations pre-configured outside SnowDDL.

## [0.23.0] - 2024-01-16

- Added remaining parameters for `TASK`.
- Added `is_ordered` for `SEQUENCE`.
- Added converter for `TASKS` (thanks to Osborne Hardison).
- Adjusted converter for `TABLE` to ignore event tables.
- Fixed issue with ALTER for `STAGE` objects trying to apply `REFRESH_ON_CREATE` to existing objects, which is not allowed.

## [0.22.1] - 2024-01-06

- Added `error_notification` for `PIPE`.
- Added tests for `PIPE`.

## [0.22.0] - 2023-11-23

- Introduced `NETWORK RULE`, `SECRET`, `EXTERNAL ACCESS INTEGRATION` object types.
- Added `EXTERNAL_ACCESS_INTEGRATIOS` and `SECRETS` parameters for functions and procedures.
- Added ability to set `default` for function and procedure arguments.
- Fixed issue with event tables being dropped while processing normal tables.
- Implemented "owner" check via `SHOW GRANTS` for `NETWORK POLICY` and `EXTERNAL ACCESS INTEGRATION`. "Owner" column is normally not available for these objects types.
- Added `--env-admin-role` CLI option.

## [0.21.0] - 2023-11-01

- Introduced custom value for application option (`SnowDDL <version>`) while opening Snowflake connection. Now it should be possible to find sessions created by SnowDDL using `SESSIONS` system view.
- Added `--query-tag` CLI option to set custom `QUERY_TAG` session parameter.
- Fixed pydantic deprecation warning related to `__fields__`.
- Added explicit `.close()` call for Snowflake connection after execution of CLI commands. It should help to terminate SnowDDL sessions earlier, regardless of `CLIENT_SESSION_KEEP_ALIVE` parameter.

## [0.20.1] - 2023-10-20

- Added additional debug logs for `VIEW` resolver in attempt to diagnose rare unnecessary re-creation problem.

## [0.20.0] - 2023-10-13

- Replaced blueprint dataclasses with `pydantic` V2 models. Dataclasses are no longer used.
- Introduced a lot of default parameter values for the majority of blueprints and related objects. It should make the custom code operating on config and blueprints more clear. It will also prevent this code from breaking when new optional parameters are added to blueprints.
- Introduced `black` for code formatting. Reformatted entire codebase.
- Introduced `ruff` for code linting. Fixed or explicitly skipped ruff warnings across the entire codebase.
- Introduced the ability to dynamically add custom blueprints and adjust existing blueprints by placing Python modules in special config directory `__custom`.
- Database names starting with `__` (double underscore) will now be ignored. It is necessary to support more special config sub-directories in future.

## [0.18.2] - 2023-08-16

- When comparing grants, run `REVOKE` commands prior to `GRANT` commands. It should help to resolve issues with `OWNERSHIP` future grant, which should be revoked before a new `OWNERSHIP` grant can be added.

## [0.18.1] - 2023-07-26

- Ignore grants for object types which are currently not supported by SnowDDL.

## [0.18.0] - 2023-07-18

- Added initial implementation of table cloning while using `--env-prefix` argument.
- Fixed issue with `STAGE` re-applying `directory` parameter on every run.
- Fixed issue with `DYNAMIC_TABLE` re-applying `target_lag` parameter on every run.
- Fixed missing `change_tracking` parameter for some `DYNAMIC_TABLE` tests.

## [0.17.1] - 2023-07-16

- Improved handling of `PRIMARY_KEY` when column list is being changed.

## [0.17.0] - 2023-07-10

- Implemented `DYNAMIC_TABLE` object type.
- Implemented `EVENT_TABLE` object type (only with `change_tracking` parameter).

## [0.16.1] - 2023-06-08

- Do not remove accounts from `OUTBOUND_SHARE` if `accounts` parameter was not set in config. Outbound shares without explicitly defined accounts are managed by Snowflake Marketplace.

## [0.16.0] - 2023-05-08

- Implemented custom YAML tag `!include`, which allows to load specific config parameters from external files. It helps to maintain proper syntax highlight for SQL snippets (such as `VIEW` text) and bodies of Java / Scala / Python UDFs.
- Added more tests for `PROCEDURE` object type.

## [0.15.0] - 2023-05-03

- Switched from packaging via legacy `setup.py` to `pyproject.toml` and `setup.cfg`.

## [0.14.4] - 2023-04-22

- Grant `CREATE FILE FORMAT` privilege for OWNER schema roles. It should help to handle common use case when external tools try to create a `FILE_FORMAT` object before running `COPY INTO` command.

## [0.14.3] - 2023-03-08

- Move `STRICT` and `IMMUTABLE` before `RUNTIME_VERSION` in SQL generated for object types `FUNCTION` and `PROCEDURE`.

## [0.14.2] - 2023-02-26

- Added `is_memoizable` for `FUNCTION` object type.
- Added tests for `FUNCTION` object type.
- Starting slash `/` in `STAGE FILE` path is now optional.
- Runtime version for `FUNCTION` and `PROCEDURE` in YAML config can now be defined either as `number` or as `string`. Previously it was only defined as string, which caused confusion for numeric versions, like Python "3.8".

## [0.14.1] - 2023-02-23

- Added `__hash__` implementation for `Ident` objects. It allows usage of such objects as keys for dictionaries.

## [0.14.0] - 2023-02-12

- Implemented `ALERT` object type.
- Added better error message for missing `text` in YAML config for `VIEW` object type.

## [0.13.0] - 2023-01-24

- Completely reworked `STAGE` object type resolver. Now it checks actual property values and does not rely on short hash anymore. `STAGE` objects will be re-created only when absolutely necessary. ALTER will be applied for the majority of changes.
- Introduced CLI option `--refresh-stage-encryption` to re-apply encryption parameters for each external `STAGE`. Normally it is not possible to compare config encryption parameters with existing parameters in Snowflake.
- Introduced a few "safe" alters for `TABLE` object type: (1) add new column, (2) change comment on table, (3) change comment on specific column. Previously all alters for `TABLE` were unsafe.
- `ROLE` resolver will no longer try to revoke `OWNERSHIP` grant on objects. This grant can only be transferred.
- `ROLE` resolver will now revoke `WRITE` permission on `STAGES` before trying to revoke `READ` permission.

## [0.12.3] - 2022-12-25

- Fixed incorrect condition checking `comment` property for `WAREHOUSE` object type, which caused every warehouse to be re-created on every run.
- `FILE_FORMAT` object type is now properly replaced when `type` was changed. Other changes are still applied using `alter file format` command.
- Added tests for `PROCEDURE` and `FILE_FORMAT` object types.

## [0.12.2] - 2022-12-04

- Fixed incorrect order of parameters when resolving `PROCEDURE` with both `comment` and `is_execute_as_caller`.
- Added protection from `FUNCTION` and `PROCEDURE` arguments with TIMESTAMP-like type and non-default precision. Snowflake bug, case 00444370.

Tests for UDFs and procedures are expected to be added in the next version.

## [0.12.1] - 2022-11-29

- Fixed a bug with `session_params` being ignored for `USER` object type. Added additional checks to tests.

## [0.12.0] - 2022-11-23

- (!breaking change!) Object types `NETWORK_POLICY` and `RESOURCE_MONITOR` now use env prefix, similar to other account-level objects. Previously env prefix was ignored for these object types.
- (!breaking change!) Object types `NETWORK_POLICY` and `RESOURCE_MONITOR` are now dropped during `destroy` action as long as `--apply-network-policy` and `--apply-resource-monitor` options are present.
- Added `global_resource_monitor` parameter for `WAREHOUSE` object type. Original `resource_monitor` now refers to monitor defined in config and managed by SnowDDL. New `global_resource_monitor` refers to monitor managed outside SnowDDL.
- User with `ACCOUNTADMIN` privileges is now required to run tests. It is not possible to test `RESOURCE_MONITOR` object type otherwise.
- Fixed a bug with `warehouse_params` not being applied for `WAREHOUSE` object type.
- Fixed a bug with `WAREHOUSE` parameters not being properly updated in specific edge cases.
- Added tests for `WAREHOUSE`, `NETWORK_POLICY`, `RESOURCE_MONITOR` object types.

## [0.11.0] - 2022-11-16

- Implement query acceleration and object parameters for `WAREHOUSE` object type.
- Prevent suggestion of individual schema object drops if an entire schema was dropped.
- Add automatic placeholder `TARGET_DB` for SingleDB mode. It holds full identifier of target database.
- Add Snowflake account name and region to context object and logs.
- Add special conversion logic for `IDENTITY` columns of object type `TABLE`. Such columns are converted into `SEQUENCE` objects automatically.
- Rework naming of tests and objects in tests. It should help to streamline and speed up implementation of new tests.
- Add complete SQL file with all commands required to set up a new Snowflake test account from scratch.

## [0.10.0] - 2022-10-19

- Add `is_transient` and `retention_time` for `TABLE` object type config.
- Add `is_transient` to `TABLE` object type converter.
- Implement advanced SEARCH OPTIMIZATION on specific columns. NB: VARIANT column paths are currently not supported due to high complexity of parsing `target` column from output of `DESC SEARCH OPTIMIZATION` command.

## [0.9.9] - 2022-10-13

- Strip trailing spaces from each line of view text during `VIEW` object type conversion. It prevents formatting issues described in [pyyaml#411 issue](https://github.com/yaml/pyyaml/issues/411).

## [0.9.8] - 2022-10-11

- Add `collate` support for `TABLE` object type conversion.

## [0.9.7] - 2022-10-05

- Try to fix markdown formatting on PyPi.
- Enable converter for object type `VIEW` (currently not documented, work in progress).

## [0.9.6] - 2022-09-09

- Prevent `USER_ROLE` resolver from dropping grants other than `ROLE` grants. User roles may accumulate random grants during normal operation from temporary tables, temporary stages, manually created objects in schemas not managed by SnowDDL.
- Change testing Snowflake account once again.

## [0.9.5] - 2022-08-29

- Implement missing `comment` parameter for `USER` object type.
- Add more tests.

## [0.9.4] - 2022-08-23

- Added new supported data type `GEOMETRY` (in addition to existing `GEOGRAPHY`).
- Added env variable `SNOWFLAKE_ENV_PREFIX` to specify `--env-prefix` without explicitly mentioning it in CLI command.
- Added a workaround for Snowflake bug, which creates a grant for hidden MATERIALIZED VIEW when search optimization is enabled for a table.
- Completely reworked an approach to tests. Now tests are executed in 3 steps, each step consists of "snowddl apply" followed by pytest execution. Now it should be much easier to add and maintain a large number of test.

## [0.9.3] - 2022-08-19

- Expose internal query builder `SnowDDLQueryBuilder` as public class. Now it can be used in external projects.
- Minor internal changes in SQL formatter.

## [0.9.2] - 2022-08-15

- Implemented proper ALTER for `FILE_FORMAT`, fixed a bug when SnowDDL tried to re-create `FILE_FORMAT` which already exists. Also, `EXTERNAL_TABLE` will not lose association with `FILE_FORMAT` after ALTER.
- Object types `EXTERNAL_FUNCTION`, `EXTERNAL_TABLE`, `FUNCTION`, `PROCEDURE` are now correctly resolved as REPLACE instead of ALTER, when object was actually replaced by `CREATE OR REPLACE ...` command.

## [0.9.1] - 2022-08-13

- Fixed incorrect encoding while opening files on Windows machines. Now it is explicitly set to `utf-8`.

## [0.9.0] - 2022-08-01

- (!breaking change!) Parameter `after` of `TASK` object type is now array of strings to support newly released [DAG-feature](https://docs.snowflake.com/en/user-guide/tasks-intro.html#dag-of-tasks). Previously it was a basic string.
- Fixed a major bug with dependency resolution, when allocated full names were not preserved between cycles properly.
- Allowed `$` (dollar sign) character in identifiers.
- Added basic `expression` parameter to `TABLE` columns, as an experimental feature. Currently, it requires fully resolved and normalized SQL expression. Otherwise, SnowDDL will fail to perform expression comparison and suggest re-creating a table on every run.
- Added `--include-databases` and `--ignore-ownership` options for `snowddl-convert` entry-point.

## [0.8.0] - 2022-07-28

- Implemented `OUTBOUND_SHARE` object type.
- Implemented test version of `INBOUND_SHARE` object type, which is currently disabled during normal execution.
- It is now possible to specify `grants` for `TECH_ROLE` and `OUTBOUND_SHARE` using [Unix-style wildcards](https://docs.python.org/3/library/fnmatch.html).
- Fixed typo in `EXTERNAL_FUNCTION` blueprint parameter `api_integration`.
- Fixed type in `TECH_ROLE` JSON-schema used to validate YAML config.
- Improved patter-matching for specific `ROLE`-types. Now it should work properly with multi-letter role-suffixes.

## [0.7.4] - 2022-07-13

- `destroy` CLI action now adds option `--apply-unsafe` automatically. Option `--destroy-without-prefix` should still provide a sufficient protection from accidentally destroying everything on production.
- Dropping object types `ROLE`, `EXTERNAL TABLE`, `STAGE` is now considered "unsafe". Dropping `ROLE` prior to dropping other objects causes re-assignment of OWNERSHIP. Dropping `EXTERNAL TABLE` causes loss of associated meta-data (e.g. files, partitions), which cannot be restored easily. Dropping `INTERNAL STAGE` destroys all files in that stage.

## [0.7.3] - 2022-07-12

- Use special exit code `8` when any errors occurred inside resolvers or converters. Previously it was returned as exit code `0`.
- If user role was dropped manually, it will now be re-created and re-granted to corresponding user automatically.

## [0.7.2] - 2022-07-01

- Fixed `default_sequence` for table columns not being converted when using `singledb` mode.
- Fixed DEFAULT value not being applied properly when adding new columns using `ALTER TABLE ... ADD COLUMN`.
- Switched to another Snowflake Trial account.

## [0.7.1] - 2022-06-29

- Ignore `TEMPORARY STAGES` created by another sessions. Such stages should not appear in `SHOW STAGES` output, but they do.

## [0.7.0] - 2022-06-27

- Added `runtime_version`, `imports`, `packages`, `handler` for `PROCEDURE` object type.
- Added ability to set multiple columns for `returns` of `PROCEDURE` object type, now it is possible to define `RETURNS TABLE (...)`.
- Added initial `collate` support for `TABLE` columns.

## [0.6.1] - 2022-06-15

- Added `packages` for `FUNCTION` object type. Now it should be possible to use fully utilize Snowpark, Python and Java UDFs.
- `SnowDDLFormatter` is now exposed as public object, if you want to use it for something other than SnowDDL.

## [0.6.0] - 2022-06-05

- Implemented first version of `snowddl-singledb` entry-point. It is a simplified version of SnowDDL to manage schemas and objects in a single database only. Account-level objects, roles and grants are NOT resolved in this mode. Please check the documentation for more details.
- Schemas will no longer produce `DROP SCHEMA ...` SQL commands during `destroy` action without `--apply-unsafe` flag, similar to schema objects. All schemas are dropped implicitly after execution of `DROP DATABASE` anyway.
- Added `database_full_name` property for `SchemaIdent` and `SchemaObjectIdent` objects to simplify access to corresponding `DatabaseIdent` object.
- Replaced `argparse.Namespace` with basic `dict` for handling of CLI arguments. It helps to streamline access to specific arguments which may not be defined in other entry-points.

## [0.5.5] - 2022-05-31

- Fix missing grants for `schema_owner`, `schema_write`, `schema_read` business role options without wildcards.

## [0.5.4] - 2022-05-31

- Speed up SnowDDL execution by loading grants and future grants of existing roles in parallel.

## [0.5.3] - 2022-05-30

- Added a basic wildcard option while setting `schema_owner`, `schema_write`, `schema_read` options for business roles to match "all schemas in database". For example: `snowddl_db.*`. At least one schema matching wildcard condition should exist in config.

It is useful for managing generic script roles when new schemas are added and / or removed frequently.

## [0.5.2] - 2022-05-30

- Identifier objects were completely reworked. Now every identifier type has its own class with every part being named.
- Simplified blueprint objects. Removed `database`, `schema`, `name` fields from schema object blueprints. All this information is available as parts of `full_name`.
- Moved complex logic for "building" identifiers into dedicated module `ident_builder`.
- Performed initial preparation and testing for "singledb" entry point, which will be added in the next version.

## [0.5.1] - 2022-05-25

- Rework internal architecture of entry-points for SnowDDL CLI interface. Now it will be much easier to add new entry-points and to partially re-use existing entry-points in your own code.

## [0.5.0] - 2022-05-24

- Added parameters `login_name`, `display_name` for `USER` object type.
- Added argument `--placeholder-values` for CLI interface. It allows passing custom placeholder values in JSON format without creation of temporary file for `--placeholder-path`.

## [0.4.10] - 2022-05-12

- Fix grants not being revoked properly for object types which do not support FUTURE GRANTs.

## [0.4.9] - 2022-05-09

- Added parameters `partition_type` and `table_format` for `EXTERNAL TABLE` object type.
- `location.file_format` is now required parameter for `EXTERNAL TABLE`.

## [0.4.8] - 2022-05-06

- `OWNERSHIP` on `STAGE` objects are no longer granted to schema OWNER role via FUTURE GRANT. All stages will be owned directly by admin role instead. Otherwise, it is not possible to use external stages without explicit grant of `USAGE` on `STORAGE_INTEGRATION` object to the current role or schema owner role, which is not desirable.

In order to fix `OWNERSHIP` on stages, you may execute the following expression for each affected schema with stages and restart SnowDDL to re-apply other grants:

```
GRANT OWNERSHIP ON ALL STAGES IN SCHEMA <database>.<schema> TO ROLE <snowddl_admin_role> REVOKE CURRENT GRANTS;
```

## [0.4.7] - 2022-05-02

- Revert to session to original `WAREHOUSE` after execution of `WarehouseResolver` if necessary. Snowflake implicitly switches to newly created `WAREHOUSE` after successful CREATE statement, which is not desirable for the rest of the session.

## [0.4.6] - 2022-04-11

- `SHOW PROCEDURES` was replaced with `SHOW USER PROCEDURES`, in line with Snowflake release notes.
- Added `owner_schema_read`, `owner_schema_write` parameters for schema. If specified, grants READ or WRITE roles from other schemas to the OWNER role of the current schema. It helps to make objects in other schemas accessible for `VIEWS` and `PROCEDURES`. Normally OWNER role can only access objects in the current schema.
- Dependency management was enabled for schema roles.

## [0.4.5] - 2022-04-02

- MD5 markers which are automatically generated for `STAGE FILES` are now uploaded directly using `file_stream` option for `.execute()` command of Snowflake Python Connector. Temporary directory is no longer used.
- `file_stream` option is now available for `.execute_safe_ddl()`, `.execute_unsafe_ddl()`. It might be used in future for more advanced operations with contents of internal stages.

## [0.4.4] - 2022-03-27

- Added technical placeholder `env_prefix` which is always available for YAML configs. It should be used to access objects in other databases when specifying `VIEW` definitions (`${{ env_prefix }}db_name.schema_name.object_name`). Objects in the same database can still be accessed without specifying database name (`schema_name.object_name`).
- Fetching list of existing `STAGE FILES` no longer fails if stage exists in blueprints, but does not exist in Snowflake account.
- Resolver for `STAGE FILES` is now skipped when "destroy" action is being called. All files are destroyed automatically when stage is deleted.

## [0.4.3] - 2022-03-17

- Replaced explicit `format_exc()` calls during config validation with modern `TracebackException.from_exception().format()` API. Pre-formatted error messages will no longer be stored in `SnowDDLConfig`, but rather be formatted on demand using `Exception` object only.
- Fixed typos in some JSON schemas.
- Simplified the way how `.resolved_objects` property is being stored for resolvers. Now it is a basic `dict` with object full name as key and `ResolveResult` enum as value.

## [0.4.2] - 2022-03-12

- Added more tests for `TABLE` and `VIEW` object types.
- Improved project description.

## [0.4.1] - 2022-03-02

- Implemented `EXTERNAL FUNCTION` object type.
- Added validation for YAML config file names for object types supporting overloading.
- Re-create "invalid" `EXTERNAL TABLES` automatically.
- Switched test account to AWS.

## [0.4.0] - 2022-02-22

- Reworked parsers. Now most exceptions raised in parsers will no longer interrupt the program, but will be stored and reported later. Each reported exception now has a proper traceback and pointer to file which most likely caused the problem.
- Implemented [placeholders](https://docs.snowddl.com/basic/yaml-placeholders) in YAML configs.
- Config path is now fully resolved prior to execution, which should help to produce consistent logs regardless of symlinks or cwd.
- Added support for `STAGE FILE` object type, which is intended mainly for packages for Snowpark functions.
- Added support for Snowpark function options: `IMPORTS`, `HANDLER`, `RUNTIME_VERSION`.

## [0.3.1] - 2022-02-18

- Use `SYSTEM$BOOTSTRAP_DATA_REQUEST` to detect edition of Snowflake account.
- Drop admin role with prefix when calling `destroy` action with `--env-prefix`. Current role of connection reverts to original role without prefix.

## [0.3.0] - 2022-02-17

- Added `NETWORK_POLICY` and `RESOURCE_MONITOR` to list of supported object types.

## [0.2.1] - 2022-02-16

- Added `is_sandbox` for `DATABASE` object type, in addition to `SCHEMA` object type.
- Dump empty `params.yaml` files for `DATABASE` and `SCHEMA` during conversion to preserve empty schemas. Empty directories cannot be pushed to Git.
- Added basic safety checks for `env_prefix`. It cannot contain double underscore `__` and it cannot end with underscore `_`.

## [0.2.0] - 2022-02-15

- Added optional `-r` (ROLE) and `-w` (WAREHOUSE) arguments for SnowDDL CLI interface.
- Added basic converters from existing `DATABASE`, `SCHEMA`, `TABLE`, `SEQUENCE` objects to SnowDDL YAML configs.
- Removed future grants from `SCHEMA ROLE (WRITE)` for `VIEW` object type.
- "Getting Started Test" workflow now runs each config version twice to detect possible changes being missed on first run.
- Fixed bug with `comment` and `default` not being applied to `TABLE` columns in some cases.
- Fixed bug with short hashes being used as byte-strings instead of properly decoded pure `ascii` representations.
- Fixed bug with other alters being applied to columns dropped from `TABLE` in some cases.
- Fixed bug with table column comment not being applied immediately on `ADD COLUMN`.
- Fixed bug with role comment not being applied immediately on `CREATE ROLE`.
- Reworked the way how `comment` is being applied to `VIEW` object type. Snowflake implicitly modifies view `text` in `SHOW VIEWS` if it contains a `comment` during `CREATE VIEW`, which breaks view checks on subsequent runs.
- If `VIEW` was replaced, the resolve result is now `REPLACE` instead of `ALTER`.

## [0.1.1] - 2022-02-11

- Fixed typing annotations for `List` and `Dict` to make it compatible with Python 3.7.

## [0.1.0] - 2022-02-10

- SnowDDL was released under an open source license.
