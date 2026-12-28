# Changelog

All notable changes to this extension are documented here, newest first, in
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) format.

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
