import { BUNDLES, appLocale, bundleLang, translate } from "./i18n.js";

const { React, mui, api, useTranslation, useNavigate } = window.TurboEA.sdk;
const h = React.createElement;

const KEY = "local-jgelauff--archimate-import";
const MANUAL_URL =
  "https://github.com/jgelauff/turbo-ea-archimate-import/blob/main/archimate-migration-sync.md";

function fmtChanges(changes) {
  if (!changes || Object.keys(changes).length === 0) return "";
  return Object.entries(changes)
    .map(([k, v]) => `${k}: "${v.old}" → "${v.new}"`)
    .join(" · ");
}

function ActionChip({ action, t }) {
  const colors = {
    create: "success",
    update: "warning",
    skip: "default",
    conflict: "error",
  };
  return h(mui.Chip, {
    size: "small",
    label: t("page.status." + action),
    color: colors[action] || "default",
    variant: action === "skip" ? "outlined" : "filled",
  });
}

function ElementsTable({ rows, selected, onToggle, filter, onCardTypeChoice, cardTypeChoices, t }) {
  const shown = rows.filter((r) => filter === "all" || r.action === filter);
  const cols = [
    ["", 40],
    ["type", 180],
    ["name", 220],
    ["cardType", 160],
    ["action", 110],
    ["changes", 420],
    ["note", 300],
  ];
  return h(
    mui.TableContainer,
    { sx: { maxHeight: 460, border: 1, borderColor: "divider", borderRadius: 1 } },
    h(
      mui.Table,
      { stickyHeader: true, size: "small" },
      h(
        mui.TableHead,
        null,
        h(
          mui.TableRow,
          null,
          cols.map(([key, width], i) =>
            h(
              mui.TableCell,
              { key: i, sx: { width, fontWeight: 600 } },
              key === "type"
                ? t("page.column.type")
                : key === "name"
                ? t("page.column.name")
                : key === "cardType"
                ? t("page.column.cardType")
                : key === "action"
                ? t("page.column.action")
                : key === "changes"
                ? t("page.column.changes")
                : key === "note"
                ? t("page.column.note")
                : ""
            )
          )
        )
      ),
      h(
        mui.TableBody,
        null,
        shown.map((r) =>
          h(
            mui.TableRow,
            { key: r.identifier, hover: true, sx: { opacity: r.action === "conflict" ? 0.7 : 1 } },
            h(
              mui.TableCell,
              null,
              h(mui.Checkbox, {
                size: "small",
                checked: !!selected[r.identifier],
                disabled: r.action === "conflict" || r.action === "skip",
                onChange: (e) => onToggle(r.identifier, e.target.checked),
              })
            ),
            h(mui.TableCell, null, r.archimate_type),
            h(mui.TableCell, null, r.name),
            h(
              mui.TableCell,
              null,
              r.card_type_candidates && r.card_type_candidates.length > 0
                ? h(
                    mui.Select,
                    {
                      size: "small",
                      value: cardTypeChoices[r.identifier] || "",
                      displayEmpty: true,
                      onChange: (e) => onCardTypeChoice(r.identifier, e.target.value),
                      sx: { minWidth: 170, fontSize: 13 },
                    },
                    h(mui.MenuItem, { value: "" }, "— " + t("page.chooseCardType") + " —"),
                    r.card_type_candidates.map((c) =>
                      h(
                        mui.MenuItem,
                        { key: c.key, value: c.key },
                        c.card_type + (c.subtype ? " / " + c.subtype : "")
                      )
                    )
                  )
                : r.card_type
                ? r.card_type + (r.subtype ? " / " + r.subtype : "")
                : "—"
            ),
            h(mui.TableCell, null, h(ActionChip, { action: r.action, t })),
            h(mui.TableCell, { sx: { fontSize: 12 } }, fmtChanges(r.changes)),
            h(
              mui.TableCell,
              { sx: { fontSize: 12, color: r.warning ? "warning.main" : r.note ? "error.main" : "inherit" } },
              [r.note, r.warning].filter(Boolean).join(" · ")
            )
          )
        )
      )
    )
  );
}

