# ArchiMate® Import — developer notes

Technical notes for maintainers of the Turbo EA extension
`local-jgelauff--archimate-import`. The user guide is in [README.md](README.md).

## Files

- `extension.json` — manifest (key, capabilities, grants, permissions, entrypoints)
- `backend/turbo_ext_local_archimate_import/archimate_import.py` — FastAPI router,
  the exchange parser, the preview builder and the apply
- `frontend/entry.js` — the page (React/MUI from `window.TurboEA.sdk`)
- `frontend/i18n.js`, `frontend/en.js`, `frontend/nl.js` — translation bundles
- `wheels/` — the built `py3-none-any` wheel lands here
- `dist/` — the signed bundle (`.teax`)
- `CHANGELOG.md`, `README.md`

## Routes

All under `/api/v1/ext/local-jgelauff--archimate-import/`, every route gated by
`require_permission("ext.local-jgelauff--archimate-import.import")`:

- `POST /import/preview` — body `{xml, card_types, relation_types}`; returns the
  preview (elements, relationships, summary, mapping). Stateless.
- `POST /import/apply` — body `{xml, card_types, relation_types, element_ids,
  relationship_ids}`; performs the selected rows in one `ctx.data.batch(...)`;
  returns `{created, updated, skipped, conflicts, errors, batch_label}`.
- `GET /import/status` — `{started, key}`.

## Why the frontend sends the metamodel

The SDK bridge `ctx.data.get_card_types()` / `get_relation_types()` does **not**
return the ArchiMate® mapping (`archimate_element`, `archimate_relationship`,
`archimate_inverse`). The core endpoints `GET /api/v1/metamodel/types` and
`/api/v1/metamodel/relation-types` do. The page fetches both with the `api`
client and posts them along with the file — the same pattern as the ArchiMate®
Export extension.

## How the preview is built

`build_preview()` in `archimate_import.py`:

1. `parse_exchange(xml)` — a DTD/entity-refusing expat parse into plain dicts
   (`identifier`, `type`, `name`, `documentation`, `properties`, and for a
   relationship `source`, `target`).
2. For each element: the card id from the identifier `id-<uuid>` (or the
   `prop-turboea-card` link); the card type from `tea-card-type`, else the
   existing card's type (by id), else the metamodel (`_card_type_index`:
   `archimate_element` per card type and per subtype).
3. Desired values from `tea-attr-*`, `tea-lifecycle-*`, `tea-parent`,
   `tea-alias`; `hier-*` relationships become the child's `parent_id`.
4. Compare to the existing card (`existing_cards` from `ctx.data.get_cards`) →
   `create` / `update` (with `changes`) / `skip` / `conflict`.
5. For each relationship: the relation type from the metamodel
   (`_choose_relation_type`), matching `archimate_relationship` and the two card
   types with `archimate_inverse` taken into account; swap the endpoints when
   `archimate_inverse`; compare to `existing_relations` (`get_relations_for`).

The caller (`_existing_state`) fetches the referenced cards and relations
through the bridge in chunks of 500.

## Apply

`import_apply` builds the preview again and performs only the selected rows, in
three passes inside one `ctx.data.batch(label)` and `ctx.on_behalf_of(user)`:

1. elements: `create_card` / `update_card` (only the changed fields; attributes
   are merged by the bridge);
2. parent links (`parent_id`) for new cards and changed parents;
3. relationships: `upsert_relation`.

Errors are collected per row in `report["errors"]`; the rest of the import
continues. Cards made in pass 1 are resolved for the relationship pass through
a map from element identifier to new card id.

## What it does not do

- No metamodel changes (would need admin routes; out of scope for 0.1.0).
- No views/diagrams (the `<views>` section is ignored).
- No deletes.

## Build and install

1. **Lint**: `python tools/teax.py lint .`
2. **Wheel**: `pip wheel --no-deps -w wheels ./backend`
3. **Pack and sign**: `python tools/teax.py pack . --key-file ../.teax-keys/signing.key --out dist/local-jgelauff--archimate-import-0.1.0.teax`
4. **Upload**: Admin → Extensions → Installed → Install from file…, then apply,
   then restart the backend.
5. **Grant** `ext.local-jgelauff--archimate-import.import` to the roles that may
   import.

## Test harness

`scratch-views/../local-archimate-import` tests live outside the bundle: a stub
for `fastapi`/`pydantic`/the SDK, then `build_preview()` and `import_apply()`
against the saved export files `scratch-views/v070_*.xml` and the saved cards and
relations (`scratch-views/truth.json`). A plain re-import of an unchanged export
is all *skip*; a renamed card is one *update*; a stripped id is one *create*.
