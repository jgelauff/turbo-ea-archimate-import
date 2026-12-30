# Backlog — remarks on the ArchiMate® Import extension

Working list of remarks, to be handled together in a next release. Newest remark
at the bottom of its section. Each entry has an id, so it can be referred to in
a commit or a changelog line.

Status: `open` · `in progress` · `done` (move the line to "Done" with the
version that fixed it).

## Remarks from the user

| id | date | remark | status |
|---|---|---|---|
| U-01 | 2026-12-29 | A `ValueStream` in an ArchiMate® model (from another tool: no `tea-*` properties) must map to the card type `BusinessContext` with subtype `valueStream`, but the preview makes it a *conflict*: "Meerdere subtypes voor ValueStream: BusinessContext/valueStream, BusinessContext/customerJourney". Related to B-09 (choosing between candidates). Rule 3 (exact subtype-key match) and rule 4 (suffix match, `TechnologyService` → ITComponent/`service`) confirmed. | done (0.2.0) |

### U-01 — diagnosis

`_choose_card_type()` returns a conflict as soon as an ArchiMate® element type has
more than one candidate in the metamodel. For `ValueStream` both candidates are a
subtype of the same card type: `BusinessContext/valueStream` and
`BusinessContext/customerJourney`. The card type is not in doubt there — only the
subtype is, and one of the two names the element exactly:

- `camel(valueStream)` = `ValueStream` = the element type → pick `valueStream`;
- `camel(customerJourney)` = `CustomerJourney` → does not match.

Proposed rule in `_choose_card_type()` (does not change the genuinely ambiguous
elements — `BusinessActor` → Organization/Provider and `Grouping` →
Platform/TechCategory stay a conflict on the card type):

1. exactly one plain card type (no subtype) → use it (as now: `Capability` →
   BusinessCapability, `BusinessProcess` → BusinessProcess);
2. several plain card types → conflict (as now);
3. only subtypes of **one** card type → pick the one whose subtype key, camel
   cased, equals the element type (`valueStream` → ValueStream);
4. no exact match, but exactly one subtype whose name is a suffix of the element
   type (`service` → TechnologyService) → pick that one;
5. otherwise → conflict with the candidates, as now.

Rule 4 applies as well (confirmed 2026-12-29): `TechnologyService` maps to
`ITComponent` with subtype `service` (the suffix match on `service`), not a
conflict.

Expected result for the ValueStream test file: `ValueStream` → `BusinessContext`
/ `valueStream` (create), and the `Capability` → `ValueStream` Realization
becomes a relationship row instead of a conflict.

## Findings from the maintainer

Things noticed while testing the round-trip with the export extension (0.7.0+).

