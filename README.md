# ArchiMate® Import for Turbo EA

This extension adds a page **ArchiMate® Import** under the **Admin** menu of Turbo EA.
It reads an ArchiMate® Exchange File Format (XML) file, checks the element and
relationship types against the ArchiMate® mapping in your metamodel, shows a
preview of what would be created, updated, skipped or conflicts, and applies the
rows you select.

The page is aimed at administrators: a file from another tool can add many cards
and relations in one go. Every write goes through Turbo EA's extension data
bridge (grant `core.cards.write`), lands in one audited batch
(`ArchiMate® import <model name>`) and can be rolled back in
**Admin → Audit log**.

## Install

1. On the server, add the publisher's public key to `.env` (if not already there):

   ```
   EXTENSION_LOCAL_PUBLIC_KEYS=jgelauff=u6lO4xGZnahrG/jVEcnqWJcRe8sCYogBFQ2WzqaI5Qg=
   ```

   Restart the backend so the setting is read (`docker compose up -d backend`).
2. In Turbo EA open **Admin → Extensions → Installed** and install
   `dist/local-jgelauff--archimate-import-0.1.0.teax` (**Install from file…**).
3. Give the permission `ext.local-jgelauff--archimate-import.import` to the roles
   that may import (Admin → Users & Roles). The Admin role has it already.
4. Reload the page. **ArchiMate® Import** is in the Admin menu.

## Using the page

1. **Choose an ArchiMate® exchange file (.xml)** — typically the file written by
   the *ArchiMate® Export* extension with *Export card fields as properties*
   ticked (and optionally *Export the card hierarchy as aggregation
   relationships*).
2. **Check against the metamodel** — the page fetches the ArchiMate® mapping
   from the metamodel (`/metamodel/types`, `/metamodel/relation-types`), sends it
   with the file and shows the preview.

The preview has three tabs:

- **Elements** — every `<element>` in the file with its ArchiMate® type, the
  Turbo EA card type and subtype it maps to, and an action:
  - *new* — no card with that id exists: it will be created;
  - *changed* — the card exists and a field, lifecycle date, subtype, parent or
    attribute differs: the changed fields are listed (`old → new`);
  - *unchanged* — the card exists and nothing differs (a plain re-import of an
    unchanged export is all *unchanged*);
  - *conflict* — cannot be imported: no card type in the metamodel for the
    ArchiMate® element, several card types for it, or the id belongs to a card
    of another type. The note says why.
- **Relationships** — every `<relationship>` (except the hierarchy links, which
  are folded into the element's parent), the Turbo EA relation type it maps to
  (with the direction from `archimate_inverse`), and the same *new / changed /
  unchanged / conflict* action. A relationship the metamodel has no type for is
  a conflict.
- **Metamodel check** — the ArchiMate® element and relationship types used in
  the file, how often, and whether the metamodel has a mapping for each.

Filter chips narrow the list to one action; **Only new**, **Only changed**,
**Select all** and **Select none** set the checkboxes in one go. Rows that are
*unchanged* or a *conflict* cannot be selected.

3. **Apply selected** — the selected rows are written: new cards first, then
   parent links, then relationships. The page shows the result (created, updated,
   skipped, conflicts, errors per row) and the audit batch label.

## What round-trips

With a file from the *ArchiMate® Export* extension (≥ 0.7.0, *Export card fields
as properties* on), the import reads back:

| export property | effect on import |
|---|---|
| element identifier `id-<uuid>`, property `prop-turboea-card` | the existing card by id → update/skip instead of create |
| `tea-card-type`, `tea-subtype` | the card type and subtype to use |
| `tea-attr-<field key>` | the card fields (typed per the metamodel field type) |
| `tea-lifecycle-<phase>` | the lifecycle dates |
| `tea-parent`, `tea-alias` | parent and alias |
| `tea-relation-type`, `tea-rel-attr-<key>` | the relation type and its own attributes |
| `hier-` relationships (`Aggregation`/`Composition`) | the card's parent (`parent_id`) |

Without those properties (a file from Archi, BiZZdesign, …) the import uses the
metamodel mapping: `archimate_element` (per card type and per subtype) for
elements and `archimate_relationship` + `archimate_inverse` for relationships.

## What it does not do

- It never changes the metamodel. An ArchiMate® element type without a card type
  is a conflict; create the card type in Admin → Metamodel first, or map it
  there (the existing card type's *ArchiMate element* field).
- It never deletes: cards or relations that are not in the file are left alone.
- It does not import views or diagrams (`<views>` in the file is ignored).
- A relationship with several possible Turbo EA relation types (for example
  `Serving` between an Application and a Business Process) is a conflict with
  the candidates in the note; it is not guessed.

## Trademarks

ArchiMate® is a registered trademark of The Open Group. The ArchiMate® modeling language is a standard of The Open Group.

## License

MIT — see [LICENSE](LICENSE).