function RelationsTable({ rows, selected, onToggle, onChoice, choices, filter, t }) {
  const shown = rows.filter((r) => filter === "all" || r.action === filter);
  return h(
    mui.TableContainer,
    { sx: { maxHeight: 460, border: 1, borderColor: "divider", borderRadius: 1 } },
    h(
      mui.Table,
      { stickyHeader: true, size: "small" },
      h(
        mui.TableHead,
        null,
        h(
          mui.TableRow,
          null,
          h(mui.TableCell, { sx: { width: 40 } }),
          h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.column.relation")),
          h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.column.source")),
          h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.column.target")),
          h(mui.TableCell, { sx: { fontWeight: 600, width: 110 } }, t("page.column.action")),
          h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.column.note"))
        )
      ),
      h(
        mui.TableBody,
        null,
        shown.map((r) =>
          h(
            mui.TableRow,
            { key: r.identifier, hover: true },
            h(
              mui.TableCell,
              null,
              h(mui.Checkbox, {
                size: "small",
                checked: !!selected[r.identifier],
                disabled: r.action === "conflict" || r.action === "skip",
                onChange: (e) => onToggle(r.identifier, e.target.checked),
              })
            ),
            h(
              mui.TableCell,
              null,
              r.candidates && r.candidates.length > 0
                ? h(
                    mui.Select,
                    {
                      size: "small",
                      value: choices[r.identifier] || "",
                      displayEmpty: true,
                      onChange: (e) => onChoice(r.identifier, e.target.value),
                      sx: { minWidth: 180, fontSize: 13 },
                    },
                    h(mui.MenuItem, { value: "" }, "— " + t("page.chooseRelation") + " —"),
                    r.candidates.map((c) =>
                      h(mui.MenuItem, { key: c.key, value: c.key }, c.label + " (" + c.key + ")")
                    )
                  )
                : r.relation_type || r.archimate_type
            ),
            h(mui.TableCell, null, r.source),
            h(mui.TableCell, null, r.target),
            h(mui.TableCell, null, h(ActionChip, { action: r.action, t })),
            h(mui.TableCell, { sx: { fontSize: 12 } }, r.note || "")
          )
        )
      )
    )
  );
}

function MappingTable({ mapping, t }) {
  const section = (title, rows, withCardTypes) =>
    h(
      mui.Box,
      { sx: { mb: 2 } },
      h(mui.Typography, { variant: "subtitle2", sx: { mb: 1 } }, title),
      h(
        mui.Table,
        { size: "small" },
        h(
          mui.TableHead,
          null,
          h(
            mui.TableRow,
            null,
            h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.column.type")),
            h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.column.count")),
            h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.column.mapped")),
            withCardTypes
              ? h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.column.mappedTo"))
              : null
          )
        ),
        h(
          mui.TableBody,
          null,
          rows.map((r) =>
            h(
              mui.TableRow,
              { key: r.archimate_type },
              h(mui.TableCell, null, r.archimate_type),
              h(mui.TableCell, null, r.count),
              h(
                mui.TableCell,
                null,
                r.mapped ? t("page.mapping.yes") : t("page.mapping.no")
              ),
              withCardTypes
                ? h(mui.TableCell, null, (r.card_types || []).join(", ") || "—")
                : null
            )
          )
        )
      )
    );
  return h(
    mui.Box,
    null,
    section(t("page.mapping.elements"), mapping.elements, true),
    section(t("page.mapping.relationships"), mapping.relationships, false)
  );
}