| id | date | type | remark | status |
|---|---|---|---|---|
| B-01 | 2026-12-29 | bug | A plain export (without *Export card fields as properties*) carries no `tea-alias`, and the preview then proposes to clear the alias of a card that has one (`alias: "APP-A" → ""`). The same holds for every `tea-*` value that is simply absent: absence in a plain export does not mean "empty in Turbo EA". Needs the same treatment as the parent: only change it when the file actually carries the property (a properties export), otherwise leave it. | done (0.2.0) |
| B-02 | 2026-12-29 | bug | A file without `<documentation>` for an element (e.g. an Archi file where the description was emptied) proposes `description: "<old>" → ""`. Decide whether an absent documentation means "clear" or "leave": for a properties export the documentation is always written, so absent = cleared; for a plain export from another tool, absent should probably mean "leave". | done (0.2.0) |
| B-03 | 2026-12-29 | gap | `tea-status` is exported but not imported: an archived card in the file stays as it is (preview says *unchanged*). No way yet to archive/restore from an import. | done (0.2.0) |
| B-04 | 2026-12-29 | gap | `tea-tag` is exported but not imported: tags are lost on a round-trip. | done (0.2.0) |
| B-05 | 2026-12-29 | gap | `tea-stakeholder` is exported (`email=role`) but not imported: stakeholder role assignments are lost on a round-trip. | done (0.2.0) |
| B-06 | 2026-12-29 | gap | `tea-rel-lifecycle-<phase>` is exported but not imported: relation lifecycle dates are lost on a round-trip. | done (0.2.0) |
| B-07 | 2026-12-29 | gap | `tea-parent-label` is exported but not imported. | done (0.2.0) |
| B-08 | 2026-12-29 | wish | A relationship whose endpoint element is not selected in the preview fails at apply time ("Eindpunt niet gevonden (niet geselecteerd of niet aangemaakt)"). Could selecting a relationship auto-select its endpoints, or the preview mark such rows. | done (0.2.0) |
| B-09 | 2026-12-29 | wish | For a pair with several possible relation types (e.g. `Serving` ApplicationComponent–BusinessProcess) the row is a conflict with the candidates in the note; there is no way to choose one in the preview. | done (0.2.0) |
| B-10 | 2026-12-29 | wish | A file from another tool (no `id-<uuid>`, no `tea-*` properties) always creates new cards. Name+type matching to an existing card is not done; decide whether it should be offered (as a conflict row with the existing card, like the sibling-name check). | done (0.2.0) |
| B-11 | 2026-12-29 | minor | The filter chip is one state shared by the *Elements* and *Relationships* tabs: filtering on *conflict* in one tab carries over to the other. | done (0.2.0) |
| B-12 | 2026-12-29 | minor | *Select all* also checks *unchanged* rows (harmless: apply skips them), so the "Apply selected (n)" count includes rows that will not write anything. | done (0.2.0) |
| B-13 | 2026-12-29 | minor | `GET /import/status` is never used by the page. | done (0.2.0) |
| B-14 | 2026-12-29 | i18n | Only English and Dutch bundles exist; the export extension ships 12 languages. Add the other community languages if this is offered to the community repository. | done (0.2.0) |
| B-15 | 2026-12-29 | question | Relation `attributes` are sent wholesale on `update` rows: an attribute that exists on the relation but is not in the file is not cleared (only the file's keys are compared), which matches the card behaviour — confirm this is intended for relations too. | done (0.2.0) |

## Round-trip through another tool (Archi, BiZZdesign, …)

Goal: a file exported by Turbo EA, edited in another ArchiMate® tool and
exported again must import as an *update* of the existing cards — fields,
status, alias, tags, stakeholders, lifecycle, parent and relation type — and
properties that Turbo EA does not know must be kept on the card without a
metamodel change. Prompted by the 2026-12-30 analysis of Archi's exporter
(`XMLModelExporter`/`XMLModelImporter`: it renumbers `propertyDefinition`
identifiers to `propid-N` and keeps the text of `<name>` as the key) and by
Turbo EA's `attributes` JSONB accepting undeclared keys (`strict_attributes`
is off by default).

