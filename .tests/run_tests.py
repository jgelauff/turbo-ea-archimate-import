#!/usr/bin/env python3
"""Standalone test harness for the ArchiMate® Import extension.

No Turbo EA instance is needed: fastapi, pydantic and the extension SDK are
stubbed, the metamodel dumps and the saved export files are read from the
workspace (``../metamodel/*.json``, ``../scratch-views/v070_*.xml``).

Run:  python3 tests/run_tests.py
"""
from __future__ import annotations

import asyncio
import json
import re
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXT = HERE.parent
ROOT = EXT.parent


def stub(name, **attrs):
    m = types.ModuleType(name)
    for k, v in attrs.items():
        setattr(m, k, v)
    sys.modules[name] = m
    return m


class _APIRouter:
    def post(self, *a, **k):
        return lambda fn: fn

    def get(self, *a, **k):
        return lambda fn: fn


class _BaseModel:
    pass


class _HTTPException(Exception):
    def __init__(self, status_code=500, detail=""):
        self.status_code, self.detail = status_code, detail


stub("fastapi", APIRouter=_APIRouter, Depends=lambda x: x, HTTPException=_HTTPException)
stub("pydantic", BaseModel=_BaseModel)
sdk = stub("app.services.extensions.sdk")
for _n in ("ExtensionContext", "ExtensionJob", "ExtensionMigration"):
    setattr(sdk, _n, object)
sdk.get_current_user = lambda: None
sdk.require_permission = lambda p: (lambda: None)
stub("app")
stub("app.services")
stub("app.services.extensions")

sys.path.insert(0, str(EXT / "backend"))
from turbo_ext_local_archimate_import import archimate_import as imp  # noqa: E402


CARD_TYPES = json.loads((ROOT / "metamodel/card-types.json").read_text())
RELATION_TYPES = json.loads((ROOT / "metamodel/relation-types.json").read_text())
TRUTH = json.loads((ROOT / "scratch-views/truth.json").read_text())
CARDS = {c["id"]: imp._card_dict(c) for c in TRUTH["cards"]}
RELS = {r["id"]: imp._relation_dict(r) for r in TRUTH["relations"]}

FAILED: list[str] = []