function ViewsTable({ rows, selected, onToggle, t }) {
  if (!rows || rows.length === 0) {
    return h(mui.Typography, { variant: "body2", color: "text.secondary" }, t("page.views.none"));
  }
  return h(
    mui.TableContainer,
    { sx: { maxHeight: 420, border: 1, borderColor: "divider", borderRadius: 1 } },
    h(
      mui.Table,
      { stickyHeader: true, size: "small" },
      h(
        mui.TableHead,
        null,
        h(
          mui.TableRow,
          null,
          h(mui.TableCell, { sx: { width: 40 } }),
          h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.column.view")),
          h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.views.nodes")),
          h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.views.connections")),
          h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.column.note"))
        )
      ),
      h(
        mui.TableBody,
        null,
        rows.map((r) =>
          h(
            mui.TableRow,
            { key: r.identifier, hover: true },
            h(
              mui.TableCell,
              null,
              h(mui.Checkbox, {
                size: "small",
                checked: !!selected[r.identifier],
                onChange: (e) => onToggle(r.identifier, e.target.checked),
              })
            ),
            h(mui.TableCell, null, r.name),
            h(
              mui.TableCell,
              { sx: { fontSize: 12 } },
              String(r.cards) + " " + t("page.views.cards") + " · " + String(r.containers) + " " + t("page.views.containers")
            ),
            h(
              mui.TableCell,
              { sx: { fontSize: 12 } },
              String(r.connections) + " " + t("page.views.relations") + " · " + String(r.lines) + " " + t("page.views.lines")
            ),
            h(
              mui.TableCell,
              { sx: { fontSize: 12, color: r.warnings && r.warnings.length ? "warning.main" : r.note ? "error.main" : "inherit" } },
              [r.note, ...(r.warnings || [])].filter(Boolean).join(" · ")
            )
          )
        )
      )
    )
  );
}


