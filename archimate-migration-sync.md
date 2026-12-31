# ArchiMate® exports, round-trips and imports

**Applies to:** ArchiMate® Export 0.9.2 and ArchiMate® Import 0.9.2 on a Turbo EA instance.
**Backlog:** closed since 0.9.0 — every item of both backlogs (export E-01..E-10,
E-V2-01; import R-01..R-12 and V-01..V-06) is done in 0.9.0; 0.9.1 is a follow-up
on the same features. There are no open items, so this manual describes no known
gaps; the ids below are kept as references and all point at a **done** row.
**Metamodel:** Turbo EA's default (standard) metamodel: 13 card types, 46 relation
types. Appendices A–D describe that default; a customised instance may differ —
the import always uses the metamodel of the instance you import into (see § 6).
**File format:** ArchiMate® Model Exchange File Format 3.x (XML, namespace
`http://www.opengroup.org/xsd/archimate/3.0/`).

This document is shared by the export and the import extension and lives in both
repositories under the same name; edit it in one place and copy it to the other.
Where a paragraph refers to the item that introduced or changed a feature, the
item's id is given (all are **done**; see the backlogs):

- **E-xx** — the backlog of the export extension:
  [`local-archimate-export/BACKLOG.md`](https://github.com/jgelauff/turbo-ea-archimate-export/blob/main/BACKLOG.md);
- **R-xx** — the backlog of the import extension:
  [`local-archimate-import/BACKLOG.md`](https://github.com/jgelauff/turbo-ea-archimate-import/blob/main/BACKLOG.md);
- **V-xx** — the views items of the import backlog;
- **E-V2-xx** — the *Version 2 — future ideas* section of the export backlog.

The two absolute links are the same in both copies of this document, so a
reference never points at the wrong backlog; the relative [`BACKLOG.md`](BACKLOG.md)
next to this file is the backlog of the repository the copy is in (export or
import), and the GitHub links above always reach both. When an item is added or
changes behaviour, update this document in the same commit as the backlog item;
when an item is done, note the version it was fixed in.

---

## 1. Overview

There are three ways to use the two extensions. They share the same file format
but differ in what the import does with it.

| Goal | Route | What the import does |
|---|---|---|
| **Export** — view the Turbo EA model in an ArchiMate® tool | Export → `*.xml` → Archi / BiZZdesign / … | (nothing) |
| **Round-trip** — export, edit in an external tool, import back | Export with *Export card fields as properties* → edit → Import | Updates existing cards and relations by id; creates new ones |
| **External model** — an ArchiMate® model that did not come from Turbo EA | Archi / other tool → `*.xml` → Import | New cards and relations, mapped through the ArchiMate® mapping of the metamodel |

The import **never deletes** and **never changes the metamodel**. Every import
lands in one or more audit batches (`ArchiMate® import <model name>`, split into
`… (2)`, `(3)`, … above 500 write operations) that can be rolled back in one go
in **Admin → Audit log**.

---

## 2. Exporting from Turbo EA

**Admin → ArchiMate® Export.** A **Model name** field, six checkboxes (all off by
default), an optional selection export and an optional metadata block; then
**Download XML**. **Save settings** stores the model name, the metadata values and
the checkboxes as defaults for the next visit.

| Option | What it does |
|---|---|
| Include archived cards | Archived cards are exported too. |
| Export diagrams as views | Each diagram becomes a `<view>` (one per page). |
| Only diagrams in ArchiMate® notation | Limits the views to diagrams with notation `archimate`. |
| Create ArchiMate® elements for shapes without a card link | Loose ArchiMate® stencils on a canvas become real elements (id `shape-…`); they do not exist in Turbo EA. |
| **Export card fields as properties** | Needed for a round-trip: all `tea-*` properties are written. |
| Export card hierarchy as aggregation relationships | Parent–child becomes an `Aggregation` (for an Initiative: `Composition`) with id `hier-<parent>-<child>`. |

The report after the download counts elements, relations, skipped cards (card
types without an ArchiMate® element), relations written as **Association** (the
ArchiMate® matrix does not allow the original relation type between those two
element types), views and hierarchy links.

### What is in the file

- **Elements** — identifier `id-<card-uuid>`, `xsi:type` = ArchiMate® element type
  of the card type (or subtype), `<name>`, optionally `<documentation>`
  (= description), and `<properties>`.
- **Relationships** — identifier `rel-<relation-uuid>`, `xsi:type` = ArchiMate®
  relationship type, `source`/`target` in ArchiMate® direction, `<name>`
  (= the relation's description), and `<properties>`.
- **Hierarchy** — `hier-<parent-uuid>-<child-uuid>` with `xsi:type="Aggregation"`
  (or `Composition`), only with the hierarchy option.
- **Views** — only with the diagrams option.
- **`<propertyDefinitions>`** — one definition per property used. Since 0.9.0 the
  definition carries its **key** as a bracketed token in `<name>`
  (`Turbo EA card type [tea-card-type]`), the readable label in `<documentation>`,
  and a local numbered `identifier` (`propid-1`, `propid-2`, …) — the same form
  Archi itself writes. A `<property propertyDefinitionRef="propid-3">` is tied to
  its definition that way. (Before 0.9.0 the key itself was the `identifier`.)

### Properties of an element (only with *Export card fields as properties*)

| Property (key in the definition name) | Content | Domain |
|---|---|---|
| `prop-turboea-card` | Link to the card: `<base>/cards/<uuid>` (always present, also without the option) | URL |
| `tea-card-type` | Card type key | Card type from the metamodel, e.g. `Application` |
| `tea-subtype` | Subtype key | Subtype of that card type, e.g. `businessApplication` |
| `tea-status` | `ACTIVE` or `ARCHIVED` | see column |
| `tea-alias` | Alias | free text |
| `tea-parent` | Card uuid of the parent | existing card or an element in the same file |
| `tea-parent-label` | Label on the link to the parent | free text |
| `tea-lifecycle-plan`, `-phaseIn`, `-active`, `-phaseOut`, `-endOfLife` | Lifecycle date | `YYYY-MM-DD` |
| `tea-attr-<field key>` | Card field | see § 5 and appendix B |
| `tea-tag` | Tag name (one `<value>` per tag) | existing tag name |
| `tea-stakeholder` | `<e-mail>=<role>` (one `<value>` per assignment) | existing user; role free text (validated by Turbo EA, see R-08) |

Derived fields (`hierarchyLevel`, `capabilityLevel`) are **not** exported; Turbo EA
recomputes them from the parent relation.

Not exported: `Card.reference` (the human-readable code such as `APP-00001`) —
see E-08.

### Properties of a relationship

| Property (key in the definition name) | Content | Domain |
|---|---|---|
| `tea-relation-type` | Relation type key, e.g. `relAppToBizCtx` | relation type from the metamodel |
| `tea-rel-attr-<field key>` | Own field of the relation type | see appendix C |
| `tea-rel-lifecycle-<phase>` | Lifecycle date of the relation | `YYYY-MM-DD` |

The model itself carries `tea-export-version` (the version of the export
extension).

### Model name, model metadata and language (0.9.0, E-06/E-07/E-09)

- **Model name** — the first field of the export page, a block of its own above
  the options; saved with the other settings (`GET/POST …/export/settings`). It
  becomes `<name>` of the model and the download name
  (`<slug>-<yyyy-mm-dd>.xml`). Empty → *Turbo EA repository*.
- **Model metadata** — the checkbox *Include model metadata* writes a
  `<metadata>` block under `<model>` (`<schema>`, `<schemaversion>1.1</schemaversion>`
  and the metadata elements in the `http://purl.org/dc/elements/1.1/` namespace).
  Derived: `title` (model name), `creator`, `contributor` (extension + version),
  `date` (UTC ISO 8601), `identifier`, `source` (Turbo EA origin), `language`,
  `type`, `format`. The fields are shown on the page when the checkbox is on and
  saved as settings: `subject`, `description`, `publisher`, `coverage`,
  `relation`, `rights`. Empty values are left out.
- **`xml:lang`** — the language of the instance/user (the UI language) goes on
  every `<name>`, `<documentation>` and `<value>`, and as `<dc:language>`.
- **Saved settings (0.9.1)** — *Save settings* stores the model name, the
  metadata values **and every checkbox** (archived, diagrams as views, only
  ArchiMate notation, loose ArchiMate shapes, card fields as properties,
  hierarchy, metadata) plus the selection export's diagram and hop count. They
  come back as defaults when the page opens; the export always sends what is on
  screen, so a saved setting never changes an export behind your back.
- **Selection export (0.9.0, E-V2-01)** — the checkbox *Export a selection (a
  diagram instead of everything)* exports only the cards of the chosen diagram,
  optionally plus the cards reachable via a relation up to *Extra hops via
  relations* (0 = only the diagram's cards; 1 = also the cards one step away,
  and so on). Relations are kept only when both ends are in the selection, so
  the closure stays intact. The report shows the scope: how many cards and
  relations were selected and how many were left out. With *Export diagrams as
  views* on, the views of the selected diagram come along. The file is a normal
  properties export: importing it updates only the cards in it and never
  touches the rest.

---

## 3. Round-trip: export, edit, import back

1. **Admin → ArchiMate® Export**: tick *Export card fields as properties* (and
   optionally *Export card hierarchy as aggregation relationships*), download the
   XML file.
2. Edit the file in an external tool or in a text editor (see § 5 for what is safe
   to change).
3. **Admin → ArchiMate® Import**: choose the file, click **Check against the
   metamodel**.
4. Walk the **Elements** and **Relationships** tabs:

| Action | Meaning |
|---|---|
| **new** | No card/relation with this id: will be created. |
| **changed** | Exists and something differs; the changes are shown as `old → new`. |
| **unchanged** | Exists and nothing differs. Not selectable. |
| **conflict** | Cannot be imported; the note says why. Not selectable. |

5. Select (filter chips, *New only*, *Changed only*, *Select all*, *Select none*)
   and click **Apply selected**.

Write operations run in three passes: cards first (name, description, subtype,
fields, lifecycle), then parent links, then relations. A new card gets a new uuid;
references to the old id in the same file (children, relations) are rewritten to
it.

### What the import reads from the file

| In the file | Effect |
|---|---|
| element id `id-<uuid>` or `prop-turboea-card` with a uuid | Existing card with that id → update instead of create |
| `tea-card-type`, `tea-subtype` | Card type and subtype (wins over the ArchiMate® mapping) |
| `<name>` | Card name |
| `<documentation>` | Description |
| `tea-status` | `ARCHIVED` archives, `ACTIVE` restores an archived card |
| `tea-alias` | Alias |
| `tea-parent` or a `hier-` relation | Parent card (`parent_id`) |
| `tea-parent-label` | Label on the parent link |
| `tea-lifecycle-<phase>` | Lifecycle dates |
| `tea-attr-<key>` | Card fields, typed according to the metamodel |
| `tea-tag` | Tags (by name, case-insensitive) |
| `tea-stakeholder` | Stakeholders (by e-mail address) |
| relation id `rel-<uuid>` | Existing relation with that id → update |
| `tea-relation-type` | Relation type key, when present and the endpoints fit (wins over `xsi:type`, R-03) |
| `xsi:type` + card types of source and target | Relation type (via `archimate_relationship` and `archimate_inverse`) when `tea-relation-type` is absent |
| `<name>` of the relation | Description of the relation |
| `tea-rel-attr-<key>`, `tea-rel-lifecycle-<phase>` | Fields and lifecycle of the relation |

**Views are imported since 0.9.0 (V-01–V-06):** `<views>` is read and turned
into Turbo EA diagrams (see § 4). The `type` of the `propertyDefinitions` is
still not used.
`tea-export-version` *is* read since 0.9.0: the page shows the export version
and warns when the file comes from a newer export than the import understands
(R-10). `tea-relation-type` **is** used since 0.9.0 (R-03): an `Association`
that the export wrote as a fallback keeps its real relation type on import.

**Unknown properties are kept (R-02, R-02b).** A property that is not one of
the `tea-*` keys of the export — a field from another tool, a property the
other tool added, or a `tea-attr-<key>` for a field this metamodel does not
have — is stored on the card as an attribute with key `ext-<normalised name>`
(and for a `tea-attr-<key>` the key itself). The preview lists the keys per
card type with an example card (R-06); adding a field with exactly that key in
Admin → Metamodel makes the value visible on the card.

**Property keys are resolved since 0.9.0 (R-01).** A `<property>` is matched to
its key via the `propertyDefinitionRef` → definition `identifier` → `<name>`:
the identifier itself when it is a `tea-…` key (a file from 0.6.0–0.8.3), and
otherwise the bracketed key token in the definition's name
(`Turbo EA card type [tea-card-type]` → `tea-card-type`) — that is the form a
re-export by another tool leaves intact. A file with definitions but no
recognised key shows a notice on the page naming those definitions (R-04).

### Absent does not always mean "empty"

Only a **properties export** (an element with `tea-card-type`) carries all values.
There, a missing `tea-alias`, `tea-status`, `tea-tag`, `tea-stakeholder`,
`tea-parent` or `<documentation>` means "empty in Turbo EA" and is cleared. In a
**plain export or a file from another tool** what is missing means "the file does
not say": the existing value stays. An empty element
`<documentation></documentation>` always clears the description.

Not cleared: **card fields** (`tea-attr-*`) you remove from the file, and removing
*all* tags or *all* stakeholders (the property is then absent and the existing set
stays). To empty a field: do it in Turbo EA. To clear all tags or stakeholders:
leave one empty value (`<property propertyDefinitionRef="tea-tag"><value></value></property>`).

### Note on a round-trip through Archi

Archi rewrites all property definitions on export to its own identifiers
(`propid-1`, `propid-2`, …) and writes back the `<name>` of the definition it
read. That is why, since 0.9.0 (export E-01, import R-01), the **key lives in the
`<name>`** of the definition as a bracketed token — `Turbo EA card type
[tea-card-type]` — and the `identifier` is a local `propid-N`. A file that Archi
re-exports therefore still carries the keys, and the import resolves them from
the definition name:

- the element ids (`id-<uuid>`, `rel-<uuid>`) and names are kept — existing cards
  are found as "unchanged" or "changed";
- the `tea-*` properties are recognised by the key token in the definition name,
  so field, status, alias, tag, stakeholder, lifecycle, parent and relation-type
  changes survive the trip;
- a **file from 0.6.0–0.8.3 that Archi re-exported** has only the readable label
  in `<name>` (no token) — its properties are not recognised. The page names the
  definitions it saw and asks to export again with 0.9.0 (R-04).

Properties the other tool added, or that Turbo EA does not know, are kept as an
`ext-…` attribute (R-02) and listed in the preview (R-06).

The views take part in the round-trip too: the preview's *Views* tab shows them
and *Apply* recreates the diagrams (V-01–V-06, § 4).

---

## 4. Importing an external ArchiMate® model

A file from Archi, BiZZdesign or another tool has no `id-<uuid>` and no `tea-*`
properties. The import then uses the **ArchiMate® mapping of your metamodel**.

### Elements

- `xsi:type` (e.g. `ApplicationComponent`) → card type via `archimate_element` of
  the card type or of a subtype.
- Exactly one card type without subtype → that card type.
- Only subtypes of one card type → the subtype whose key (camel case) equals the
  element type (`ValueStream` → `BusinessContext / valueStream`), otherwise the
  one subtype whose key is a suffix of the element type (`TechnologyService` →
  `ITComponent / service`).
- Otherwise → **conflict**. In the Turbo EA default metamodel that is
  `BusinessActor` (Organization or Provider) and `Grouping` (Platform or
  TechCategory); an element type the default metamodel does not map at all (for
  example `CourseOfAction`, `Outcome`, `BusinessObject`) is a conflict too. The
  preview shows a *choose card type* dropdown for the candidates, the same way
  it offers relation types (R-09).
- An element without a card type gets no relations either: relations around it
  become conflicts.
- A **new** element with the same name as an existing card of the same type at the
  same level is a conflict (Turbo EA refuses duplicate names at one level). Put it
  under another parent or rename it.
- **Archived** cards are found too (R-07), and so are relations outside their
  lifecycle window: an exported `ARCHIVED` card is matched and shown as a
  status change.
- All new cards get a new uuid; the import remembers which identifier belongs to
  it, so relations and parent links in the same file match.

### Relations

- The relation type follows from `xsi:type` + the card types of source and target:
  a relation type with the same `archimate_relationship` whose
  `source_type_key`/`target_type_key` match. With `archimate_inverse` the
  ArchiMate® direction is opposite to the Turbo EA direction.
- If **several** relation types match (e.g. `Triggering` between two
  BusinessProcesses: `relProcessSuccessor` or `relProcessCalls`), the preview shows
  a *choose relation type* dropdown; the value applies to preview and apply.
- If **no** relation type matches → conflict with the note *No Turbo EA relation
  type for … between … and …*. For example an `Influence` from an Application to
  an Outcome, or a relation whose stored direction does not fit the relation type.
  When the file carries `tea-relation-type` (a properties export, R-03) that key
  is used instead, provided the endpoints fit.
- Relations with an unknown endpoint or a conflict endpoint are conflicts.

### Identifiers

- An element without `id-<uuid>` and without `prop-turboea-card` is always **new**
  — even when a card with that name exists in Turbo EA. Name+type matching is not
  done; the duplicate-name check above only catches equal names at the same level.
- A relation without `rel-<uuid>` is new and written via `upsert_relation`.

### What the import does not do

- No deletions: cards and relations not in the file stay.
- No change to the metamodel.
- No rollback of diagrams from the audit log: a diagram is written through
  Turbo EA's own `POST /api/v1/diagrams`, not through the extension's audit
  batch. The import's own log (see below) is what removes them.
- Select values and stakeholder roles are checked against the metamodel in the
  preview since 0.9.0 (R-08): an unknown option key or role makes the row a
  conflict with the valid values in the note.

### Views (0.9.0, V-01–V-06)

An exchange file that carries `<views><diagrams><view>` (our own export since
0.5.0, or another tool's file) also recreates the diagrams in Turbo EA, linked
to the cards and relations.

- **Preview tab *Views*** shows per view the name, the nodes (cards found /
  boxes), the connections (relations / loose lines) and a note. A node whose
  `elementRef` does not resolve to a card of the file or the repository
  becomes a plain labelled box (never a dangling `cardId`). Since 0.9.2 a
  box gets the element's name as its label when the node itself has no
  text.
- **Files from another tool** carry no `id-<uuid>` identifiers, so a node's
  `elementRef` only names an element of that file. When that element is not
  created in this apply (an earlier import of the same file made the card, or
  the element is a conflict) the node is matched to the card by exact name
  and card type (0.9.2); without such a card it stays a labelled box.
- **Apply** builds the DrawIO XML per checked view (cards → `<object cardId
  cardType>`, relations → `<object relationType>`, containers → plain vertex)
  and writes it as a Turbo EA diagram with `POST /api/v1/diagrams`; the user
  needs `diagrams.manage`. One view that fails does not fail the import.
- Pages from Archi that embed a compressed DrawIO page instead of exchange
  nodes are decoded (base64 → inflate → URL-decode); a page that cannot be
  decoded is skipped with a note, not an error. An empty view is not a view.
- **Import log** (`ext_local_jgelauff__archimate_import_runs`): the page shows
  the last runs (when, who, model, counts) and the **diagrams created by that
  run**, with a button to delete them again. Deleting gives feedback (busy
  state and a result message) and takes the removed diagrams out of the run's
  list, so a run whose diagrams are all gone shows "—" (0.9.2). The cards and
  relations of the import are rolled back in **Admin → Audit log** (the
  extension's batch), not from this log; the log has a link to *Admin → Settings
  → Audit log* for that.

---

## 5. What you can edit in an external tool, and the domain values

In a **properties export** you can change the following in an external tool or in
the XML text. Leave the identifier (`id-<uuid>`, `rel-<uuid>`) and the
`propertyDefinitionRef` values alone: renumbering the definitions is fine (the
import resolves the key from the definition name, see § 3), but a `<property>`
must keep pointing at its own definition.

### 5.1 Element level (standard ArchiMate® fields)

| Field | Editable? | Note |
|---|---|---|
| `identifier` | no | `id-<uuid>` decides which card is updated. Changing it makes a new card. |
| `xsi:type` | with care | Decides the card type when `tea-card-type` is absent. With `tea-card-type` the property wins. |
| `<name>` | yes | Becomes the card name. Empty is not allowed on a new card. |
| `<documentation>` | yes | Becomes the description. Omitting it clears the description in a properties export. |
| `<properties>` / `<property>` | yes, see 5.2 | Order: `<properties>` comes after `<name>` and `<documentation>`. |

### 5.2 Properties of an element

| Property | Editable | Value / domain | When absent (properties export) |
|---|---|---|---|
| `tea-card-type` | yes | Card type key from the metamodel: `Objective`, `Platform`, `Initiative`, `Organization`, `BusinessCapability`, `BusinessContext`, `BusinessProcess`, `Application`, `Interface`, `DataObject`, `ITComponent`, `TechCategory`, `Provider` | Falls back to the ArchiMate® mapping of `xsi:type` |
| `tea-subtype` | yes | Subtype key of that card type (appendix A and B) | No subtype |
| `tea-status` | yes | Only `ACTIVE` or `ARCHIVED` (upper case; any other value is ignored) | Active |
| `tea-alias` | yes | Free text | Empty |
| `tea-parent` | yes | Uuid of the parent card (existing, or an element in the same file with `id-<uuid>`) | No parent (card at top level) |
| `tea-parent-label` | yes | Free text | Empty |
| `tea-lifecycle-plan` etc. | yes | `YYYY-MM-DD`; phases `plan`, `phaseIn`, `active`, `phaseOut`, `endOfLife` | No date |
| `tea-attr-<field key>` | yes | See § 5.4 and appendix B | No change (not cleared) |
| `tea-tag` | yes | Tag name as in Turbo EA (case-insensitive); unknown names → warning, not set | Tags unchanged |
| `tea-stakeholder` | yes | `<e-mail>=<role>`, e.g. `alice@example.org=responsible`; e-mail must belong to an existing user (inactive too); the role must be one the card type defines (checked in the preview since 0.9.0, R-08) | Stakeholders unchanged |
| `prop-turboea-card` | no | Used when `id-<uuid>` is absent | — |

### 5.3 Properties of a relation

| Property | Editable | Value / domain |
|---|---|---|
| `identifier` | no | `rel-<uuid>` → update the existing relation |
| `xsi:type` | yes | ArchiMate® relationship type; determines the Turbo EA relation type (appendix D) |
| `source`, `target` | yes | Element identifiers, in ArchiMate® direction |
| `<name>` | yes | Description of the relation |
| `tea-rel-attr-<field key>` | yes | See appendix C |
| `tea-rel-lifecycle-<phase>` | yes | `YYYY-MM-DD`, same phases as cards |
| `tea-relation-type` | yes | The Turbo EA relation type key; wins over `xsi:type` when the endpoints fit (R-03) |

### 5.4 Types and domain values of card fields

The import types a `tea-attr-<key>` by the field type in the metamodel:

| Field type | Notation in the XML file | Note |
|---|---|---|
| `text`, `url` | free text | |
| `single_select` | the **option key** (e.g. `high`, `cloudSaaS`) | Checked in the preview since 0.9.0 (R-08): an unknown key makes the row a conflict; use the exact key from appendix B |
| `multiple_select` | several `<value>` elements in one `<property>` | |
| `number`, `percentage` | number with a dot as decimal separator, e.g. `12` or `4.5` | `percentage` without a `%` sign |
| `cost` | number with a dot as decimal separator, no currency symbol | |
| `boolean` | `true` or `false` | `yes` and `1` also count as `true`; **any other value becomes `false`** |
| `date` | `YYYY-MM-DD` | |

A value outside the domain is not stopped by the preview; the error (or its
effect) only shows in the result per row after apply.

**Lifecycle** is not a card field but its own set: `tea-lifecycle-plan`,
`tea-lifecycle-phaseIn`, `tea-lifecycle-active`, `tea-lifecycle-phaseOut`,
`tea-lifecycle-endOfLife`.

---

## 6. Points of attention and limitations (summary)

- **Relation type on import**: `tea-relation-type` wins when present and the
  endpoints fit (R-03); otherwise it comes from `xsi:type` + card types. A
  relation the export wrote as `Association` (because the ArchiMate® matrix
  does not allow the original type between those element types) is recognised by
  its `tea-relation-type` on import since 0.9.0.
- **Archi rewrites `propertyDefinitionRef`** to `propid-N`; the key is then read
  from the `<name>` of the definition (since 0.9.0, see § 3, R-01/E-01). A file
  from 0.6.0–0.8.3 that Archi re-exported has only the label in `<name>` and is
  not recognised; the page says so (R-04).
- **Unknown properties** are kept on the card as an `ext-…` attribute (R-02) and
  listed in the preview (R-06).
- **Not cleared**: card fields you remove, and clearing all tags or all
  stakeholders.
- **Select values** and stakeholder roles are checked in the preview since
  0.9.0 (R-08); write the option key exactly.
- **Booleans**: anything not `true`, `yes` or `1` (case-insensitive) becomes
  `false`.
- **Status** is case-sensitive: `ACTIVE` or `ARCHIVED`.
- **The pages link to this manual** (a short *manual* link on both pages).
- **No deletions** and no change to the metamodel. Views are imported as diagrams
  since 0.9.0 (see above).
- **Order in the XML file** (XSD): inside `<model>`: `name`, `documentation`,
  `properties`, `metadata`, `elements`, `relationships`, `organizations`,
  `propertyDefinitions`, `views`. With metadata on, the DC schema is added to
  `xsi:schemaLocation` (the metadata wildcard in the XSD is strict). Inside an element: `name`, `documentation`,
  `properties`. Inside `<diagrams>` at least one `<view>` must be present.
- **Permissions**: the import requires `ext.local-jgelauff--archimate-import.import`;
  the export `ext.local-jgelauff--archimate-export.export`. An import over 500
  write operations is split over several audit batches.
- The card fields and domain values in appendix B come from the Turbo EA default
  (standard) metamodel: 13 card types, 46 relation types. A customised instance
  may differ; the import always uses the metamodel of the instance you import
  into.

### Example of an element with properties

```xml
<element identifier="id-3f2a9c1e-5b7d-4e0a-9a1c-2b6d8e4f0a11" xsi:type="ApplicationComponent">
  <name>Open Inwoner Portaal</name>
  <documentation>Portaal voor inwoners.</documentation>
  <properties>
    <property propertyDefinitionRef="propid-2"><value>https://ea.example/cards/3f2a9c1e-5b7d-4e0a-9a1c-2b6d8e4f0a11</value></property>
    <property propertyDefinitionRef="propid-3"><value>Application</value></property>
    <property propertyDefinitionRef="propid-4"><value>businessApplication</value></property>
    <property propertyDefinitionRef="propid-5"><value>ACTIVE</value></property>
    <property propertyDefinitionRef="propid-6"><value>cloudSaaS</value></property>
    <property propertyDefinitionRef="propid-7"><value>false</value></property>
    <property propertyDefinitionRef="propid-8"><value>businessCritical</value></property>
    <property propertyDefinitionRef="propid-9"><value>Kern</value><value>Legacy</value></property>
    <property propertyDefinitionRef="propid-10"><value>alice@example.org=owner</value></property>
  </properties>
</element>
```

and the matching definitions (the keys are the bracketed tokens in `<name>`):

```xml
<propertyDefinitions>
  <propertyDefinition identifier="propid-2" type="string">
    <name>Turbo EA card [prop-turboea-card]</name>
    <documentation>Turbo EA card</documentation>
  </propertyDefinition>
  <propertyDefinition identifier="propid-3" type="string">
    <name>Turbo EA card type [tea-card-type]</name>
    <documentation>Turbo EA card type</documentation>
  </propertyDefinition>
  ...
</propertyDefinitions>
```

---

## 7. Using the extensions through the API

Both extensions are ordinary Turbo EA backend extensions: their routes are mounted
under the extension's own key and use the same login and permissions as the rest
of Turbo EA, so everything the two pages do can also be done with a script or a
CI job.

### What is exposed

| What | Where |
|---|---|
| Export | `POST /api/v1/ext/local-jgelauff--archimate-export/export/archimate` |
| Export status | `GET /api/v1/ext/local-jgelauff--archimate-export/export/archimate/status` — `{"started", "key"}`: whether the export backend has started |
| Export settings | `GET /api/v1/ext/local-jgelauff--archimate-export/export/settings` — `{"model_name", "metadata", "options"}`; `POST` the same shape to save (0.9.1; every checkbox in `options`, a bool is stored as `"1"`/`"0"`) |
| Import preview | `POST /api/v1/ext/local-jgelauff--archimate-import/import/preview` |
| Import apply | `POST /api/v1/ext/local-jgelauff--archimate-import/import/apply` |
| Import status | `GET /api/v1/ext/local-jgelauff--archimate-import/import/status` — `{"started", "key"}`: whether the extension backend has started |
| Import runs | `GET /api/v1/ext/local-jgelauff--archimate-import/import/runs` — the last import runs with the diagrams they created |
| Import run views | `POST /api/v1/ext/local-jgelauff--archimate-import/import/runs/{run_id}/views` — record `{diagram_id, view_name}` after the page created a diagram |
| Installed extensions | `GET /api/v1/admin/extensions` — key, version, `status` (`installed`), `enabled`, `capabilities`, `publisher_trusted`, `entitlement`, `last_error` |
| Extension files | `/api/v1/ext-assets/<key>/<version>/…` (logo and other static assets) |

The pages in the UI (the Admin menu item with its checkboxes and preview tabs)
are frontend contributions, not API calls: the page calls the same
`/api/v1/ext/...` routes with the signed-in user's token. Turbo EA's own REST API
(`/api/v1/cards`, `/api/v1/metamodel/types`, `/api/v1/metamodel/relation-types`,
`/api/v1/diagrams`, …) is what the pages use to feed those routes.

### Authentication and permissions

1. `POST /api/v1/auth/login` with `{"email": …, "password": …}` returns
   `{"access_token": …, "token_type": "bearer"}`.
2. Send the token as `Authorization: Bearer <token>`.
3. The export needs the permission `ext.local-jgelauff--archimate-export.export`;
   the import `ext.local-jgelauff--archimate-import.import`. Without a token or
   without the permission the route answers 401/403.
4. Writes go through the extension data bridge (`ctx.data`), so they pass Turbo
   EA's validation and land in the audit log as `ArchiMate® import <model name>`
   (rollback in **Admin → Audit log**), exactly like an import from the page.

### What the requests carry

The export and import routes take the metamodel answers from the page along, so
a script must send the same context:

| Field | Request | Content |
|---|---|---|
| `card_types` | export, preview, apply | the list of card types with their ArchiMate® mapping and `fields_schema` — `GET /api/v1/metamodel/types` |
| `relation_types` | export, preview, apply | the list of relation types with `archimate_relationship` / `archimate_inverse` — `GET /api/v1/metamodel/relation-types` |
| `export_properties`, `export_hierarchy`, `include_diagrams`, `include_archived`, `diagrams_archimate_only`, `diagrams_loose_archimate`, `card_link_property` | export | the checkboxes of the page (all off by default) |
| `diagrams` | export | diagram payloads `{id, name, data}` where `data` is the object of `GET /api/v1/diagrams/{id}` (`{xml, notation}`), only for *Export diagrams as views* |
| `base_url`, `name` | export | the Turbo EA origin for the card link and the model name |
| `xml` | preview, apply | the exchange file as text |
| `relation_choices` | preview, apply | `{relationship identifier: relation type key}`, for the *choose relation type* dropdown (R-03/B-09) |
| `element_ids`, `relationship_ids` | apply | which rows to write |
| `view_ids` | apply | which views to turn into drawing payloads (the answer carries `views`: name, DrawIO `data`, `card_ids`, counts) |
| `scope_card_ids`, `scope_hops` | export | the selection export (E-V2-01): the start set of card ids and how many relation hops to add (0 = only those cards); empty = the whole repository |
| `lang`, `include_metadata`, `metadata` | export | `xml:lang` / `dc:language` and the optional `<metadata>` block (`subject`, `description`, `publisher`, `coverage`, `relation`, `rights`) |

The export answers with `{"filename", "xml", "report"}`; the report is the same
counts the page shows (elements, relationships, skipped cards, unmapped types,
invalid relationships, property definitions, hierarchy, views). Preview answers
with `{"sha256", "model_name", "elements", "relationships", "summary", "mapping",
"views"}`; apply with `{"created", "updated", "skipped", "conflicts", "errors",
"batch_label", "batch_labels", "run_id", "views"}` (the audit batch label(s), the
run id of the import log, the DrawIO payloads for the checked views and, per
failed row, identifier, name and error).

A request without the metamodel lists is accepted but exports nothing: every card
type and relation type then counts as unmapped (all 442 cards in
`skipped_cards`). An XML that is not an exchange file answers 400 with
*Not an ArchiMate® exchange file: the root element is not `<model>`*.

### Example

```bash
BASE=http://localhost
TOKEN=$(curl -s -X POST $BASE/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"admin@example.org","password":"…"}' | jq -r .access_token)

# 1. the metamodel the export needs
curl -s -H "Authorization: Bearer $TOKEN" $BASE/api/v1/metamodel/types > types.json
curl -s -H "Authorization: Bearer $TOKEN" $BASE/api/v1/metamodel/relation-types > reltypes.json

# 2. export (properties on, hierarchy on)
jq -n --slurpfile t types.json --slurpfile r reltypes.json \
  '{card_types: $t[0], relation_types: $r[0], export_properties: true,
    export_hierarchy: true, base_url: "http://localhost"}' > export_req.json
curl -s -X POST -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  --data @export_req.json $BASE/api/v1/ext/local-jgelauff--archimate-export/export/archimate \
  | jq -r .xml > model.xml

# 3. preview of the same file (round-trip check: everything "skip")
jq -n --rawfile x model.xml --slurpfile t types.json --slurpfile r reltypes.json \
  '{xml: $x, card_types: $t[0], relation_types: $r[0]}' > preview_req.json
curl -s -X POST -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  --data @preview_req.json $BASE/api/v1/ext/local-jgelauff--archimate-import/import/preview \
  | jq .summary
```

Tested this way on a local instance: the export of 442 cards and 869 relations
came back, and the preview of that file reported 442 elements and 869
relationships all *skip* (0 create, 0 update, 0 conflict); changing one name in
the file gave exactly one *update*. With one diagram added to `diagrams` (from
`GET /api/v1/diagrams/{id}`) the report showed `views: 1`, 12 nodes and 10
connections. A request without `card_types`/`relation_types` is accepted but
exports nothing (`skipped_cards: 442`); a file that is not an exchange model
answers 400.

### Limits

- Only the routes above exist; the extensions offer no webhook, no scheduled job
  and no bulk endpoint. A script that wants to apply an import must call
  `preview` first (it returns the identifiers) and then pass the chosen
  `element_ids` / `relationship_ids` to `apply`.
- `apply` writes immediately and cannot be previewed by the route itself — use
  `preview` first (it returns the identifiers) and pass the chosen rows to
  `apply`. A rollback is the audit batch (Admin → Audit log); a diagram created
  via the frontend route is not in it — the page removes those through the import
  log (`GET …/import/runs`, `POST …/import/runs/{run_id}/views`, `DELETE
  /api/v1/diagrams/{id}`).
- The routes are tied to the extension's internal API and to the shape of the
  metamodel answers; a new extension version may add fields to the request. The
  import's `relation_choices` already depends on the relation type keys of the
  instance.

---

## Appendix A — ArchiMate® element → card type (Turbo EA default metamodel)

| ArchiMate® element | Card type / subtype | Note |
|---|---|---|
| ApplicationComponent | Application | |
| ApplicationInterface | Interface | |
| Artifact | ITComponent / aiModel | |
| BusinessActor | **conflict** | Organization / Provider — ambiguous; choose in the preview (R-09) |
| BusinessFunction | BusinessContext | |
| BusinessProcess | BusinessProcess | |
| Capability | BusinessCapability | |
| DataObject | DataObject | |
| Device | ITComponent / hardware | |
| Goal | Objective | |
| Grouping | **conflict** | Platform / TechCategory — ambiguous; choose in the preview (R-09) |
| Location | Organization / region | |
| Node | ITComponent | |
| Product | BusinessContext / businessProduct | |
| SystemSoftware | ITComponent / software | |
| TechnologyService | ITComponent / service | |
| ValueStream | BusinessContext / valueStream | |
| WorkPackage | Initiative | |
| BusinessObject | **conflict** | not mapped in the Turbo EA default metamodel |
| CourseOfAction | **conflict** | not mapped in the Turbo EA default metamodel |
| Outcome | **conflict** | not mapped in the Turbo EA default metamodel |

---

## Appendix B — Card fields per card type (Turbo EA default metamodel, domain values)

`tea-attr-<key>` — label (type) — options. Fields marked **(derived)** are
read-only and not exported or imported.

### Objective
- `tea-attr-objectiveType` — Objective Type (single_select) — `strategic`, `tactical`, `operational`
- `tea-attr-targetDate` — Target Date (date)
- `tea-attr-progress` — Progress (%) (number)

### Platform
Subtypes: digital, technical
- `tea-attr-platformType` — Platform Type (single_select) — `digital`, `technical`

### Initiative
Subtypes: idea, program, project, epic
- `tea-attr-initiativeStatus` — Status (single_select) — `onTrack`, `atRisk`, `offTrack`, `onHold`, `completed`
- `tea-attr-businessValue` — Business Value (single_select) — `high`, `medium`, `low`
- `tea-attr-effort` — Effort (single_select) — `high`, `medium`, `low`
- ~~`tea-attr-hierarchyLevel`~~ — Hierarchy Level (derived)
- `tea-attr-costBudget` — Budget (cost)
- `tea-attr-costActual` — Actual Cost (cost)
- `tea-attr-startDate` — Start Date (date)
- `tea-attr-endDate` — End Date (date)

### Organization
Subtypes: businessUnit, region (→ Location), legalEntity, team, customer
- `tea-attr-headCount` — Head Count (number)
- `tea-attr-location` — Location (text)
- ~~`tea-attr-hierarchyLevel`~~ — Hierarchy Level (derived)

### BusinessCapability
- ~~`tea-attr-capabilityLevel`~~ — Capability Level (derived)
- `tea-attr-isCoreCapability` — Core Capability (boolean)
- ~~`tea-attr-hierarchyLevel`~~ — Hierarchy Level (derived)
- `tea-attr-strategicImportance` — Strategic Importance (single_select) — `low`, `medium`, `high`, `critical`
- `tea-attr-maturity` — Capability Maturity (single_select) — `initial`, `managed`, `defined`, `measured`, `optimized`

### BusinessContext
Subtypes: process (→ BusinessProcess), valueStream (→ ValueStream), customerJourney (→ ValueStream), businessProduct (→ Product), esgCapability (→ Capability)
- `tea-attr-maturity` — Maturity (single_select) — `initial`, `defined`, `managed`, `optimized`
- ~~`tea-attr-hierarchyLevel`~~ — Hierarchy Level (derived)

### BusinessProcess
Subtypes: category, group, process, variant
- `tea-attr-processType` — Process Type (single_select) — `core`, `support`, `management`
- `tea-attr-maturity` — Maturity (CMMI) (single_select) — `initial`, `managed`, `defined`, `measured`, `optimized`
- `tea-attr-automationLevel` — Automation Level (single_select) — `manual`, `partiallyAutomated`, `fullyAutomated`
- `tea-attr-riskLevel` — Risk Level (single_select) — `low`, `medium`, `high`, `critical`
- ~~`tea-attr-hierarchyLevel`~~ — Hierarchy Level (derived)
- `tea-attr-frequency` — Execution Frequency (single_select) — `adHoc`, `daily`, `weekly`, `monthly`, `quarterly`, `yearly`, `continuous`
- `tea-attr-documentationUrl` — Process Documentation URL (url)
- `tea-attr-regulatoryRelevance` — Regulatory Relevance (boolean)

### Application
Subtypes: businessApplication, microservice, aiAgent, deployment
- `tea-attr-hostingType` — Hosting Type (single_select) — `onPremise`, `cloudSaaS`, `cloudPaaS`, `cloudIaaS`, `hybrid`
- `tea-attr-commercialApplication` — Commercial Application (boolean)
- `tea-attr-hasAiFeatures` — Has AI Features (boolean)
- ~~`tea-attr-hierarchyLevel`~~ — Hierarchy Level (derived)
- `tea-attr-businessCriticality` — Business Criticality (single_select) — `missionCritical`, `businessCritical`, `businessOperational`, `administrativeService`
- `tea-attr-functionalSuitability` — Functional Suitability (single_select) — `perfect`, `appropriate`, `insufficient`, `unreasonable`
- `tea-attr-technicalSuitability` — Technical Suitability (single_select) — `fullyAppropriate`, `adequate`, `unreasonable`, `inappropriate`
- `tea-attr-timeModel` — TIME Model (single_select) — `tolerate`, `invest`, `migrate`, `eliminate`
- `tea-attr-costTotalAnnual` — Total Annual Cost (cost)
- `tea-attr-numberOfUsers` — Number of Users (number)
- `tea-attr-productName` — Product Name (text)

### Interface
Subtypes: logicalInterface, api, mcpServer
- `tea-attr-frequency` — Frequency (single_select) — `realTime`, `daily`, `weekly`, `monthly`, `onDemand`, `batch`
- `tea-attr-dataFormat` — Data Format (text)
- `tea-attr-protocol` — Protocol (text)

### DataObject
- `tea-attr-dataSensitivity` — Data Sensitivity (single_select) — `public`, `internal`, `confidential`, `restricted`
- `tea-attr-dataOwner` — Data Owner (text)
- `tea-attr-isPersonalData` — Contains Personal Data (boolean)
- ~~`tea-attr-hierarchyLevel`~~ — Hierarchy Level (derived)

### ITComponent
Subtypes: software (→ SystemSoftware), hardware (→ Device), saas (→ TechnologyService), paas (→ TechnologyService), iaas, service (→ TechnologyService), aiModel (→ Artifact)
- `tea-attr-technicalSuitability` — Technical Suitability (single_select) — `fullyAppropriate`, `adequate`, `unreasonable`, `inappropriate`
- `tea-attr-resourceClassification` — Resource Classification (single_select) — `standard`, `phaseIn`, `tolerated`, `phaseOut`, `declined`
- `tea-attr-version` — Version (text)
- `tea-attr-hasAiFeatures` — Has AI Features (boolean)
- ~~`tea-attr-hierarchyLevel`~~ — Hierarchy Level (derived)
- `tea-attr-costTotalAnnual` — Total Annual Cost (cost)
- `tea-attr-licenseType` — License Type (text)

### TechCategory
- ~~`tea-attr-hierarchyLevel`~~ — Hierarchy Level (derived)

### Provider
- `tea-attr-providerType` — Provider Type (single_select) — `vendor`, `partner`, `internalProvider`
- `tea-attr-website` — Website (text)
- `tea-attr-contractEnd` — Contract End Date (date)

---

## Appendix C — Relation types with own fields (Turbo EA default metamodel)

| Relation type | Source → target | ArchiMate® | Own fields (`tea-rel-attr-<key>`) |
|---|---|---|---|
| `relOrgToApp` | Organization → Application | Serving (inverse) | `usageType` (single_select): `owner`, `user`, `stakeholder` |
| `relAppToBC` | Application → BusinessCapability | Realization | `supportType` (single_select): `leading`, `supporting`, `noSupport` |
| `relAppToInterface` | Application → Interface | Flow | `flowDirection` (single_select): `bidirectional`, `forward`, `reverse` |
| `relAppToDataObj` | Application → DataObject | Access | `crudCreate` (boolean); `crudRead` (boolean); `crudUpdate` (boolean); `crudDelete` (boolean) |
| `relAppToITC` | Application → ITComponent | Serving (inverse) | `costTotalAnnual` (cost) |
| `relProcessToBC` | BusinessProcess → BusinessCapability | Realization | `supportType` (single_select): `leading`, `supporting`, `noSupport` |
| `relProcessToApp` | BusinessProcess → Application | Serving (inverse) | `usageType` (single_select): `creates`, `reads`, `updates`, `deletes`, `orchestrates` |
| `relProcessToDataObj` | BusinessProcess → DataObject | Access | `crudCreate` (boolean); `crudRead` (boolean); `crudUpdate` (boolean); `crudDelete` (boolean) |

---

## Appendix D — Relation types and their ArchiMate® relationship (Turbo EA default metamodel)

On import, `xsi:type` together with the card types of source and target determines
the relation type. "(inverse)" means `archimate_inverse`: the ArchiMate® direction
is opposite to the direction below.

| Relation type | Source → target | ArchiMate® relationship |
|---|---|---|
| relObjectiveToBC | Objective → BusinessCapability | Realization (inverse) |
| relPlatformToObjective | Platform → Objective | Influence |
| relPlatformToApp | Platform → Application | Aggregation |
| relPlatformToITC | Platform → ITComponent | Aggregation |
| relInitiativeToObjective | Initiative → Objective | Realization |
| relInitiativeToPlatform | Initiative → Platform | Association |
| relInitiativeToBC | Initiative → BusinessCapability | Realization |
| relInitiativeToApp | Initiative → Application | Association |
| relInitiativeToInterface | Initiative → Interface | Association |
| relInitiativeToDataObj | Initiative → DataObject | Association |
| relInitiativeToITC | Initiative → ITComponent | Association |
| relOrgToObjective | Organization → Objective | Association |
| relOrgToInitiative | Organization → Initiative | Assignment |
| relOrgToBizCtx | Organization → BusinessContext | Assignment |
| relOrgToApp | Organization → Application | Serving (inverse) |
| relOrgToITC | Organization → ITComponent | Association |
| relAppToBC | Application → BusinessCapability | Realization |
| relAppToBizCtx | Application → BusinessContext | Serving |
| relAppToInterface | Application → Interface | Flow |
| relAppToDataObj | Application → DataObject | Access |
| relAppToITC | Application → ITComponent | Serving (inverse) |
| relITCToTechCat | ITComponent → TechCategory | Aggregation (inverse) |
| relITCToPlatform | ITComponent → Platform | Realization |
| relInterfaceToDataObj | Interface → DataObject | Access |
| relInterfaceToITC | Interface → ITComponent | Serving (inverse) |
| relProviderToInitiative | Provider → Initiative | Association |
| relProviderToApp | Provider → Application | Association |
| relProviderToITC | Provider → ITComponent | Association |
| relBizCtxToBC | BusinessContext → BusinessCapability | Association |
| relProcessToBC | BusinessProcess → BusinessCapability | Realization |
| relProcessToApp | BusinessProcess → Application | Serving (inverse) |
| relProcessToDataObj | BusinessProcess → DataObject | Access |
| relProcessToITC | BusinessProcess → ITComponent | Serving (inverse) |
| relProcessDependency | BusinessProcess → BusinessProcess | Serving (inverse) |
| relProcessToOrg | BusinessProcess → Organization | Assignment (inverse) |
| relProcessToInitiative | BusinessProcess → Initiative | Association |
| relProcessToObjective | BusinessProcess → Objective | Influence |
| relProcessToBizCtx | BusinessProcess → BusinessContext | Realization |
| relAppSuccessor | Application → Application | Triggering (inverse) |
| relITCSuccessor | ITComponent → ITComponent | Triggering (inverse) |
| relInitiativeSuccessor | Initiative → Initiative | Triggering (inverse) |
| relPlatformSuccessor | Platform → Platform | Triggering (inverse) |
| relProcessSuccessor | BusinessProcess → BusinessProcess | Triggering (inverse) |
| relInterfaceSuccessor | Interface → Interface | Triggering (inverse) |
| relDataObjectSuccessor | DataObject → DataObject | Triggering (inverse) |
| relProcessCalls | BusinessProcess → BusinessProcess | Triggering |