| id | date | type | remark | status |
|---|---|---|---|---|
| R-01 | 2026-12-30 | gap | **Resolve properties by definition name, not only by `propertyDefinitionRef`.** The exchange XSD only ties a `<property>` to its definition through `propertyDefinitionRef` → `propertyDefinition/@identifier`; the meaning is the `<name>` of that definition. Archi renumbers the identifiers on export (`propid-1`, …) and puts the original key in `<name>`. After such a round-trip `tea-card-type`, `tea-attr-…`, `tea-tag` etc. are no longer found: `props_export` is False, every card shows *unchanged* and all edits are ignored. Proposal: build `ref → name` from `<propertyDefinitions>` and read the key from the name when the ref is not a `tea-*` key: exact key (`tea-attr-hostingType`), or — for files written by another tool, see R-02 — a name like `Turbo EA card type`, `Turbo EA attr: Hosting Type (tea-attr-hostingType)`. Names must be compared case-insensitively and after stripping a `Turbo EA …` prefix. Works together with export E-01 (key in `<name>`); this side also repairs files exported with the old scheme if the name carries the key or the label (R-02b). | open |
| R-02 | 2026-12-30 | wish | **Keep properties Turbo EA does not know, without a metamodel change.** Every property on an element (`<property>` whose key is not a `tea-*` key, e.g. `propid-7` with name "Owner team" or `archimate:specialization`, or `tea-attr-…` for a field key missing from the metamodel) becomes a card attribute key so it is kept on the card. Turbo EA's `Card.attributes` is a JSONB dict and the write path accepts undeclared keys (`_validate_strict_attributes` is only on when `strict_attributes=True`; the card create/update bridge merges `attributes`), exactly how `eol_product` / `eol_cycle` live there. Design points: (a) key rule — keep the original name/code when it is a safe identifier, else normalise (lowercase, non-alphanumeric → `_`), and prefix so the key cannot collide with a metamodel field key (`x-<normalised>` or the existing `tea-attr-` namespace is *not* right because it would look like a declared field); (b) collision: a key that already exists in the metamodel maps normally, a key that collides with a different property gets a numeric suffix and a warning; (c) preview shows an "extra properties" line per element (name, value, key) and a warning that they are stored but not visible on the card page; (d) apply merges them via `update_card`/`create_card` `attributes` (merge semantics: never wipes other keys); (e) the export already writes every attribute as `tea-attr-<key>` (unknown keys get the default `string` type), so with R-01 the extras round-trip. Also add the same for relation properties (`attributes` of an `ExtRelation`). Card attributes are already exported in full, so a kept extra card property survives the next export without a change; for a relation attribute that the relation type does not declare, the export must first stop dropping it (export E-05). The preview/apply result lists the keys of what was kept per card type so an administrator can add a matching field to the card type afterwards (R-06). | open |
| R-02b | 2026-12-30 | question | **Name → key map for a foreign file.** For an Archi file R-02 needs the property *name* as the key. Agree a stable normalisation (see the key rule under R-02) and document it in the README; a property renamed after the first import becomes a new key on the next import ("Owner team" → "Owner Team" must not create two keys). Optionally recognise a `tea-…` token in the name (`… (tea-attr-hostingType)`) and use it verbatim. | open |
| R-03 | 2026-12-30 | bug | **Relation type during a round-trip: use `tea-relation-type` when present.** The export writes a relationship the ArchiMate® matrix does not allow between the two element types as `Association` (e.g. `relAppToBizCtx` Serving → Application → BusinessContext/valueStream becomes an Association) and stores the real relation type in `tea-relation-type`. The import ignores that property and resolves the relation type from `xsi:type` + card types only, so a round-trip of such a relation gives *conflict* ("Geen Turbo EA-relatietype voor Association tussen Application en BusinessContext") or, worse, a different relation type that happens to match the Association. In this instance's test file that is `rel-9815…` (Influence, Application → Outcome, `outToApplication` with `archimate_inverse`) → conflict. Proposal: in `build_preview` read `tea-relation-type`; when the key exists in `relation_types`, use it, check that the endpoints match its source/target (honouring `archimate_inverse`) and warn when `xsi:type` says something else; fall back to the mapping when the property is absent or unknown. Also fixes the same issue for a foreign file that names a relation type explicitly. | open |
| R-04 | 2026-12-30 | minor | **Tell the user why nothing is recognised.** When the file has `<propertyDefinitions>` (so it looks like a properties export) but no `propertyDefinitionRef` starts with `tea-`, the preview shows every card as *unchanged*. Add a notice on the page: "the file carries property definitions that are not Turbo EA's (`propid-3`: 'Turbo EA card type'); the file was probably re-exported by another tool — fields are not compared" plus, once R-01 exists, which definitions were matched by name and which were not. | open |
| R-05 | 2026-12-30 | wish | **Round-trip test in the harness.** `tests/run_tests.py`: feed the four saved exports through a simulator of Archi's exporter (renumber refs to `propid-N`, set the definition name to the old identifier or the old label, add `xml:Lang`), and assert the preview is still all *unchanged* and that one edited value per property class is seen as *changed*. Keeps R-01/R-02/R-03 honest. | open |
| R-06 | 2026-12-30 | wish | **Report the keys of the kept extra properties so they can be made visible in the metamodel.** When R-02 stores a property as an extra card attribute (`x-owner_team`, `x-owner-team` normalised, or whatever key rule is chosen), the preview and the apply result list the distinct extra keys per card type with: the original property name from the file, the attribute key written, the value type seen (almost always string because the import types unknown keys as text), an example card and a count. The point is that the administrator can then add a field to the card type in **Admin → Metamodel** with exactly that key and the existing value appears on the card immediately (the storage is one JSONB dict; the field is only the declaration — see the manual § 5.4). So the list must show the key *verbatim*, copyable, and grouped per card type; where a card type already has a field with that key, say so ("already a field, will be shown once the value has the right type"). Also flag the type consequences: a single_select / multiple_select field only shows the value when it matches an option key, and a number / boolean / date / cost field needs the value in the right notation (point to a re-import after the field exists, which then types it). Add a warning when the key is not a safe field key (e.g. contains a space or a dash) and offer the normalised variant that the metamodel field editor accepts (a field key is a plain identifier, camelCase in the metamodel). Put the list on the summary step of the import page and in the apply response (`report`), and mention that the key must not change when a field is added later, otherwise the old value stays invisible and a second empty field appears. | open |
| R-07 | 2026-12-30 | bug | **Archived cards and inactive relations are invisible to the preview.** `_existing_state()` calls `ctx.data.get_cards(chunk)` and `ctx.data.get_relations_for(chunk)` with their defaults; the SDK read bridge excludes archived cards (`include_archived=False`) and relations that are not in effect today (`include_inactive=False`) unless asked. An export with *Include archived cards* therefore carries a card that the import does not find by its `id-<uuid>`: the row becomes *create*, then the sibling-name check (`search_cards`, also default `include_archived=False`) does not see it either, so the import proposes to create a second card with the same id/name — or fails at apply. Same for a relation with lifecycle dates outside today's window: shown as *create*, then `upsert_relation` either duplicates or conflicts. Proposal: pass `include_archived=True` and `include_inactive=True` in `_existing_state()` (and in the sibling-name search), so an archived card is matched, shows its `status: ARCHIVED` and can be restored or left alone; a relation outside its lifecycle is compared like any other. | open |
| R-08 | 2026-12-30 | wish | **Validate select options and stakeholder roles against the metamodel in the preview.** `_coerce_value()` uses the field type for number/boolean/multiple_select but never checks a `single_select` / `multiple_select` value against the field's `options`, and a `tea-stakeholder` role is used verbatim. Turbo EA refuses both at write time (`_check_select_options`: 422 for a value that is not an option key; `assign_stakeholder`: the role must be one the card's type defines), so the row fails only at apply, one by one, in the result list — the manual already warns about it (§ 5.4). Proposal: in `build_preview` mark the row (warning, or conflict when the value is the only change) with the unknown value and the valid option keys; the preview then shows what will be refused before anything is written. | open |
| R-09 | 2026-12-30 | wish | **Choose the card type in the preview for the genuinely ambiguous elements.** The metamodel maps one ArchiMate® element type to one card type (or subtype) and the import is strict: `BusinessActor` (Organization or Provider) and `Grouping` (Platform or TechCategory) stay a *conflict* on the card type (`_choose_card_type`, rule 2), and every relation to such an element becomes a conflict too. The relation tab already has a *kies relatietype* dropdown (B-09, `relation_choices`); give the elements tab the same: a `card_type_choices` map (identifier → `CardType` or `CardType/subtype`), sent with the preview and the apply request, so the user can pick and the preview continues. Keep the conflict when no choice is made. | open |
| R-10 | 2026-12-30 | minor | **`tea-export-version` is read but ignored.** The export writes the version of the export extension on the model (manual § 3), the parse keeps it nowhere and the import never compares it. A file from a newer export (with properties this import does not know) therefore imports silently with those properties dropped. Read it, show it in the summary ("exported by ArchiMate® Export 0.8.3"), and warn when the file's major version is newer than what this import understands — a pointer to the right extension version instead of a mystery. | open |
| R-11 | 2026-12-30 | wish | **Put the round-trip manual in the repositories.** Done as `archimate-migration-sync.md` in both repositories (same file, the shared part), linked from both READMEs. Sections that change with R-01/R-02/R-03/R-06 (the "Archi rewrites propertyDefinitionRef" warning, the absent-means-empty rules, the domain table in the appendix) are exactly the parts that go stale, so move those paragraphs to the backlog ids they depend on. The file marks each known gap with the id it belongs to (R-01, R-02, R-03, R-04, R-06, R-07, R-08, R-09, R-10 and E-01, E-02, E-06, E-07, E-08) and points at both `BACKLOG.md` files; update the document in the same commit as the item it describes. | open (document in place) |