function ArchimateImportPage() {
  const { i18n } = useTranslation();
  const lang = bundleLang((i18n && i18n.language) || appLocale());
  const bundle = BUNDLES[lang] || BUNDLES.en;
  const t = (key) => translate(bundle, key);
  const navigate = useNavigate();

  const [file, setFile] = React.useState(null);
  const [fileText, setFileText] = React.useState("");
  const [busy, setBusy] = React.useState(false);
  const [error, setError] = React.useState(null);
  const [preview, setPreview] = React.useState(null);
  const [report, setReport] = React.useState(null);
  const [tab, setTab] = React.useState(0);
  const [filterEl, setFilterEl] = React.useState("all");
  const [filterRel, setFilterRel] = React.useState("all");
  const [selEl, setSelEl] = React.useState({});
  const [selRel, setSelRel] = React.useState({});
  const [selViews, setSelViews] = React.useState({});
  const [viewResults, setViewResults] = React.useState(null);
  const [runs, setRuns] = React.useState([]);

  const refreshRuns = React.useCallback(() => {
    api
      .get("/ext/" + KEY + "/import/runs")
      .then((res) => setRuns((res && res.runs) || []))
      .catch(() => {});
  }, []);

  React.useEffect(() => {
    refreshRuns();
  }, [refreshRuns]);

  // V-06: remove the diagrams a run created.
  // 0.9.2: the click gives feedback (busy state, result message) and the log
  // row is updated: the diagrams that are gone are taken out of the run's
  // view list, so the table shows "—" instead of a button that does nothing.
  const [deletingRun, setDeletingRun] = React.useState("");
  const [runMessage, setRunMessage] = React.useState(null);
  const deleteRunDiagrams = async (run) => {
    const views = run.views || [];
    if (!views.length || deletingRun) return;
    setDeletingRun(run.run_id);
    setRunMessage(null);
    const remaining = [];
    const errors = [];
    for (const v of views) {
      try {
        await api.delete("/diagrams/" + v.diagram_id);
      } catch (e) {
        // already gone (404) counts as removed; anything else stays in the list
        const status = e && (e.status || (e.response && e.response.status));
        if (status === 404) continue;
        remaining.push(v);
        errors.push(v.view_name + ": " + (e && e.message ? e.message : String(e)));
      }
    }
    // keep the log in step with the repository: only the ones that failed stay
    try {
      await api.post("/ext/" + KEY + "/import/runs/" + run.run_id + "/views", {
        views: remaining,
      });
    } catch (e) {
      /* the refresh below shows the stored state anyway */
    }
    refreshRuns();
    const done = views.length - remaining.length;
    const fmt = (key, vals) =>
      Object.entries(vals).reduce((acc, [k, v]) => acc.replace("{" + k + "}", String(v)), t(key));
    if (errors.length) {
      setRunMessage({ severity: "warning", text: fmt("page.runs.deletedPartial", { done, total: views.length }) + " " + errors.join("; ") });
    } else {
      setRunMessage({ severity: "success", text: fmt("page.runs.deleted", { n: done }) });
    }
    setDeletingRun("");
  };
  const [choices, setChoices] = React.useState({});
  const [cardTypeChoices, setCardTypeChoices] = React.useState({});
  const [meta, setMeta] = React.useState({ cardTypes: [], relationTypes: [] });
  const [ready, setReady] = React.useState(true);

  // B-13: the status route says whether the backend side has started; without
  // it the preview and apply routes answer 503.
  React.useEffect(() => {
    let alive = true;
    api
      .get("/ext/" + KEY + "/import/status")
      .then((res) => {
        if (alive) setReady(!!(res && res.started));
      })
      .catch(() => {
        /* a failed status call is not fatal; the preview reports the 503 */
      });
    return () => {
      alive = false;
    };
  }, []);

  const onFile = async (ev) => {
    const f = ev.target.files && ev.target.files[0];
    if (!f) return;
    setError(null);
    setPreview(null);
    setReport(null);
    try {
      const text = await f.text();
      setFile(f);
      setFileText(text);
    } catch (e) {
      setError(t("error.read"));
    }
  };

  const check = async () => {
    if (!fileText) {
      setError(t("error.noFile"));
      return;
    }
    setBusy(true);
    setError(null);
    setReport(null);
    try {
      const [cardTypes, relationTypes] = await Promise.all([
        api.get("/metamodel/types"),
        api.get("/metamodel/relation-types"),
      ]);
      setMeta({ cardTypes, relationTypes });
      const res = await api.post("/ext/" + KEY + "/import/preview", {
        xml: fileText,
        card_types: cardTypes,
        relation_types: relationTypes,
        relation_choices: choices,
        card_type_choices: cardTypeChoices,
      });
      setPreview(res);
      setTab(0);
      setFilterEl("all");
      setFilterRel("all");
      // preselect everything that can actually change something
      const el = {};
      for (const r of res.elements) if (r.action === "create" || r.action === "update") el[r.identifier] = true;
      const rel = {};
      for (const r of res.relationships) if (r.action === "create" || r.action === "update") rel[r.identifier] = true;
      setSelEl(el);
      setSelRel(rel);
      const vw = {};
      for (const v of res.views || []) if (v.action === "create" || v.action === "update") vw[v.identifier] = true;
      setSelViews(vw);
      setViewResults(null);
    } catch (e) {
      setError(t("error.preview") + ": " + (e && e.message ? e.message : String(e)));
    } finally {
      setBusy(false);
    }
  };

  // R-09: pick the card type for an element the metamodel maps to several
  // candidates (BusinessActor, Grouping): re-run the preview with the choice.
  const chooseCardType = async (identifier, key) => {
    const next = { ...cardTypeChoices, [identifier]: key };
    if (!key) delete next[identifier];
    setCardTypeChoices(next);
    if (!fileText) return;
    setBusy(true);
    try {
      const res = await api.post("/ext/" + KEY + "/import/preview", {
        xml: fileText,
        card_types: meta.cardTypes,
        relation_types: meta.relationTypes,
        relation_choices: choices,
        card_type_choices: next,
      });
      setPreview(res);
      const el = {};
      for (const r of res.elements) if (r.action === "create" || r.action === "update") el[r.identifier] = true;
      setSelEl((prev) => ({ ...prev, ...el }));
    } catch (e) {
      setError(t("error.preview") + ": " + (e && e.message ? e.message : String(e)));
    } finally {
      setBusy(false);
    }
  };

  // Pick a relation type for a row with several candidates: re-run the
  // preview with the choice so the row becomes create/update/conflict.
  const chooseRelation = async (identifier, key) => {
    const next = { ...choices, [identifier]: key };
    if (!key) delete next[identifier];
    setChoices(next);
    if (!fileText) return;
    setBusy(true);
    try {
      const res = await api.post("/ext/" + KEY + "/import/preview", {
        xml: fileText,
        card_types: meta.cardTypes,
        relation_types: meta.relationTypes,
        relation_choices: next,
        card_type_choices: cardTypeChoices,
      });
      setPreview(res);
      const rel = {};
      for (const r of res.relationships) if (r.action === "create" || r.action === "update") rel[r.identifier] = true;
      setSelRel((prev) => ({ ...prev, ...rel }));
    } catch (e) {
      setError(t("error.preview") + ": " + (e && e.message ? e.message : String(e)));
    } finally {
      setBusy(false);
    }
  };

  const apply = async () => {
    setBusy(true);
    setError(null);
    try {
      const [cardTypes, relationTypes] = await Promise.all([
        api.get("/metamodel/types"),
        api.get("/metamodel/relation-types"),
      ]);
      const viewIds = Object.keys(selViews).filter((k) => selViews[k]);
      const res = await api.post("/ext/" + KEY + "/import/apply", {
        xml: fileText,
        card_types: cardTypes,
        relation_types: relationTypes,
        relation_choices: choices,
        card_type_choices: cardTypeChoices,
        element_ids: Object.keys(selEl).filter((k) => selEl[k]),
        relationship_ids: Object.keys(selRel).filter((k) => selRel[k]),
        view_ids: viewIds,
      });
      // V-04: the views come back as DrawIO payloads; each is written through
      // the core diagrams endpoint with the signed-in user's own session.
      // One failed view never fails the whole import.
      const results = [];
      for (const v of res.views || []) {
        try {
          const created = await api.post("/diagrams", {
            name: v.name,
            data: v.data,
            card_ids: v.card_ids,
          });
          results.push({ name: v.name, ok: true, diagram_id: created && created.id });
        } catch (e) {
          results.push({
            name: v.name,
            ok: false,
            error: e && e.message ? e.message : String(e),
          });
        }
      }
      setViewResults(results.length ? results : null);
      // V-06: record the created diagrams with the run so they can be removed later
      if (res.run_id && results.length) {
        try {
          await api.post("/ext/" + KEY + "/import/runs/" + res.run_id + "/views", {
            views: results
              .filter((r) => r.ok && r.diagram_id)
              .map((r) => ({ diagram_id: r.diagram_id, view_name: r.name })),
          });
        } catch (e) {
          /* the log is best effort */
        }
      }
      setReport(res);
      setPreview(null);
      refreshRuns();
    } catch (e) {
      setError(t("error.apply") + ": " + (e && e.message ? e.message : String(e)));
    } finally {
      setBusy(false);
    }
  };

  const toggle = (setter) => (id, checked) => setter((prev) => ({ ...prev, [id]: checked }));

  // B-08: a relationship can only be written when its two endpoint cards
  // exist. Checking it also checks the element rows it points at (so a
  // relationship selected while its endpoints were unselected still works).
  const toggleRelation = (id, checked) => {
    setSelRel((prev) => ({ ...prev, [id]: checked }));
    if (!checked || !preview) return;
    const row = preview.relationships.find((r) => r.identifier === id);
    if (!row) return;
    const endpoints = [row.source_identifier, row.target_identifier].filter(Boolean);
    if (endpoints.length === 0) return;
    setSelEl((prev) => {
      const next = { ...prev };
      for (const e of endpoints) {
        const el = preview.elements.find((x) => x.identifier === e);
        if (el && (el.action === "create" || el.action === "update")) next[e] = true;
      }
      return next;
    });
  };

  const selectBy = (rows, setter, action) => {
    const next = {};
    for (const r of rows) next[r.identifier] = r.action === action;
    setter(next);
  };

  const summaryBar = (label, s) =>
    h(
      mui.Box,
      { sx: { display: "flex", gap: 1, alignItems: "center", flexWrap: "wrap", mb: 1 } },
      h(mui.Typography, { variant: "body2", sx: { fontWeight: 600 } }, label),
      ["create", "update", "skip", "conflict"].map((k) =>
        h(mui.Chip, { key: k, size: "small", label: t("page.status." + k) + ": " + (s[k] || 0) })
      )
    );

  const filterBar = (rows, setter, filter, setFilter) =>
    h(
      mui.Box,
      { sx: { display: "flex", gap: 1, alignItems: "center", mb: 1, flexWrap: "wrap" } },
      h(mui.Typography, { variant: "body2", sx: { mr: 1 } }, t("page.filter") + ":"),
      ["all", "create", "update", "skip", "conflict"].map((k) =>
        h(
          mui.Chip,
          {
            key: k,
            label: k === "all" ? t("page.filter.all") : t("page.status." + k),
            color: filter === k ? "primary" : "default",
            onClick: () => setFilter(k),
            size: "small",
          }
        )
      ),
      h(mui.Box, { sx: { flex: 1 } }),
      h(
        mui.Button,
        { size: "small", onClick: () => selectBy(rows, setter, "create") },
        t("page.selectCreates")
      ),
      h(
        mui.Button,
        { size: "small", onClick: () => selectBy(rows, setter, "update") },
        t("page.selectUpdates")
      ),
      h(mui.Button, { size: "small", onClick: () => selectAll(rows, setter) }, t("page.chooseAll")),
      h(mui.Button, { size: "small", onClick: () => setter({}) }, t("page.chooseNone"))
    );

  // only the rows that will actually write something (skip rows are harmless
  // but do not count towards "Apply selected (n)")
  const selectAll = (rows, setter) => {
    const next = {};
    for (const r of rows) next[r.identifier] = r.action === "create" || r.action === "update";
    setter(next);
  };

  const countWritable = (rows, sel) =>
    rows.filter((r) => sel[r.identifier] && (r.action === "create" || r.action === "update")).length;

  return h(
    mui.Box,
    { sx: { p: 3, maxWidth: 1200 } },
    h(mui.Typography, { variant: "h5", gutterBottom: true }, t("page.title")),
    h(
      mui.Typography,
      { variant: "body2", color: "text.secondary", sx: { mb: 2 } },
      t("page.description")
    ),
    h(
      mui.Typography,
      { variant: "body2", color: "text.secondary", sx: { mb: 2 } },
      h("a", { href: MANUAL_URL, target: "_blank", rel: "noreferrer" }, t("page.manualLink"))
    ),

    h(
      mui.Box,
      { sx: { display: "flex", gap: 1, alignItems: "center", mb: 2, flexWrap: "wrap" } },
      h(
        mui.Button,
        { variant: "contained", component: "label" },
        file ? file.name : t("page.chooseFile"),
        h("input", {
          type: "file",
          accept: ".xml,text/xml,application/xml",
          hidden: true,
          onChange: onFile,
        })
      ),
      h(
        mui.Button,
        { variant: "contained", onClick: check, disabled: busy || !fileText },
        busy ? t("page.checking") : t("page.check")
      ),
      preview &&
        h(
          mui.Button,
          { variant: "contained", color: "success", onClick: apply, disabled: busy },
          busy
            ? t("page.applying")
            : t("page.apply") +
              " (" +
              (countWritable(preview.elements, selEl) + countWritable(preview.relationships, selRel)) +
              ")"
        ),
      h(mui.Box, { sx: { flex: 1 } }),
      preview &&
        h(mui.Typography, { variant: "body2", color: "text.secondary" },
          fileText.length + " bytes · " + (preview.model_name || "") +
            (preview.export_version ? " · " + t("page.exportVersion") + " " + preview.export_version : ""))
    ),

    !ready &&
      h(
        mui.Alert,
        { severity: "warning", sx: { mb: 2 } },
        t("page.notStarted")
      ),

    error && h(mui.Alert, { severity: "error", sx: { mb: 2 } }, error),
    runs && runs.length > 0 &&
      h(
        mui.Box,
        { sx: { mt: 3 } },
        h(mui.Typography, { variant: "subtitle2", sx: { mb: 1 } }, t("page.runs.title")),
        runMessage &&
          h(mui.Alert, { severity: runMessage.severity, sx: { mb: 1 } }, runMessage.text),
        // 0.9.0: the cards and relations of an import are not rolled back here
        // but in the Audit log; the log points there.
        h(
          mui.Typography,
          { variant: "body2", color: "text.secondary", sx: { mb: 1 } },
          t("page.runs.auditLogHint") + " ",
          h(
            "a",
            {
              href: "/admin/settings?tab=audit-log",
              onClick: (e) => {
                e.preventDefault();
                navigate("/admin/settings?tab=audit-log");
              },
            },
            t("page.runs.auditLogLink")
          )
        ),
        h(
          mui.Table,
          { size: "small" },
          h(
            mui.TableHead,
            null,
            h(
              mui.TableRow,
              null,
              h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.runs.when")),
              h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.runs.who")),
              h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.runs.model")),
              h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.runs.counts")),
              h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.runs.diagrams"))
            )
          ),
          h(
            mui.TableBody,
            null,
            runs.map((r) =>
              h(
                mui.TableRow,
                { key: r.run_id },
                h(mui.TableCell, { sx: { fontSize: 12 } }, String(r.created_at || "").replace("T", " ").slice(0, 16)),
                h(mui.TableCell, { sx: { fontSize: 12 } }, r.user_email || "—"),
                h(mui.TableCell, { sx: { fontSize: 12 } }, r.model_name || "—"),
                h(
                  mui.TableCell,
                  { sx: { fontSize: 12 } },
                  "+" + r.created + " / ~" + r.updated + " / =" + r.skipped
                ),
                h(
                  mui.TableCell,
                  { sx: { fontSize: 12 } },
                  (r.views || []).length > 0
                    ? h(
                        mui.Button,
                        {
                          size: "small",
                          color: "error",
                          disabled: deletingRun === r.run_id,
                          onClick: () => deleteRunDiagrams(r),
                        },
                        deletingRun === r.run_id
                          ? t("page.runs.deleting")
                          : t("page.runs.deleteDiagrams") + " (" + (r.views || []).length + ")"
                      )
                    : "—"
                )
              )
            )
          )
        )
      ),

    preview && preview.notice &&
      h(mui.Alert, { severity: "warning", sx: { mb: 2 } }, preview.notice),
    preview && preview.version_warning &&
      h(mui.Alert, { severity: "info", sx: { mb: 2 } }, preview.version_warning),

    report &&
      h(
        mui.Alert,
        { severity: "success", sx: { mb: 2 } },
        h(mui.Typography, { variant: "subtitle2" }, t("report.done")),
        h(
          mui.Typography,
          { variant: "body2" },
          t("report.created") + ": " + report.created +
            " · " + t("report.updated") + ": " + report.updated +
            " · " + t("report.skipped") + ": " + report.skipped +
            " · " + t("report.conflicts") + ": " + report.conflicts +
            " · " + t("report.errors") + ": " + (report.errors ? report.errors.length : 0)
        ),
        report.batch_label &&
          h(
            mui.Typography,
            { variant: "body2" },
            t("report.batch") + ": " +
              ((report.batch_labels && report.batch_labels.length
                ? report.batch_labels
                : [report.batch_label]
              ).join(" · ")) +
              " — " + t("report.rollback")
          ),
        viewResults && viewResults.length > 0 &&
          h(
            mui.Box,
            { sx: { mt: 1 } },
            h(mui.Typography, { variant: "body2", sx: { fontWeight: 600 } }, t("report.views")),
            viewResults.map((v, i) =>
              h(
                mui.Typography,
                { key: i, variant: "caption", sx: { display: "block", color: v.ok ? "success.main" : "error.main" } },
                v.name + " — " + (v.ok ? t("report.viewCreated") : t("report.viewFailed") + ": " + (v.error || ""))
              )
            )
          ),
        report.errors && report.errors.length > 0 &&
          h(
            mui.Box,
            { sx: { mt: 1 } },
            report.errors.map((e, i) =>
              h(mui.Typography, { key: i, variant: "caption", sx: { display: "block" } },
                e.name + ": " + e.error)
            )
          )
      ),

    preview &&
      h(
        mui.Box,
        null,
        h(
          mui.Box,
          { sx: { display: "flex", gap: 2, flexWrap: "wrap", mb: 2 } },
          h(mui.Box, { sx: { flex: 1, minWidth: 300 } }, summaryBar(t("page.summary.elements"), preview.summary.elements)),
          h(mui.Box, { sx: { flex: 1, minWidth: 300 } }, summaryBar(t("page.summary.relationships"), preview.summary.relationships))
        ),
        preview.extra_keys && preview.extra_keys.length > 0 &&
          h(
            mui.Alert,
            { severity: "info", sx: { mb: 2 } },
            h(mui.Typography, { variant: "subtitle2" }, t("page.extraKeys.title")),
            h(mui.Typography, { variant: "body2", sx: { mb: 1 } }, t("page.extraKeys.help")),
            h(
              mui.Table,
              { size: "small" },
              h(
                mui.TableHead,
                null,
                h(
                  mui.TableRow,
                  null,
                  h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.extraKeys.cardType")),
                  h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.extraKeys.name")),
                  h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.extraKeys.key")),
                  h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.extraKeys.count")),
                  h(mui.TableCell, { sx: { fontWeight: 600 } }, t("page.extraKeys.example"))
                )
              ),
              h(
                mui.TableBody,
                null,
                preview.extra_keys.map((e) =>
                  h(
                    mui.TableRow,
                    { key: e.card_type + "|" + e.key },
                    h(mui.TableCell, null, e.card_type),
                    h(mui.TableCell, { sx: { fontSize: 12 } }, e.name),
                    h(mui.TableCell, { sx: { fontFamily: "monospace", fontSize: 12 } }, e.key),
                    h(mui.TableCell, null, String(e.count)),
                    h(mui.TableCell, { sx: { fontSize: 12 } }, e.example)
                  )
                )
              )
            )
          ),
        h(
          mui.Tabs,
          { value: tab, onChange: (e, v) => setTab(v), sx: { borderBottom: 1, borderColor: "divider", mb: 2 } },
          h(mui.Tab, { label: t("page.tab.elements").replace("%n", preview.elements.length) }),
          h(mui.Tab, { label: t("page.tab.relationships").replace("%n", preview.relationships.length) }),
          h(mui.Tab, { label: t("page.tab.mapping") }),
          (preview.views || []).length > 0 &&
            h(mui.Tab, { label: t("page.tab.views").replace("%n", preview.views.length) })
        ),
        tab === 0 &&
          h(
            mui.Box,
            null,
            filterBar(preview.elements, setSelEl, filterEl, setFilterEl),
            h(ElementsTable, {
              rows: preview.elements,
              selected: selEl,
              onToggle: toggle(setSelEl),
              filter: filterEl,
              onCardTypeChoice: chooseCardType,
              cardTypeChoices,
              t,
            })
          ),
        tab === 1 &&
          h(
            mui.Box,
            null,
            filterBar(preview.relationships, setSelRel, filterRel, setFilterRel),
            h(RelationsTable, {
              rows: preview.relationships,
              selected: selRel,
              onToggle: toggleRelation,
              onChoice: chooseRelation,
              choices,
              filter: filterRel,
              t,
            })
          ),
        tab === 2 && h(MappingTable, { mapping: preview.mapping, t }),
        tab === 3 &&
          h(
            mui.Box,
            null,
            h(
              mui.Typography,
              { variant: "body2", color: "text.secondary", sx: { mb: 1 } },
              t("page.views.help")
            ),
            h(ViewsTable, {
              rows: preview.views || [],
              selected: selViews,
              onToggle: toggle(setSelViews),
              t,
            })
          )
      )
  );
}

const routeLang = bundleLang(appLocale());

window.TurboEA.register(KEY, {
  key: KEY,
  sdkVersion: "1.48",
  routes: [
    {
      id: "archimate-import",
      path: "/ext/" + KEY + "/import",
      label: translate(BUNDLES[routeLang], "route.label"),
      icon: "upload_file",
      permission: "ext." + KEY + ".import",
      navGroup: "admin",
      component: ArchimateImportPage,
    },
  ],
});
