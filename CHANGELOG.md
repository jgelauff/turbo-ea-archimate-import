# Changelog

All notable changes to this extension are documented here, newest first, in
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) format.

## [0.9.2] - 2026-12-31

### Fixed
- **Delete diagrams in the import log gives feedback.** The button shows a busy state, a result message says how many diagrams were removed, and the log row is updated (a run whose diagrams are all gone shows "—" instead of a button that does nothing). Only diagrams that failed to delete stay in the list.
- **View nodes link to their cards for files from another tool** (no `id-<uuid>` identifiers): when the element was not created in this run — the card already exists from an earlier import, or the element is a conflict — the node is matched to the card by exact name and card type instead of becoming an empty box.
- **View nodes without their own label get the element name** (most exchange files leave the node text empty), so an unlinked node is a readable box instead of an empty one.

## [0.9.1] - 2026-12-31

### Changed
- **Import log points to the Audit log** for the cards and relations of an import (the extension's batch), with a link that opens Admin → Settings → Audit log. The log table itself lists only the diagrams a run created, which are deleted from here.

## [0.9.0] - 2026-12-31

Version numbers now follow the ArchiMate® Export extension: this is the first
release under the aligned 0.9.x scheme (the previous release was 0.2.2).

### Added
- **Property keys are resolved since 0.9.0 (R-01).** A `property` is matched to its
  key via the definition's `identifier` (old `tea-…` refs) or the bracketed key token
  in the definition `<name>` (files re-exported by Archi); the export version is read
  from `tea-export-version` and shown, with a warning when the file comes from a newer
  export (R-10). A file with definitions but no recognised key shows a notice (R-04).
- **Properties Turbo EA does not know are kept (R-02, R-02b)** on the card as an
  attribute with an `ext-…` key; the preview lists them per card type (R-06).
- **Relation type from `tea-relation-type` (R-03)** when present and the endpoints fit.
- **Archived cards and inactive relations** are found (R-07).
- **Select values and stakeholder roles are validated** in the preview: an unknown
  option key or role makes the row a conflict with the valid values (R-08).
- **Choose the card type in the preview (R-09)** for element types the metamodel maps
  to several candidates (BusinessActor, Grouping).
- Links to the manual on the page (R-12).
- **Views are imported as diagrams (V-01–V-06).** `<views>` is parsed (including
  Archi's compressed DrawIO pages), the preview has a *Views* tab, apply builds the
  DrawIO XML per checked view (cards, relations, containers) and the page writes it
  with `POST /api/v1/diagrams` (needs `diagrams.manage`). An own import log
  (`ext_local_jgelauff__archimate_import_runs`) records each run and the diagrams it
  created, with a button to delete them again.

### Changed
- Version aligned with the export extension (0.2.2 → 0.9.0).

## [0.2.2] - 2026-12-29

### Changed

- **PNG logo.** The extension logo is now `logo.png` (a raster conversion of the
  earlier `logo.svg`); the manifest's `logo` points at it. SVG files are not
  accepted in the Turbo EA community extension repository, so the SVG is
  replaced.
- A failed import answers with a fixed message ("Import mislukt; zie de log van de
  backend") instead of the exception text; the exception is logged in the backend
  log. In the per-row errors the bridge's own message (a 409 "already exists at this
  level", a permission message) is still shown, but any other exception text is
  logged and replaced by a fixed message. The text could carry internals (SQL, paths)
  to the caller (CodeQL `py/stack-trace-exposure`).
- The bundle in `dist/` is re-packed from the committed source, so the
  community-repository submission (0.2.2) and this release carry the same file.

## [0.2.1] - 2026-12-29

### Fixed

- **Write cap per batch.** A large import failed with *Batch '…' exceeded the
  per-batch write cap (500)*: the whole import ran in one `ctx.data.batch(...)`
  and Turbo EA counts every card, parent link, tag, stakeholder and relation
  write against `EXTENSION_MAX_WRITES_PER_BATCH` (500 by default). The import
  now closes the batch when the cap is hit and continues in the next one
  (`… (2)`, `… (3)`, …); the refused write is retried in the new batch, so no
  write is lost and nothing is written twice. The report lists every batch
  label (`batch_labels`), each rollbackable on its own in Admin → Audit log.
  Tested with a simulated cap of 3 writes per batch.

## [0.2.0] - 2026-12-29

All remarks from `BACKLOG.md` (B-01 – B-15, U-01) in one release.

### Added

- **U-01 / B-09 — relation and card type choice.** An ArchiMate® element type
  that maps to more than one subtype of ONE card type now resolves itself when
  the subtype key matches the element type (`ValueStream` → `BusinessContext` /
  `valueStream`), else when a single subtype is a suffix of the element type
  (`TechnologyService` → `ITComponent` / `service`). Genuinely ambiguous card
  types (`BusinessActor` → Organization / Provider, `Grouping` → Platform /
  TechCategory) stay a conflict.
- **B-09** — a relationship with several candidate relation types (e.g.
  BusinessProcess → BusinessProcess `Triggering`: `relProcessSuccessor` or
  `relProcessCalls`) now shows a dropdown in the preview instead of being a dead
  conflict; the chosen type is used in preview and apply.
- **B-03** — `tea-status` is imported: *archived* cards are archived and an
  archived card that is active in the file is restored (`archive_card` /
  `restore_card`).
- **B-04** — `tea-tag` is imported (by name through the tag index;
  `set_card_tags`); unknown tag names are a warning and are not set.
- **B-05** — `tea-stakeholder` (`email=role`) is imported: users are resolved by
  e-mail, roles are assigned and removed (`assign_stakeholder` /
  `remove_stakeholder`); unknown addresses are a warning.
- **B-06** — `tea-rel-lifecycle-<phase>` is imported: relation lifecycle dates
  are compared and written through the relation's `lifecycle`.
- **B-07** — `tea-parent-label` is imported.
- **B-08** — checking a relationship in the preview also checks the element rows
  it points at, so its endpoints are there when it is applied.
- **B-13** — the page calls `GET /import/status` on mount and warns when the
  backend side has not started.
- **B-14** — the other community languages are added: 12 bundles
  (en, nl, sv, de, fr, es, it, pt, zh, ru, da, ar).
- A standalone test harness in `tests/run_tests.py` (stubbed SDK, the metamodel
  dumps and the four saved exports): parsing, the mapping choice, the
  ValueStream file, the round-trip of all four exports, absent-value meaning,
  status/tags/stakeholders, the relation choice, sibling conflicts, apply
  (create/update/tags/status), the archive path and a full import into an empty
  repository.

### Fixed

- **B-01** — a plain export (without *Export card fields as properties*) has no
  `tea-alias` / `tea-status`; the preview no longer proposes to clear them. Only
  a properties export carries every value, so only there does an absent one mean
  "empty in Turbo EA".
- **B-02** — a file without `<documentation>` no longer clears the description
  in a plain export or another tool's file; an empty `<documentation>` and an
  absent one in a properties export still do.
- **B-11** — the filter chip is separate for the *Elements* and *Relationships*
  tabs.
- **B-12** — *Select all* only checks *new* and *changed* rows, and the
  "Apply selected (n)" count matches what will actually be written.
- **B-15** — relation attributes that the file does not carry are left alone on
  update (only the file's keys are compared), the same as card attributes;
  documented in the developer notes.

### Notes

- The manifest gains the grants `core.users.read` (e-mail → user for
  stakeholders) and `core.stakeholders.write` (assign/remove a stakeholder
  role). Without them, respectively, stakeholders are not compared and the
  preview still works.
- Tag and stakeholder comparison also needs the tags/stakeholders to exist in
  the repository; unmatched names/addresses are warnings on the row.

## [0.1.3] - 2026-12-28

### Fixed

- Location and Grouping (a `BusinessActor` with the `region` subtype, a
  `Platform` or `TechCategory`) no longer show as changed in a round-trip. The
  export skips the `hier-` link for those (Grouping is not a structural
  relation in ArchiMate; BusinessActor -> Location is not in the matrix) and a
  plain export carries no `tea-parent`. The file therefore says nothing about
  their parent, and the import read that as "the parent is empty" and proposed
  `parent_id: "<id>" -> ""`.
- The parent is now only touched when the file says something about it: a
  `tea-parent` property, a `hier-` link, or the `tea-card-type` of a
  properties export (where a missing `tea-parent` means "no parent"). Without
  any of those the existing parent stays as it is.

## [0.1.2] - 2026-12-28

### Fixed

- A child whose parent is created in the same import now gets the parent's NEW
  card id instead of the id the parent had in the export file. The `tea-parent`
  property and the `hier-` links carry the old id, which no longer exists after
  the parent is created under a fresh Turbo EA id — every child reported "Ouder-kaart
  is niet aangemaakt" and stayed at the root.
- A full import into an empty repository is now tested: 69 cards + 47 relations,
  all 13 parent links point at a newly created card.

## [0.1.1] - 2026-12-28

### Fixed

- A child whose parent is a conflict or failed card is no longer written with a
  dangling `parent_id` (foreign-key error). The preview shows a warning on the
  child ("parent is a conflict, stays at the highest level") and the apply step
  only sets a parent that really exists (already there or created in this run).
- A new element whose card type and name already exist at the same level
  (Turbo EA refuses a duplicate sibling: "A card of type … named … already
  exists at this level") is a conflict in the preview instead of a failed
  create. The note names the existing card.
- A duplicate new card within the file itself is a conflict (the second row).
- Row errors are shown as a short message (the server's detail prose) instead
  of the full SQL/foreign-key trace.
- When reading the file a `tea-parent` or `hier-` link to a card that does not
  exist in the repository is a warning; the card is created at the root.

## [0.1.0] - 2026-12-28

### Added

- First version: a page **ArchiMate® Import** under the Admin menu.
- Upload an ArchiMate® Exchange File Format (XML) file, check its element and
  relationship types against the ArchiMate® mapping in the metamodel, and see a
  preview with *new*, *changed*, *unchanged* and *conflict* rows.
- Per-row selection and apply; the import writes through the extension data
  bridge in one audited batch (rollback in Admin → Audit log).
- Round-trip with the ArchiMate® Export extension (0.7.0+): card id, card type,
  subtype, fields, lifecycle dates, parent and relation type are read from the
  `tea-*` properties; hierarchy links (`hier-`) become the card's parent.
- Metamodel check tab: the ArchiMate® types in the file against the metamodel.
- XML is parsed with DTD and entity declarations refused.