## Views: rebuild diagrams from `<views>` (via the frontend route)

Goal: an ArchiMate® exchange file that carries `<views><diagrams><view xsi:type="Diagram">`
(our own export since 0.5.0, or another tool's file) also recreates the diagrams in
Turbo EA as DrawIO diagrams with the cards and relations linked, not just as a picture.

Export already writes what the import needs (checked 2026-12-30, export
`archimate_export.py` 0.8.x): per view one `<diagram id>` per page, `node xsi:type="Element"
elementRef="id-<card-uuid>"` with x/y/w/h, `node xsi:type="Container"` with a `<label>`,
`connection xsi:type="Relationship" relationshipRef="rel-<uuid>"` with source/target, and
`connection xsi:type="Line"` with a label for a drawn line that matched no relation. The
card cell on the Turbo EA side is `<object cardId="<uuid>" cardType="…" label="…">` around
an `<mxCell vertex="1">`; a relation line is `<object relationType="…" relationId="…">`
around an `<mxCell edge="1" source target>` (see `drawio-shapes.ts`, `relationSync.ts`,
`diagrams.py`). Diagram payload: `data: {xml, notation: "archimate"}`.

| id | date | type | remark | status |
|---|---|---|---|---|
| V-01 | 2026-12-30 | gap | **Parse `<views>` in `parse_exchange()`.** Today the import ignores `<views>` (README: "It does not import views or diagrams"). Add views to the parsed model: view name, nodes (type, geometry, `elementRef` or label), connections (`relationshipRef`, or Line + label). A file from Archi carries its page as base64-deflate in `<diagram>`; decode it (base64 → raw inflate → URL-decode) to the same `<mxGraphModel>`, and skip a page that cannot be decoded with a warning rather than failing the import. A view with no nodes (the export skips empty pages) is not a view. | open |
| V-02 | 2026-12-30 | gap | **Preview tab *Views*.** Show per view: name, number of nodes (cards found / cards not in the file / containers), number of connections (relations found / loose lines), and per action *create* or *update* (an existing diagram with the same name or a stored source id). Rows are checkable like Elements/Relationships and the chosen views are sent along on apply. Show a warning when a node's `elementRef` does not resolve to a card in the file or an existing card (that node becomes a plain container or is left out — decide, and say which in the row). | open |
| V-03 | 2026-12-30 | gap | **Build DrawIO XML from a view.** Nodes → `<object cardId cardType cardName label>` + `<mxCell vertex="1" style>` (card look; `notation: "archimate"` uses the stencil style, otherwise the standard card style; the ArchiMate element type from the exchange is the fallback for `cardType`); connections → edge cells (`relationType`, `relationId` when the relation came from the import, source/target = the node cells); containers → plain vertex or group; loose Lines → edge without relationType. `x`/`y`/`w`/`h` come from the exchange, the two root cells 0/1 are added as in any diagram. No colours/waypoints: the exchange does not carry them (Archi does have `<bendpoint>`; ignore or optionally map to edge style — out of scope for the first pass). | open |
| V-04 | 2026-12-30 | gap | **Write the diagrams via the frontend route.** The SDK (1.23) has no diagram bridge in `ctx.data`, and an extension may not import core models. Route chosen: the backend apply does cards and relations and returns the identifier → card-id map (the existing `created_ids`); the page then calls `POST /api/v1/diagrams` per selected view with `{name, data: {xml, notation}, card_ids}` using the signed-in user's token, which needs `diagrams.manage`. Check that the user holds it before starting (and hide/disable the Views option when not), report per view whether it was created and its id, and do not let one failed view fail the whole import. Trade-off written down: a diagram is NOT in the extension's audit batch and cannot be rolled back from the Audit log — that is what V-06's own log is for. | open |
| V-05 | 2026-12-30 | wish | **Round-trip test.** Extend the harness: export a file with views (scratch-views/build_views.py or the tests of the export), import it, call the XML builder and assert the produced DrawIO XML contains the expected `object cardId` / `object relationType` cells and, re-exported, the same view identifiers and node/connection counts. A view from another tool (no `id-<uuid>`) must map its elements by the same `_choose_card_type` / created-card mapping as the elements tab. | open |
| V-06 | 2026-12-30 | wish | **Import log in an own table (`ext_<key>_*`), with undo.** `get_migrations()` is still `[]`: add a table `ext_local_jgelauff__archimate_import_runs` (or similar, name per convention with hyphens as underscores) recording per apply: run id, timestamp, user, the file's `<name>`/hash, counts (created/updated/skipped), the list of created/updated card ids, and per created diagram `{diagram_id, view_name, created_at}`. The page shows the log under the Import tab ("Door import gemaakte diagrammen"). `DELETE /import/runs/{run_id}/diagrams` (permission `ext.…import`, the user's own token) calls `DELETE /api/v1/diagrams/{id}` for the diagrams of that run — only diagrams created by this extension, never edited ones: mark a diagram as "still ours" when its current `updated_at` equals the stored value, or add a marker to the diagram description; a diagram changed since the import is skipped with a reason. The cards/relations are reversed separately: from Admin → Audit log (the extension's batch), or if wanted the same log can offer it; do not pretend the diagram delete reverses cards. | open |

## Done

| id | version | what |
|---|---|---|
| — | 0.1.3 | Location and Grouping (a `BusinessActor` with the `region` subtype, `Platform`, `TechCategory`) showed up as *changed* (`parent_id → ""`) in a round-trip because the export skips the `hier-` link for them. The parent is now only touched when the file says something about it. |
| — | 0.1.2 | A child whose parent is created in the same import now gets the parent's new card id. |
| — | 0.1.1 | Dangling `parent_id` on a conflict parent, sibling-name conflict (Jira), duplicate in the file, short error text. |