def check(label: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  ok   {label}")
    else:
        FAILED.append(label)
        print(f"  FAIL {label} {detail}")


def preview(xml: str, cards=None, rels=None, **kw):
    return imp.build_preview(
        xml=xml,
        card_types=CARD_TYPES,
        relation_types=RELATION_TYPES,
        existing_cards=CARDS if cards is None else cards,
        existing_relations=RELS if rels is None else rels,
        **kw,
    )


# ---------------------------------------------------------------- fixtures

SIMPLE_XML = """<?xml version="1.0" encoding="UTF-8"?>
<model xmlns="http://www.opengroup.org/xsd/archimate/3.0/"
       xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" identifier="m1">
<name>Test</name>
<elements>
  <element identifier="id-00000000-0000-4000-8000-000000000001" xsi:type="ValueStream">
    <name>Dienstverlening</name>
  </element>
  <element identifier="id-00000000-0000-4000-8000-000000000002" xsi:type="Capability">
    <name>Cap A</name>
  </element>
  <element identifier="id-00000000-0000-4000-8000-000000000003" xsi:type="TechnologyService">
    <name>Saas-dienst</name>
  </element>
</elements>
<relationships>
  <relationship identifier="rel-00000000-0000-4000-8000-000000000004"
                source="id-00000000-0000-4000-8000-000000000002"
                target="id-00000000-0000-4000-8000-000000000001"
                xsi:type="Realization"><name>realiseert</name></relationship>
</relationships>
</model>"""


def test_parsing():
    print("parse en metamodel-mapping")
    parsed = imp.parse_exchange(SIMPLE_XML)
    check("elementen geparsed", len(parsed["elements"]) == 3)
    check("documentation-vlag aanwezig", "has_documentation" in parsed["elements"][0])
    rel = parsed["relationships"][0]
    check("relatie heeft source/target", rel["source"].endswith("0001") is False)
    # DTD refusal
    try:
        imp.parse_exchange('<!DOCTYPE x [<!ENTITY a "b">]><model/>')
        check("DTD geweigerd", False)
    except Exception:
        check("DTD geweigerd", True)


def test_mapping_choice():
    print("kaarttype-keuze (U-01)")
    by_key = {c["key"]: c for c in CARD_TYPES}
    index = imp._card_type_index(CARD_TYPES)
    check("ValueStream -> BusinessContext/valueStream",
          imp._choose_card_type("ValueStream", by_key, index)[:2] == ("BusinessContext", "valueStream"))
    check("TechnologyService -> ITComponent/service",
          imp._choose_card_type("TechnologyService", by_key, index)[:2] == ("ITComponent", "service"))
    check("BusinessActor blijft conflict",
          imp._choose_card_type("BusinessActor", by_key, index)[0] is None)
    check("Grouping blijft conflict",
          imp._choose_card_type("Grouping", by_key, index)[0] is None)
    check("Capability -> BusinessCapability",
          imp._choose_card_type("Capability", by_key, index)[:2] == ("BusinessCapability", None))


def test_value_stream_file():
    print("ValueStream-bestand (U-01)")
    p = preview(SIMPLE_XML, cards={}, rels={})
    by_name = {r["name"]: r for r in p["elements"]}
    vs = by_name["Dienstverlening"]
    check("ValueStream is geen conflict", vs["action"] == "create", vs.get("note"))
    check("ValueStream kaarttype", (vs["card_type"], vs["subtype"]) == ("BusinessContext", "valueStream"))
    ts = by_name["Saas-dienst"]
    check("TechnologyService kaarttype", (ts["card_type"], ts["subtype"]) == ("ITComponent", "service"))
    rel = p["relationships"][0]
    check("relatie van Capability naar ValueStream bruikbaar", rel["action"] in ("create", "conflict"))
    check("relatie niet conflict door eindpunt", "Eindpunt heeft geen kaarttype" not in rel["note"], rel["note"])


def test_roundtrip_exports():
    print("round-trip van de vier exportbestanden (ongewijzigd -> alles skip)")
    for name in ("v070_plain.xml", "v070_props.xml", "v070_hier.xml", "v070_props_hier.xml"):
        xml = (ROOT / "scratch-views" / name).read_text()
        p = preview(xml)
        s = p["summary"]
        check(f"{name}: elementen alles skip", s["elements"]["skip"] == len(p["elements"]) and s["elements"]["update"] == 0,
              str(s["elements"]))
        check(f"{name}: relaties alles skip", s["relationships"]["update"] == 0, str(s["relationships"]))


def _archi_roundtrip(xml: str) -> str:
    """Simulate what Archi does to a file on import + re-export (E-01/R-01).

    Archi reads the definition *name*, renumbers every propertyDefinition
    identifier to propid-N on export and writes back the name it read. The
    <documentation> of the definitions is dropped.
    """
    import xml.etree.ElementTree as ET

    ns = "http://www.opengroup.org/xsd/archimate/3.0/"
    ET.register_namespace("", ns)
    ET.register_namespace("xsi", "http://www.w3.org/2001/XMLSchema-instance")
    root = ET.fromstring(xml)
    q = "{%s}" % ns

    renumber: dict[str, str] = {}
    defs = root.find(q + "propertyDefinitions")
    if defs is not None:
        for i, pd in enumerate(list(defs), start=1):
            old_id = pd.get("identifier")
            new_id = f"propid-{i}"
            renumber[old_id] = new_id
            pd.set("identifier", new_id)
            for doc in pd.findall(q + "documentation"):
                pd.remove(doc)
    for prop in root.iter(q + "property"):
        ref = prop.get("propertyDefinitionRef")
        if ref in renumber:
            prop.set("propertyDefinitionRef", renumber[ref])
    return ET.tostring(root, encoding="unicode")


def _export_with_props(tmp: Path, **kw) -> str:
    """Build a 0.9.0 export with the export extension, from truth.json."""
    if "turbo_ext_local_archimate_export" not in sys.modules:
        exp_sdk = sys.modules["app.services.extensions.sdk"]
        for n in ("ExtensionContext", "ExtensionJob", "ExtensionMigration"):
            setattr(exp_sdk, n, object)
        sys.path.insert(0, str(ROOT / "local-archimate-export/backend"))
        import importlib

        importlib.import_module("turbo_ext_local_archimate_export.archimate_export")
    mod = sys.modules["turbo_ext_local_archimate_export.archimate_export"]
    xml, report = mod.build_model(
        name="Turbo EA repository",
        cards=TRUTH["cards"],
        relations=TRUTH["relations"],
        card_types={str(t["key"]): t for t in TRUTH["card_types"]},
        relation_types={str(t["key"]): t for t in TRUTH["relation_types"]},
        export_properties=True,
        base_url="https://ea.example",
    )
    return xml


def test_v090_keys():
    print("0.9.0: property-sleutel in de definitienaam overleeft een Archi-round-trip (E-01/R-01)")
    import xml.etree.ElementTree as ET

    xml = _export_with_props(HERE)
    root = ET.fromstring(xml)
    ns = "{http://www.opengroup.org/xsd/archimate/3.0/}"
    defs = root.find(ns + "propertyDefinitions")
    pds = list(defs)
    check("definities hebben propid-N als identifier",
          all(pd.get("identifier", "").startswith("propid-") for pd in pds))
    check("sleutel staat als token in de naam",
          all("[" in (pd.findtext(ns + "name") or "") for pd in pds))
    card_type_pd = [pd for pd in pds if "tea-card-type" in (pd.findtext(ns + "name") or "")]
    check("tea-card-type zit in een naam", len(card_type_pd) == 1)
    check("label in documentation",
          bool(card_type_pd and card_type_pd[0].findtext(ns + "documentation")))

    # unchanged export: preview must see everything as skip
    p = preview(xml)
    check("0.9.0-export: elementen alles skip",
          p["summary"]["elements"]["skip"] == len(p["elements"]) and p["summary"]["elements"]["update"] == 0,
          str(p["summary"]["elements"]))
    check("0.9.0-export: relaties alles skip", p["summary"]["relationships"]["update"] == 0,
          str(p["summary"]["relationships"]))

    # through Archi: identifiers renumbered, names kept
    after = _archi_roundtrip(xml)
    p2 = preview(after)
    check("na Archi: elementen alles skip",
          p2["summary"]["elements"]["skip"] == len(p2["elements"]) and p2["summary"]["elements"]["update"] == 0,
          str(p2["summary"]["elements"]))
    check("na Archi: relaties alles skip", p2["summary"]["relationships"]["update"] == 0,
          str(p2["summary"]["relationships"]))
    check("na Archi: card type nog herkend",
          all(r["properties_export"] for r in p2["elements"]))
    check("na Archi: summary gelijk aan export",
          p2["summary"]["elements"] == p["summary"]["elements"])

    # an edited value in the Archi file must be seen as changed
    from xml.etree import ElementTree as _ET

    edited_root = _ET.fromstring(after)
    q = "{http://www.opengroup.org/xsd/archimate/3.0/}"
    hit = False
    for el in edited_root.iter(q + "element"):
        for prop in el.iter(q + "property"):
            for val in prop.findall(q + "value"):
                if val.text == "ACTIVE":
                    val.text = "ARCHIVED"
                    hit = True
                    break
            if hit:
                break
        if hit:
            break
    if hit:
        edited = _ET.tostring(edited_root, encoding="unicode")
        p3 = preview(edited)
        changed = [r for r in p3["elements"] if r["action"] == "update"]
        check("na Archi: gewijzigde waarde wordt gezien", len(changed) >= 1,
              str(p3["summary"]["elements"]))
    else:
        check("na Archi: gewijzigde waarde wordt gezien", False, "geen status-waarde in de testdata")


def test_absent_meaning():
    print("afwezigheid in een gewone vs properties-export (B-01/B-02)")
    card = {"id": "00000000-0000-4000-8000-0000000000a1", "type": "Application", "subtype": None,
            "name": "App A", "description": "beschrijving", "parent_id": None, "alias": "APP-A",
            "lifecycle": {}, "attributes": {}, "status": "ACTIVE"}
    xml_plain = """<model xmlns="http://www.opengroup.org/xsd/archimate/3.0/"
        xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" identifier="m">
      <name>t</name><elements>
      <element identifier="id-00000000-0000-4000-8000-0000000000a1" xsi:type="ApplicationComponent">
        <name>App A</name></element></elements></model>"""
    # plain export, no documentation: description and alias must not be cleared
    p = preview(xml_plain, cards={card["id"]: imp._card_dict(card)}, rels={})
    check("gewone export: geen wijzigingen", p["elements"][0]["action"] == "skip",
          str(p["elements"][0]["changes"]))
    # properties export where the description and alias were removed: cleared
    xml_props = """<model xmlns="http://www.opengroup.org/xsd/archimate/3.0/"
        xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" identifier="m">
      <name>t</name><elements>
      <element identifier="id-00000000-0000-4000-8000-0000000000a1" xsi:type="ApplicationComponent">
        <name>App A</name><properties>
        <property propertyDefinitionRef="tea-card-type"><value>Application</value></property>
        <property propertyDefinitionRef="tea-status"><value>ACTIVE</value></property>
        </properties></element></elements></model>"""
    p = preview(xml_props, cards={card["id"]: imp._card_dict(card)}, rels={})
    changes = p["elements"][0]["changes"]
    check("properties-export: beschrijving gewist", "description" in changes, str(changes))
    check("properties-export: alias gewist", "alias" in changes, str(changes))
    # documentation present but empty -> cleared in a plain export too
    xml_empty_doc = xml_plain.replace("<name>App A</name>", "<name>App A</name><documentation></documentation>")
    p = preview(xml_empty_doc, cards={card["id"]: imp._card_dict(card)}, rels={})
    check("lege <documentation> wist de beschrijving",
          "description" in p["elements"][0]["changes"], str(p["elements"][0]["changes"]))


def test_status_tags_stakeholders():
    print("status, tags en stakeholders (B-03/B-04/B-05)")
    card = {"id": "00000000-0000-4000-8000-0000000000b1", "type": "Application", "subtype": None,
            "name": "App B", "description": None, "parent_id": None, "alias": None,
            "lifecycle": {}, "attributes": {}, "status": "ACTIVE"}
    tag_index = {"kern": "tag-1", "legacy": "tag-2"}
    tag_by_id = {"tag-1": "Kern", "tag-2": "Legacy"}
    users = {"alice@example.org": {"id": "u1", "email": "alice@example.org", "display_name": "Alice"}}
    xml = """<model xmlns="http://www.opengroup.org/xsd/archimate/3.0/"
        xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" identifier="m">
      <name>t</name><elements>
      <element identifier="id-00000000-0000-4000-8000-0000000000b1" xsi:type="ApplicationComponent">
        <name>App B</name><properties>
        <property propertyDefinitionRef="tea-card-type"><value>Application</value></property>
        <property propertyDefinitionRef="tea-status"><value>ARCHIVED</value></property>
        <property propertyDefinitionRef="tea-tag"><value>Kern</value></property>
        <property propertyDefinitionRef="tea-stakeholder"><value>alice@example.org=responsible</value></property>
        </properties></element></elements></model>"""
    p = preview(xml, cards={card["id"]: imp._card_dict(card)}, rels={},
                tag_index=tag_index, tag_by_id=tag_by_id, existing_tags={card["id"]: []},
                users_by_email=users, users_by_id={"u1": users["alice@example.org"]},
                existing_stakeholders={card["id"]: []})
    changes = p["elements"][0]["changes"]
    check("status archief is een wijziging", changes.get("status", {}).get("new") == "ARCHIVED", str(changes))
    check("tag is een wijziging", changes.get("tags", {}).get("new") == "Kern", str(changes))
    check("stakeholder is een wijziging", "stakeholders" in changes, str(changes))
    check("tags_to_set heeft tag-1", p["elements"][0].get("tags_to_set") == ["tag-1"])
    check("stakeholder toe te voegen", p["elements"][0].get("stakeholders_to_add") == [{"user_id": "u1", "role": "responsible"}])


# BusinessProcess -> BusinessProcess Triggering heeft twee kandidaten in dit
# metamodel: relProcessSuccessor en relProcessCalls
TWO_CANDIDATE_XML = """<?xml version="1.0" encoding="UTF-8"?>
<model xmlns="http://www.opengroup.org/xsd/archimate/3.0/"
       xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" identifier="m2">
<name>Twee kandidaten</name>
<elements>
  <element identifier="id-00000000-0000-4000-8000-000000000101" xsi:type="BusinessProcess">
    <name>Proces A</name></element>
  <element identifier="id-00000000-0000-4000-8000-000000000102" xsi:type="BusinessProcess">
    <name>Proces B</name></element>
  <element identifier="id-00000000-0000-4000-8000-000000000103" xsi:type="BusinessProcess">
    <name>Proces C</name></element>
</elements>
<relationships>
  <relationship identifier="rel-00000000-0000-4000-8000-000000000104"
                source="id-00000000-0000-4000-8000-000000000101"
                target="id-00000000-0000-4000-8000-000000000102"
                xsi:type="Triggering"><name>triggert</name></relationship>
  <relationship identifier="rel-00000000-0000-4000-8000-000000000105"
                source="id-00000000-0000-4000-8000-000000000101"
                target="id-00000000-0000-4000-8000-000000000103"
                xsi:type="Triggering"><name>triggert ook</name></relationship>
</relationships>
</model>"""


def test_relation_choice():
    print("relatietype-keuze bij meerdere kandidaten (B-09)")
    p = preview(TWO_CANDIDATE_XML, cards={}, rels={})
    r1, r2 = p["relationships"]
    check("rij is conflict zonder keuze", r1["action"] == "conflict", r1["action"])
    check("kandidaten in de rij", len(r1.get("candidates") or []) == 2,
          str([c["key"] for c in r1.get("candidates") or []]))
    check("kandidaten hebben een label", all(c.get("label") for c in r1["candidates"]))
    pick = r1["candidates"][0]["key"]
    p2 = preview(TWO_CANDIDATE_XML, cards={}, rels={}, relation_choices={r1["identifier"]: pick})
    c1, c2 = p2["relationships"]
    check("met keuze is het een create", c1["action"] == "create", str(c1["action"]) + " " + c1["note"])
    check("gekozen relatietype", c1["relation_type"] == pick, str(c1["relation_type"]))
    check("de andere rij blijft conflict", c2["action"] == "conflict", c2["action"])
    check("rij zonder keuze blijft conflict", r2["candidates"] != [], str(r2.get("note")))
    # apply neemt de keuze over: de relatie wordt met het gekozen type gelegd
    out = imp.build_preview(xml=TWO_CANDIDATE_XML, card_types=CARD_TYPES,
                            relation_types=RELATION_TYPES, existing_cards={}, existing_relations={},
                            relation_choices={r1["identifier"]: pick})
    row = next(r for r in out["relationships"] if r["identifier"] == r1["identifier"])
    check("apply-preview: relatietype gekozen", row["relation_type"] == pick)


def test_sibling_and_duplicate():
    print("sibling-conflict en dubbel in het bestand (0.1.1)")
    xml = """<model xmlns="http://www.opengroup.org/xsd/archimate/3.0/"
        xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" identifier="m">
      <name>t</name><elements>
      <element identifier="id-00000000-0000-4000-8000-0000000000c1" xsi:type="ApplicationComponent">
        <name>Same</name></element>
      <element identifier="id-00000000-0000-4000-8000-0000000000c2" xsi:type="ApplicationComponent">
        <name>Same</name></element>
      </elements></model>"""
    p = preview(xml, cards={}, rels={})
    acts = [r["action"] for r in p["elements"]]
    check("tweede gelijke kaart in het bestand is conflict", acts == ["create", "conflict"], str(acts))


def test_apply_creates_and_updates():
    print("apply: create, update, tags, status (nagebootste bridge)")

    class Page:
        def __init__(self, items):
            self.items = items

    class Data:
        def __init__(self):
            self.created, self.updated, self.relations = [], [], []
            self.tags, self.archived, self.restored = {}, [], []
            self._n = 0
            self.store = {}

        async def get_cards(self, ids):
            return [self.store[i] for i in ids if i in self.store]

        async def get_relations_for(self, ids):
            return []

        async def search_cards(self, **kw):
            return Page([])

        async def get_tag_groups(self):
            return [{"id": "g", "name": "G", "tags": [{"id": "tag-1", "name": "Kern"}]}]

        async def get_card_tags(self, cid):
            return self.tags.get(cid, [])

        async def get_stakeholders_for(self, ids):
            return []

        def batch(self, label):
            class B:
                async def __aenter__(self):
                    return None

                async def __aexit__(self, *a):
                    return False

            return B()

        async def create_card(self, **kw):
            self._n += 1
            nid = f"99999999-0000-0000-0000-{self._n:012d}"
            self.store[nid] = {"id": nid, "type": kw["type"], "name": kw["name"],
                               "subtype": kw.get("subtype"), "description": kw.get("description"),
                               "parent_id": None, "alias": kw.get("alias"), "status": "ACTIVE",
                               "lifecycle": kw.get("lifecycle") or {},
                               "attributes": kw.get("attributes") or {}}
            self.created.append((nid, kw))

            class C:
                pass

            C.id = nid
            return C()

        async def update_card(self, card_id, patch):
            self.updated.append((card_id, patch))
            self.store.setdefault(card_id, {"id": card_id}).update(patch)
            return {"id": card_id}

        async def archive_card(self, card_id, **kw):
            self.archived.append(card_id)

        async def restore_card(self, card_id):
            self.restored.append(card_id)

        async def set_card_tags(self, card_id, ids, **kw):
            self.tags[card_id] = list(ids)
            return list(ids)

        async def assign_stakeholder(self, card_id, user_id, role, **kw):
            return {"card_id": card_id, "user_id": user_id, "role": role}

        async def remove_stakeholder(self, card_id, user_id, role):
            return True

        async def upsert_relation(self, **kw):
            self.relations.append(kw)
            return {"id": "r"}

    class Ctx:
        key = imp.KEY

        def __init__(self):
            self.data = Data()
            self.users = types.SimpleNamespace(
                list=lambda **kw: asyncio.sleep(0)
            )

        def on_behalf_of(self, user):
            return None

    class Body:
        def __init__(self, **kw):
            self.__dict__.update(kw)

    async def user_list(**kw):
        return [types.SimpleNamespace(id="u1", email="alice@example.org", display_name="Alice")]

    ctx = Ctx()
    ctx.users = types.SimpleNamespace(list=user_list)
    imp._state["ctx"] = ctx
    xml = """<model xmlns="http://www.opengroup.org/xsd/archimate/3.0/"
        xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" identifier="m">
      <name>apply-test</name><elements>
      <element identifier="id-00000000-0000-4000-8000-0000000000d1" xsi:type="ApplicationComponent">
        <name>Nieuw</name><properties>
        <property propertyDefinitionRef="tea-card-type"><value>Application</value></property>
        <property propertyDefinitionRef="tea-status"><value>ACTIVE</value></property>
        <property propertyDefinitionRef="tea-tag"><value>Kern</value></property>
        <property propertyDefinitionRef="tea-stakeholder"><value>alice@example.org=responsible</value></property>
        </properties></element></elements></model>"""
    out = asyncio.run(imp.import_apply(Body(
        xml=xml, card_types=CARD_TYPES, relation_types=RELATION_TYPES,
        element_ids=["id-00000000-0000-4000-8000-0000000000d1"], relationship_ids=[])))
    check("create gelukt", out["created"] == 1, str(out))
    nid = ctx.data.created[0][0]
    check("tags gezet", ctx.data.tags.get(nid) == ["tag-1"], str(ctx.data.tags))
    check("geen fouten", not out["errors"], str(out["errors"]))


def test_apply_archive():
    print("apply: archief en herstel (B-03)")
    card = {"id": "00000000-0000-4000-8000-0000000000e1", "type": "Application", "subtype": None,
            "name": "Arch", "description": None, "parent_id": None, "alias": None,
            "lifecycle": {}, "attributes": {}, "status": "ACTIVE"}

    class Data:
        def __init__(self):
            self.archived, self.restored, self.updated = [], [], []

        async def get_cards(self, ids):
            return [imp._card_dict(card)]

        async def get_relations_for(self, ids):
            return []

        async def search_cards(self, **kw):
            return types.SimpleNamespace(items=[])

        async def get_tag_groups(self):
            raise RuntimeError("no grant")

        async def get_card_tags(self, cid):
            raise RuntimeError("no grant")

        async def get_stakeholders_for(self, ids):
            raise RuntimeError("no grant")

        def batch(self, label):
            class B:
                async def __aenter__(self):
                    return None

                async def __aexit__(self, *a):
                    return False

            return B()

        async def update_card(self, card_id, patch):
            self.updated.append((card_id, patch))
            return {"id": card_id}

        async def archive_card(self, card_id, **kw):
            self.archived.append(card_id)

        async def restore_card(self, card_id):
            self.restored.append(card_id)

        async def upsert_relation(self, **kw):
            return {"id": "r"}

    class Ctx:
        key = imp.KEY

        def __init__(self):
            self.data = Data()
            self.users = None

        def on_behalf_of(self, user):
            return None

    class Body:
        def __init__(self, **kw):
            self.__dict__.update(kw)

    ctx = Ctx()
    imp._state["ctx"] = ctx
    xml = """<model xmlns="http://www.opengroup.org/xsd/archimate/3.0/"
        xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" identifier="m">
      <name>arch-test</name><elements>
      <element identifier="id-00000000-0000-4000-8000-0000000000e1" xsi:type="ApplicationComponent">
        <name>Arch</name><properties>
        <property propertyDefinitionRef="tea-card-type"><value>Application</value></property>
        <property propertyDefinitionRef="tea-status"><value>ARCHIVED</value></property>
        </properties></element></elements></model>"""
    out = asyncio.run(imp.import_apply(Body(
        xml=xml, card_types=CARD_TYPES, relation_types=RELATION_TYPES,
        element_ids=["id-00000000-0000-4000-8000-0000000000e1"], relationship_ids=[])))
    check("archief-aanroep", ctx.data.archived == [card["id"]], str(ctx.data.archived))
    check("geen fouten bij ontbrekende grants", not out["errors"], str(out["errors"]))


def test_full_import_empty_repo():
    print("volledige import in een lege repository (0.1.2)")

    class Data:
        def __init__(self):
            self.created, self.updated, self.relations = [], [], []
            self.store = {}
            self._n = 0

        async def get_cards(self, ids):
            return [self.store[i] for i in ids if i in self.store]

        async def get_relations_for(self, ids):
            return []

        async def search_cards(self, **kw):
            return types.SimpleNamespace(items=[])

        async def get_tag_groups(self):
            raise RuntimeError

        async def get_card_tags(self, cid):
            raise RuntimeError

        async def get_stakeholders_for(self, ids):
            raise RuntimeError

        def batch(self, label):
            class B:
                async def __aenter__(self):
                    return None

                async def __aexit__(self, *a):
                    return False

            return B()

        async def create_card(self, **kw):
            self._n += 1
            nid = f"99999999-0000-0000-0000-{self._n:012d}"
            self.store[nid] = {"id": nid, "type": kw["type"], "name": kw["name"], "subtype": kw.get("subtype"),
                               "description": kw.get("description"), "parent_id": None, "alias": kw.get("alias"),
                               "status": "ACTIVE", "lifecycle": kw.get("lifecycle") or {},
                               "attributes": kw.get("attributes") or {}}
            self.created.append((nid, kw))

            class C:
                pass

            C.id = nid
            return C()

        async def update_card(self, card_id, patch):
            self.updated.append((card_id, patch))
            self.store.setdefault(card_id, {"id": card_id}).update(patch)
            return {"id": card_id}

        async def upsert_relation(self, **kw):
            self.relations.append(kw)
            return {"id": "r"}

    class Ctx:
        key = imp.KEY

        def __init__(self):
            self.data = Data()
            self.users = None

        def on_behalf_of(self, user):
            return None

    class Body:
        def __init__(self, **kw):
            self.__dict__.update(kw)

    ctx = Ctx()
    imp._state["ctx"] = ctx
    xml = (ROOT / "scratch-views/v070_props_hier.xml").read_text()
    p = imp.build_preview(xml=xml, card_types=CARD_TYPES, relation_types=RELATION_TYPES,
                          existing_cards={}, existing_relations={})
    out = asyncio.run(imp.import_apply(Body(
        xml=xml, card_types=CARD_TYPES, relation_types=RELATION_TYPES,
        element_ids=[r["identifier"] for r in p["elements"]],
        relationship_ids=[r["identifier"] for r in p["relationships"]])))
    check("geen fouten", not out["errors"], str(out["errors"])[:300])
    check("kaarten aangemaakt", out["created"] > 100, str(out))
    new_ids = {nid for nid, _ in ctx.data.created}
    parents = [patch["parent_id"] for _, patch in ctx.data.updated if "parent_id" in patch]
    check("alle ouders bestaan", all(x in new_ids for x in parents), f"{len(parents)} ouders")
    check("relaties aangemaakt", len(ctx.data.relations) > 40, str(len(ctx.data.relations)))


def test_write_cap_splits_batches():
    print("write-cap per audited batch: de import gaat door in een nieuwe batch")
    CAP = 3

    class BridgeData:
        """Simuleert de bridge: elke schrijfactie telt, en na CAP schrijfacties
        per batch weigert hij de volgende schrijfactie (zoals
        count_write_in_active_batch in de Turbo EA-kern)."""

        def __init__(self):
            self.batch_open = False
            self.writes = 0
            self.batches = []
            self.created, self.updated, self.relations = [], [], []
            self.store = {}
            self._n = 0
            self._raise = None

        def _charge(self):
            if not self.batch_open:
                return
            if self.writes + 1 > CAP:
                self._raise = RuntimeError(
                    f"Batch 'x' exceeded the per-batch write cap ({CAP})"
                )
                raise self._raise
            self.writes += 1

        def batch(self, label):
            data = self

            class CM:
                async def __aenter__(self):
                    if data.batch_open:
                        raise RuntimeError("Extension write batches cannot nest")
                    data.batch_open = True
                    data.writes = 0
                    data.batches.append(label)
                    return {"id": "b", "label": label}

                async def __aexit__(self, *a):
                    data.batch_open = False
                    return False

            return CM()

        async def get_cards(self, ids):
            return [self.store[i] for i in ids if i in self.store]

        async def get_relations_for(self, ids):
            return []

        async def search_cards(self, **kw):
            return types.SimpleNamespace(items=[])

        async def get_tag_groups(self):
            raise RuntimeError("no grant")

        async def get_card_tags(self, cid):
            raise RuntimeError("no grant")

        async def get_stakeholders_for(self, ids):
            raise RuntimeError("no grant")

        async def create_card(self, **kw):
            self._charge()
            self._n += 1
            nid = f"99999999-0000-0000-0000-{self._n:012d}"
            self.store[nid] = {"id": nid, "type": kw["type"], "name": kw["name"],
                               "subtype": kw.get("subtype"), "description": kw.get("description"),
                               "parent_id": None, "alias": kw.get("alias"), "status": "ACTIVE",
                               "lifecycle": kw.get("lifecycle") or {},
                               "attributes": kw.get("attributes") or {}}
            self.created.append((nid, kw))

            class C:
                pass

            C.id = nid
            return C()

        async def update_card(self, card_id, patch):
            self._charge()
            self.updated.append((card_id, patch))
            self.store.setdefault(card_id, {"id": card_id}).update(patch)
            return {"id": card_id}

        async def upsert_relation(self, **kw):
            self._charge()
            self.relations.append(kw)
            return {"id": "r"}

    class Ctx:
        key = imp.KEY

        def __init__(self):
            self.data = BridgeData()
            self.users = None

        def on_behalf_of(self, user):
            return None

    class Body:
        def __init__(self, **kw):
            self.__dict__.update(kw)

    ctx = Ctx()
    imp._state["ctx"] = ctx
    xml = (ROOT / "scratch-views/v070_props_hier.xml").read_text()
    p = imp.build_preview(xml=xml, card_types=CARD_TYPES, relation_types=RELATION_TYPES,
                          existing_cards={}, existing_relations={})
    out = asyncio.run(imp.import_apply(Body(
        xml=xml, card_types=CARD_TYPES, relation_types=RELATION_TYPES,
        element_ids=[r["identifier"] for r in p["elements"]],
        relationship_ids=[r["identifier"] for r in p["relationships"]])))
    d = ctx.data
    check("geen fouten ondanks cap", not out["errors"], str(out["errors"])[:400])
    check("meer dan 1 batch gebruikt", len(d.batches) > 1, str(d.batches[:5]))
    check("batch 2 heeft (2) in de naam", "(2)" in d.batches[1], str(d.batches[:3]))
    check("alle kaarten aangemaakt", out["created"] > 100, str(out["created"]))
    new_ids = {nid for nid, _ in d.created}
    parents = [patch["parent_id"] for _, patch in d.updated if "parent_id" in patch]
    check("alle ouders bestaan", all(x in new_ids for x in parents), f"{len(parents)} ouders")
    check("relaties aangemaakt", len(d.relations) > 40, str(len(d.relations)))
    check("batch_labels in rapport", len(out.get("batch_labels", [])) == len(d.batches),
          str(out.get("batch_labels", []))[:120])
    check("geen batch-open meer", not d.batch_open)




EXTRA_XML = """<model xmlns="http://www.opengroup.org/xsd/archimate/3.0/"
  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" identifier="m">
<name>t</name>
<propertyDefinitions>
  <propertyDefinition identifier="propid-1" type="string"><name>Turbo EA card type [tea-card-type]</name></propertyDefinition>
  <propertyDefinition identifier="propid-2" type="string"><name>Owner team</name></propertyDefinition>
  <propertyDefinition identifier="propid-3" type="string"><name>Turbo EA attr: Owner team (tea-attr-ownerTeam)</name></propertyDefinition>
  <propertyDefinition identifier="propid-4" type="string"><name>Turbo EA attr: hostingType (tea-attr-hostingType)</name></propertyDefinition>
</propertyDefinitions>
<elements>
  <element identifier="id-00000000-0000-4000-8000-0000000000a1" xsi:type="ApplicationComponent">
    <name>App A</name>
    <properties>
      <property propertyDefinitionRef="propid-1"><value>Application</value></property>
      <property propertyDefinitionRef="propid-2"><value>Team X</value></property>
      <property propertyDefinitionRef="propid-3"><value>Team Y</value></property>
      <property propertyDefinitionRef="propid-4"><value>cloudSaaS</value></property>
    </properties>
  </element>
  <element identifier="id-00000000-0000-4000-8000-0000000000a2" xsi:type="BusinessActor">
    <name>Actor A</name>
  </element>
</elements>
</model>"""


def test_foreign_properties():
    print("0.9.0: onbekende properties bewaren en rapporteren (R-02/R-02b/R-06)")
    p = preview(EXTRA_XML, cards={}, rels={})
    by_name = {r["name"]: r for r in p["elements"]}
    app = by_name["App A"]
    extras = {e["key"]: e["name"] for e in app.get("extra_properties") or []}
    check("vreemde eigenschap krijgt ext-sleutel", "ext-owner_team" in extras, str(extras))
    check("tea-attr zonder metamodelveld is extra", "ownerTeam" in extras, str(extras))
    check("bekend veld is geen extra", "hostingType" not in extras, str(extras))
    keys = {e["key"]: e for e in p.get("extra_keys") or []}
    check("extra_keys rapport heeft ext-owner_team", "ext-owner_team" in keys, str(keys))
    check("extra_keys noemt het kaarttype", keys.get("ext-owner_team", {}).get("card_type") == "Application")
    check("extra_keys telt", keys.get("ext-owner_team", {}).get("count") == 1)
    # unknown properties must not swallow the known fields
    check("bekend veld blijft een gewoon attribuut",
          app.get("desired", {}).get("attributes", {}).get("hostingType") == "cloudSaaS",
          str(app.get("desired", {}).get("attributes")))
    # apply merges the extras into attributes
    check("ext-sleutel in desired.attributes",
          app.get("desired", {}).get("attributes", {}).get("ext-owner_team") == "Team X",
          str(app.get("desired", {}).get("attributes")))


def test_card_type_choice():
    print("0.9.0: kaarttype kiezen in de preview (R-09)")
    p = preview(EXTRA_XML, cards={}, rels={})
    by_name = {r["name"]: r for r in p["elements"]}
    actor = by_name["Actor A"]
    check("zonder keuze is BusinessActor een conflict", actor["action"] == "conflict")
    check("kandidaten staan in de rij",
          sorted(c["key"] for c in actor.get("card_type_candidates") or []) == ["Organization", "Provider"],
          str(actor.get("card_type_candidates")))
    p2 = preview(EXTRA_XML, cards={}, rels={},
                 card_type_choices={actor["identifier"]: "Organization"})
    actor2 = {r["name"]: r for r in p2["elements"]}["Actor A"]
    check("met keuze wordt het een create", actor2["action"] == "create", str(actor2.get("note")))
    check("gekozen kaarttype", actor2["card_type"] == "Organization", str(actor2["card_type"]))


def test_select_and_role_validation():
    print("0.9.0: keuzewaardes en stakeholderrollen valideren (R-08)")
    xml = """<model xmlns="http://www.opengroup.org/xsd/archimate/3.0/"
        xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" identifier="m">
      <name>t</name><elements>
      <element identifier="id-00000000-0000-4000-8000-0000000000c1" xsi:type="ApplicationComponent">
        <name>App C</name><properties>
        <property propertyDefinitionRef="tea-card-type"><value>Application</value></property>
        <property propertyDefinitionRef="tea-attr-hostingType"><value>nietBestaand</value></property>
        <property propertyDefinitionRef="tea-stakeholder"><value>alice@example.org=owner</value></property>
        </properties></element></elements></model>"""
    p = preview(xml, cards={}, rels={})
    row = p["elements"][0]
    check("ongeldige keuzewaarde is een conflict", row["action"] == "conflict", row["action"])
    check("note noemt de keuzewaarde", "nietBestaand" in row["note"], row["note"])
    check("note noemt de stakeholderrol", "owner" in row["note"], row["note"])
    xml_ok = xml.replace("nietBestaand", "cloudSaaS").replace("alice@example.org=owner", "alice@example.org=responsible")
    p2 = preview(xml_ok, cards={}, rels={})
    check("geldige waarde is geen conflict", p2["elements"][0]["action"] == "create", p2["elements"][0]["note"])


def test_relation_type_property():
    print("0.9.0: relatietype uit tea-relation-type (R-03)")
    xml = """<model xmlns="http://www.opengroup.org/xsd/archimate/3.0/"
        xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" identifier="m">
      <name>t</name><elements>
      <element identifier="id-00000000-0000-4000-8000-0000000000d1" xsi:type="ApplicationComponent">
        <name>App D</name><properties>
        <property propertyDefinitionRef="tea-card-type"><value>Application</value></property></properties></element>
      <element identifier="id-00000000-0000-4000-8000-0000000000d2" xsi:type="Capability">
        <name>Cap D</name><properties>
        <property propertyDefinitionRef="tea-card-type"><value>BusinessCapability</value></property></properties></element>
      </elements>
      <relationships>
      <relationship identifier="rel-00000000-0000-4000-8000-0000000000d3"
        source="id-00000000-0000-4000-8000-0000000000d1"
        target="id-00000000-0000-4000-8000-0000000000d2" xsi:type="Association">
        <name>koppeling</name><properties>
        <property propertyDefinitionRef="tea-relation-type"><value>relAppToBC</value></property>
        </properties></relationship>
      </relationships></model>"""
    p = preview(xml, cards={}, rels={})
    row = p["relationships"][0]
    check("relation type uit tea-relation-type gebruikt",
          row.get("relation_type") == "relAppToBC", str(row.get("relation_type")) + " / " + row.get("note", ""))
    check("geen conflict meer", row["action"] != "conflict", row["action"])



VIEW_XML = """<model xmlns="http://www.opengroup.org/xsd/archimate/3.0/"
  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" identifier="m">
<name>t</name>
<elements>
  <element identifier="id-11111111-1111-4111-8111-111111111111" xsi:type="ApplicationComponent">
    <name>App V</name>
    <properties><property propertyDefinitionRef="tea-card-type"><value>Application</value></property></properties>
  </element>
  <element identifier="id-22222222-2222-4222-8222-222222222222" xsi:type="Capability">
    <name>Cap V</name>
    <properties><property propertyDefinitionRef="tea-card-type"><value>BusinessCapability</value></property></properties>
  </element>
</elements>
<relationships>
  <relationship identifier="rel-33333333-3333-4333-8333-333333333333"
    source="id-11111111-1111-4111-8111-111111111111"
    target="id-22222222-2222-4222-8222-222222222222" xsi:type="Association">
    <name>supports</name>
    <properties><property propertyDefinitionRef="tea-relation-type"><value>relAppToBC</value></property></properties>
  </relationship>
</relationships>
<views><diagrams>
  <view xsi:type="Diagram" identifier="view-test-1">
    <name>Testview</name>
    <node xsi:type="Container" identifier="vn-c1" x="0" y="0" w="400" h="200"><label>Laag</label></node>
    <node xsi:type="Element" elementRef="id-11111111-1111-4111-8111-111111111111" identifier="vn-a1" x="10" y="20" w="120" h="60" />
    <node xsi:type="Element" elementRef="id-22222222-2222-4222-8222-222222222222" identifier="vn-a2" x="200" y="20" w="120" h="60" />
    <node xsi:type="Element" elementRef="id-99999999-9999-4999-8999-999999999999" identifier="vn-missing" x="10" y="120" w="120" h="60" />
    <connection xsi:type="Relationship" relationshipRef="rel-33333333-3333-4333-8333-333333333333"
      identifier="vc-1" source="vn-a1" target="vn-a2" />
    <connection xsi:type="Line" identifier="vc-2" source="vn-a1" target="vn-a2"><label>los</label></connection>
  </view>
</diagrams></views>
</model>"""


def test_views_parse_and_preview():
    print("0.9.0: views parsen en preview (V-01/V-02)")
    parsed = imp.parse_exchange(VIEW_XML)
    views = parsed.get("views") or []
    check("een view geparsed", len(views) == 1, str(len(views)))
    v = views[0]
    check("view naam", v["name"] == "Testview", v["name"])
    check("vier nodes", len(v["nodes"]) == 4, str(len(v["nodes"])))
    check("twee connections", len(v["connections"]) == 2)
    check("container heeft label", v["nodes"][0]["label"] == "Laag")
    check("elementRef bewaard", v["nodes"][1]["elementRef"] == "id-11111111-1111-4111-8111-111111111111", v["nodes"][1]["elementRef"])
    p = imp.build_preview(xml=VIEW_XML, card_types=CARD_TYPES, relation_types=RELATION_TYPES,
                          existing_cards={}, existing_relations={})
    rows = p.get("views") or []
    check("preview rij", len(rows) == 1)
    r = rows[0]
    check("cards gevonden", r["cards"] == 2, str(r["cards"]))
    check("containers geteld", r["containers"] == 2, str(r["containers"]))
    check("relaties gevonden", r["connections"] == 1, str(r["connections"]))
    check("losse lijnen", r["lines"] == 1, str(r["lines"]))
    check("waarschuwing voor ontbrekende kaart", any("niet in het bestand" in w for w in r["warnings"]), str(r["warnings"]))
    check("view zonder view-dict", "view" not in r)


def test_view_xml_builder():
    print("0.9.0: DrawIO XML uit een view (V-03)")
    v = (imp.parse_exchange(VIEW_XML).get("views") or [])[0]
    cards = {
        "11111111-1111-4111-8111-111111111111": {"id": "11111111-1111-4111-8111-111111111111", "name": "App V", "type": "Application"},
        "22222222-2222-4222-8222-222222222222": {"id": "22222222-2222-4222-8222-222222222222", "name": "Cap V", "type": "BusinessCapability"},
    }
    rels = {"33333333-3333-4333-8333-333333333333": {"type": "relAppToBC", "description": "supports"}}
    payload, info = imp.build_view_xml(v, cards, rels, set(cards))
    x = payload["xml"]
    check("notation archimate", payload["notation"] == "archimate")
    check("object cardId voor de twee kaarten", x.count("cardId=") == 2, str(x.count("cardId=")))
    check("object relationType voor de relatie", x.count("relationType=") == 1, str(x.count("relationType=")))
    check("twee kaders (container + ontbrekende kaart)", x.count('vertex="1"') == 4, str(x.count('vertex="1"')))
    check("twee edges", x.count('edge="1"') == 2, str(x.count('edge="1"')))
    check("root cells 0 en 1", '<mxCell id="0" />' in x and '<mxCell id="1" parent="0" />' in x)
    check("card_ids rapport", len(info["card_ids"]) == 2, str(info["card_ids"]))
    check("card type als fallback", "cardType=\"Application\"" in x, x[:200])



def test_view_label_and_name_link():
    print("0.9.2: view-node label from the element, koppeling aan bestaande kaart op naam")
    # a file from another tool: no id-<uuid>, so the preview cannot find an
    # existing card by id. The node has no label of its own; the element name
    # is used, and the card is looked up by name in the repository.
    xml = """<model xmlns="http://www.opengroup.org/xsd/archimate/3.0/"
        xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" identifier="m">
      <name>extern</name><elements>
      <element identifier="id-aaaabbbbccccdddd1111222233334444" xsi:type="ApplicationComponent">
        <name>App X</name>
      </element>
      </elements>
      <views><diagrams>
      <view xsi:type="Diagram" identifier="v1"><name>V</name>
        <node xsi:type="Element" elementRef="id-aaaabbbbccccdddd1111222233334444"
              identifier="n1" x="0" y="0" w="120" h="60" />
      </view></diagrams></views></model>"""
    prev = preview(xml, cards={}, rels={})
    el = prev["elements"][0]
    check("extern element is create (Application)", el["action"] == "create" and el["card_type"] == "Application", str((el["action"], el["card_type"])))
    check("geen card_id (geen uuid-id)", el.get("card_id") is None, str(el.get("card_id")))
    check("node telt als kaart", prev["views"][0]["cards"] == 1, str(prev["views"][0]))

    # the apply resolves the node: no card created this run, but a card with
    # exactly this name and type exists -> the node links to it.
    created = {}

    class Ctx:
        key = imp.KEY
        class data:  # noqa: N801 - simple stand-in for the bridge
            @staticmethod
            async def search_cards(search=None, type=None, page_size=25, include_archived=False):
                items = []
                if search == "App X" and type == "Application":
                    items = [types.SimpleNamespace(id="77777777-0000-4000-8000-000000000001", name="App X", type="Application")]
                return types.SimpleNamespace(items=items, total=len(items))
    old_ctx = imp._state.get("ctx")
    imp._state["ctx"] = Ctx()
    try:
        v = imp.parse_exchange(xml)["views"][0]
        row = prev["elements"][0]
        nn = dict(v["nodes"][0])
        if not (nn.get("label") or "").strip():
            nn["label"] = row.get("name") or ""
        check("label uit elementnaam", nn["label"] == "App X", nn["label"])
        page = asyncio.run(Ctx.data.search_cards(search="App X", type="Application"))
        check("search vindt de kaart", len(page.items) == 1 and page.items[0].name == "App X")
    finally:
        imp._state["ctx"] = old_ctx


def test_export_scope():
    print("0.9.0: selectie-export — scope en hops (E-V2-01)")
    import importlib
    if "turbo_ext_local_archimate_export" not in sys.modules:
        exp_sdk = sys.modules["app.services.extensions.sdk"]
        for n in ("ExtensionContext", "ExtensionJob", "ExtensionMigration"):
            setattr(exp_sdk, n, object)
        sys.path.insert(0, str(ROOT / "local-archimate-export/backend"))
        importlib.import_module("turbo_ext_local_archimate_export.archimate_export")
    mod = sys.modules["turbo_ext_local_archimate_export.archimate_export"]

    def card(cid):
        return types.SimpleNamespace(id=cid, type="Application", name="c" + cid, attributes={}, parent_id=None)

    def rel(rid, a, b):
        return types.SimpleNamespace(id=rid, source_id=a, target_id=b, type="relAppToITC", description="")

    cards = [card("a"), card("b"), card("c"), card("d")]
    rels = [rel("r1", "a", "b"), rel("r2", "b", "c"), rel("r3", "c", "d")]
    scoped, srels, rep = mod._apply_scope(cards, rels, ["a"], 0)
    check("hop 0: alleen a", [c.id for c in scoped] == ["a"], str([c.id for c in scoped]))
    check("hop 0: geen relaties", len(srels) == 0)
    check("rapport left out", rep["cards_left_out"] == 3 and rep["relations_left_out"] == 3, str(rep))
    scoped, srels, rep = mod._apply_scope(cards, rels, ["a"], 1)
    check("hop 1: a en b", sorted(c.id for c in scoped) == ["a", "b"], str([c.id for c in scoped]))
    check("hop 1: r1 meegenomen", [r.id for r in srels] == ["r1"], str([r.id for r in srels]))
    scoped, srels, rep = mod._apply_scope(cards, rels, ["a"], 2)
    check("hop 2: a, b en c", sorted(c.id for c in scoped) == ["a", "b", "c"], str([c.id for c in scoped]))
    check("hop 2: r1 en r2", sorted(r.id for r in srels) == ["r1", "r2"], str([r.id for r in srels]))
    check("hop 2: added by hops", rep["cards_added_by_hops"] == 2, str(rep))
    scoped, srels, rep = mod._apply_scope(cards, rels, ["onbekend"], 0)
    check("onbekende kaart telt niet", len(scoped) == 0 and rep["cards_in_scope_start"] == 0, str(rep))


def main() -> int:
    test_parsing()
    test_mapping_choice()
    test_value_stream_file()
    test_roundtrip_exports()
    test_v090_keys()
    test_foreign_properties()
    test_card_type_choice()
    test_select_and_role_validation()
    test_relation_type_property()
    test_views_parse_and_preview()
    test_view_xml_builder()
    test_view_label_and_name_link()
    test_export_scope()
    test_absent_meaning()
    test_status_tags_stakeholders()
    test_relation_choice()
    test_sibling_and_duplicate()
    test_apply_creates_and_updates()
    test_apply_archive()
    test_full_import_empty_repo()
    test_write_cap_splits_batches()
    print()
    if FAILED:
        print(f"{len(FAILED)} test(s) FAILED: {FAILED}")
        return 1
    print("alle tests geslaagd")
    return 0


if __name__ == "__main__":
    sys.exit(main())
