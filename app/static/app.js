/* global CDSS_FIXTURES */
(function () {
  "use strict";

  var FIX = window.CDSS_FIXTURES || { catalog: { drugs: [], conditions: [] }, rules: [], scenarios: [] };
  var DEMO = new URLSearchParams(window.location.search).get("demo") === "1";
  var NAMESPACE = (FIX && FIX.namespace) || "http://www.semanticweb.org/cdss/ontology#";
  var VALID_STATUS = new Set(["UNSAFE", "CAUTION", "SAFE"]);
  var SEVERITY_ORDER = { CONTRAINDICATED: 0, WARNING: 1, INFO: 2 };

  var STATUS_META = {
    UNSAFE: {
      label: "Tidak aman",
      sub: "Ada kontraindikasi yang perlu diselesaikan sebelum resep diberikan.",
      cls: "status--unsafe",
      icon: "unsafe"
    },
    CAUTION: {
      label: "Perlu perhatian",
      sub: "Ada peringatan; tinjau dosis, pemantauan, atau alternatif sebelum menyerahkan resep.",
      cls: "status--caution",
      icon: "caution"
    },
    SAFE: {
      label: "Aman",
      sub: "Tidak ada aturan yang terpicu untuk kombinasi dan data yang diberikan.",
      cls: "status--safe",
      icon: "safe"
    }
  };

  var SEVERITY_META = {
    CONTRAINDICATED: { label: "Kontraindikasi", cls: "contraindicated", badge: "severity--contraindicated" },
    WARNING: { label: "Peringatan", cls: "warning", badge: "severity--warning" },
    INFO: { label: "Informasi", cls: "info", badge: "severity--info" }
  };

  var VERDICT_META = {
    SAFE: { label: "Aman", cls: "verdict--safe" },
    SAFE_WITH_NOTE: { label: "Aman dengan catatan", cls: "verdict--safe-note" },
    REJECTED: { label: "Ditolak", cls: "verdict--rejected" }
  };

  var ICONS = {
    unsafe: '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M8.2 3h7.6L21 8.2v7.6L15.8 21H8.2L3 15.8V8.2L8.2 3Z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="m9 9 6 6M15 9l-6 6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
    caution: '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M12 3 2.8 20h18.4L12 3Z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M12 9v5M12 17.2v.1" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
    safe: '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M12 3 5.5 6v5.1c0 4.2 2.7 7.9 6.5 9.7 3.8-1.8 6.5-5.5 6.5-9.7V6L12 3Z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="m8.8 11.8 2.2 2.3 4.4-4.7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    alert: '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M12 3 2.8 20h18.4L12 3Z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M12 9v5M12 17.2v.1" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
    info: '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="8.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M12 11v5M12 8.1v.1" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>'
  };

  var SAMPLES = [
    {
      label: "25 triple",
      query:
        "PREFIX : <" + NAMESPACE + ">\n" +
        "SELECT ?s ?p ?o\nWHERE { ?s ?p ?o }\nLIMIT 25"
    },
    {
      label: "Pasien & obat",
      query:
        "PREFIX : <" + NAMESPACE + ">\n" +
        "SELECT ?pasien ?obat ?kondisi\nWHERE {\n" +
        "  ?pasien :hasDrug ?obat .\n" +
        "  OPTIONAL { ?pasien :hasCondition ?kondisi }\n" +
        "}\nLIMIT 50"
    },
    {
      label: "Pasien & eGFR",
      query:
        "PREFIX : <" + NAMESPACE + ">\n" +
        "SELECT ?pasien ?kondisi ?egfr\nWHERE {\n" +
        "  ?pasien :hasCondition ?kondisi .\n" +
        "  OPTIONAL { ?pasien :hasEGFR ?egfr }\n" +
        "}\nLIMIT 50"
    }
  ];

  var state = {
    demo: DEMO,
    tab: "check",
    conditions: [],
    drugs: [],
    catalog: { drugs: [], conditions: [] },
    catalogSource: "loading",
    rules: [],
    rulesLoaded: false,
    rulesLoading: false,
    rulesError: null,
    loading: false,
    requestSeq: 0,
    lastPayload: null
  };

  var els = {};
  var initialResultHTML = "";

  /* ------------------------------------------------------------- helpers */

  function $(selector, root) {
    return (root || document).querySelector(selector);
  }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function iconEl(name) {
    var wrapper = document.createElement("span");
    wrapper.innerHTML = ICONS[name] || ICONS.info;
    return wrapper.firstElementChild;
  }

  function clone(value) {
    return JSON.parse(JSON.stringify(value));
  }

  function sameName(a, b) {
    return String(a || "").toLowerCase() === String(b || "").toLowerCase();
  }

  function formatDrug(value) {
    if (typeof value === "string") return value;
    if (value && typeof value === "object") {
      return String(value.id || value.name || value.label || value.drug || "");
    }
    return String(value === undefined || value === null ? "" : value);
  }

  function ApiError(status, data) {
    this.name = "ApiError";
    this.status = status;
    this.data = data;
    this.message = "HTTP " + status;
  }
  ApiError.prototype = Object.create(Error.prototype);

  /* --------------------------------------------------------------- API */

  function apiFetch(path, options, timeout) {
    var opts = options || {};
    var controller = new AbortController();
    var timer = window.setTimeout(function () { controller.abort(); }, timeout || 15000);
    return fetch("/api" + path, {
      method: opts.method || "GET",
      headers: Object.assign({ "Content-Type": "application/json" }, opts.headers || {}),
      body: opts.body,
      signal: controller.signal
    }).then(function (response) {
      return response.text().then(function (text) {
        var data = text;
        try { data = text ? JSON.parse(text) : null; } catch (error) { /* keep raw text */ }
        if (!response.ok) throw new ApiError(response.status, data);
        return data;
      });
    }).finally(function () {
      window.clearTimeout(timer);
    });
  }

  function setApiStatus(mode, text) {
    if (!els.apiStatus) return;
    els.apiStatus.dataset.mode = mode;
    els.apiStatusText.textContent = text;
  }

  /* ------------------------------------------------------------- catalog */

  function normalizeItems(raw) {
    if (Array.isArray(raw)) {
      if (raw.every(function (item) { return typeof item === "string"; })) {
        return raw.map(function (id) { return { id: id, label: id, group: null }; });
      }
      var list = raw.map(function (item) {
        if (typeof item === "string") return { id: item, label: item, group: null };
        if (!item || typeof item !== "object") return null;
        var id = item.id || item.name || item.label || item.value;
        if (typeof id !== "string" || !id.trim()) return null;
        return {
          id: id.trim(),
          label: String(item.label || item.name || id),
          group: item.group || item["class"] || item.category || null
        };
      }).filter(Boolean);
      return dedupe(list);
    }
    if (raw && typeof raw === "object") {
      if (Array.isArray(raw.items)) return normalizeItems(raw.items);
      var grouped = [];
      Object.keys(raw).forEach(function (group) {
        normalizeItems(raw[group]).forEach(function (item) {
          grouped.push({ id: item.id, label: item.label, group: item.group || group });
        });
      });
      return dedupe(grouped);
    }
    return [];
  }

  function dedupe(items) {
    var seen = new Set();
    return items.filter(function (item) {
      var key = String(item.id).toLowerCase();
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  }

  function normalizeCatalog(raw) {
    var root = raw && typeof raw === "object" && raw.catalog ? raw.catalog : (raw || {});
    return {
      drugs: normalizeItems(root.drugs || root.drug || []),
      conditions: normalizeItems(root.conditions || root.condition || [])
    };
  }

  function normalizeRules(raw) {
    var list;
    if (Array.isArray(raw)) {
      list = raw;
    } else if (raw && (Array.isArray(raw.rules) || Array.isArray(raw.items))) {
      list = raw.rules || raw.items;
    } else if (raw && typeof raw === "object") {
      // Also accept a mapping such as {"R1": {...}, "R2": {...}}.
      list = Object.keys(raw).map(function (key) {
        var value = raw[key];
        if (value && typeof value === "object") return Object.assign({ id: key }, value);
        return { id: key, title: String(value || key) };
      });
    } else {
      list = [];
    }
    return list.map(function (item) {
      if (typeof item === "string") {
        return { id: item, title: item, severity: null, description: "", source: "" };
      }
      if (!item || typeof item !== "object") return null;
      var id = item.id || item.rule || item.name;
      if (typeof id !== "string" || !id.trim()) return null;
      return {
        id: id.trim(),
        title: String(item.title || item.name || id),
        severity: item.severity ? String(item.severity).toUpperCase() : null,
        description: String(item.description || item.rationale || item.text || ""),
        source: String(item.source || item.reference || "")
      };
    }).filter(Boolean);
  }

  function findCatalogItem(kind, value) {
    var needle = String(value).trim().toLowerCase();
    return state.catalog[kind].find(function (item) {
      return item.id.toLowerCase() === needle || String(item.label).toLowerCase() === needle;
    }) || null;
  }

  function fillDatalist(list, items) {
    list.replaceChildren();
    items.forEach(function (item) {
      var option = document.createElement("option");
      option.value = item.id;
      if (item.group) option.label = item.group;
      list.append(option);
    });
  }

  function renderCatalog() {
    fillDatalist(els.conditionsList, state.catalog.conditions);
    fillDatalist(els.drugsList, state.catalog.drugs);
    renderCatalogPeek("conditions");
    renderCatalogPeek("drugs");
    renderKnowledgeCatalog();
  }

  function renderCatalogPeek(kind) {
    var container = kind === "conditions" ? els.conditionsCatalog : els.drugsCatalog;
    container.replaceChildren();
    var items = state.catalog[kind];
    if (!items.length) {
      container.append(el("span", "field-help", state.catalogSource === "loading"
        ? "Memuat katalog…"
        : "Katalog belum tersedia. Ketik ID secara manual."));
      return;
    }
    items.forEach(function (item) {
      var button = el("button", "chip", item.id);
      button.type = "button";
      button.dataset.addKind = kind;
      button.dataset.value = item.id;
      button.title = item.group ? item.label + " · " + item.group : item.label;
      button.disabled = state[kind].some(function (value) { return sameName(value, item.id); });
      container.append(button);
    });
  }

  function renderKnowledgeCatalog() {
    var root = els.knowledgeCatalog;
    if (!root) return;
    root.replaceChildren();

    if (!state.catalog.drugs.length && !state.catalog.conditions.length) {
      root.append(el("div", "empty-inline",
        state.catalogSource === "loading" ? "Memuat katalog…" : "Katalog belum tersedia dari API."));
      return;
    }

    if (state.catalogSource === "fixture") {
      var note = el("div", "callout callout--warn");
      note.append(el("p", null, "Katalog contoh dipakai karena GET /api/catalog belum aktif. Katalog ini bukan sumber kebenaran."));
      root.append(note);
    }

    var drugGroups = new Map();
    state.catalog.drugs.forEach(function (item) {
      var key = item.group || "Obat";
      if (!drugGroups.has(key)) drugGroups.set(key, []);
      drugGroups.get(key).push(item);
    });
    drugGroups.forEach(function (items, group) {
      var heading = group === "Obat" ? "Obat" : "Obat · " + group;
      root.append(catalogGroup(heading, items));
    });
    if (state.catalog.conditions.length) {
      root.append(catalogGroup("Kondisi", state.catalog.conditions));
    }
  }

  function catalogGroup(title, items) {
    var group = el("div", "knowledge-group");
    group.append(el("h3", null, title + " (" + items.length + ")"));
    var cloud = el("div", "chip-cloud");
    items.forEach(function (item) {
      var chip = el("span", "chip chip--static", item.id);
      chip.title = item.label;
      cloud.append(chip);
    });
    group.append(cloud);
    return group;
  }

  /* -------------------------------------------------------------- tokens */

  function renderTokens(kind) {
    var container = kind === "conditions" ? els.conditionsTokens : els.drugsTokens;
    container.replaceChildren();
    state[kind].forEach(function (value) {
      var token = el("span", "token");
      token.append(el("span", "token-label", value));
      var remove = el("button", "token-remove", "×");
      remove.type = "button";
      remove.setAttribute("aria-label", "Hapus " + value);
      remove.dataset.removeKind = kind;
      remove.dataset.value = value;
      token.append(remove);
      container.append(token);
    });
  }

  function showTokenError(kind, message) {
    var box = kind === "conditions" ? els.conditionsError : els.drugsError;
    box.textContent = message;
    box.hidden = false;
    var input = kind === "conditions" ? els.conditionsInput : els.drugsInput;
    input.setAttribute("aria-invalid", "true");
  }

  function clearTokenError(kind) {
    var box = kind === "conditions" ? els.conditionsError : els.drugsError;
    box.textContent = "";
    box.hidden = true;
    var input = kind === "conditions" ? els.conditionsInput : els.drugsInput;
    input.removeAttribute("aria-invalid");
  }

  function addToken(kind, rawValue) {
    var pieces = String(rawValue).split(",").map(function (part) { return part.trim(); }).filter(Boolean);
    if (!pieces.length) return;
    var added = false;
    pieces.forEach(function (piece) {
      var found = findCatalogItem(kind, piece);
      var strict = state.catalogSource === "api" || state.catalogSource === "demo";
      if (!found && strict) {
        showTokenError(kind, '"' + piece + '" tidak ada di katalog ' +
          (kind === "drugs" ? "obat" : "kondisi") + ". Pilih dari daftar.");
        return;
      }
      var value = found ? found.id : piece;
      if (state[kind].some(function (existing) { return sameName(existing, value); })) return;
      state[kind].push(value);
      added = true;
    });
    if (added) {
      clearTokenError(kind);
      renderTokens(kind);
      renderCatalogPeek(kind);
    }
    var input = kind === "conditions" ? els.conditionsInput : els.drugsInput;
    input.value = "";
    input.focus();
  }

  function removeToken(kind, value) {
    state[kind] = state[kind].filter(function (item) { return item !== value; });
    renderTokens(kind);
    renderCatalogPeek(kind);
    clearTokenError(kind);
  }

  /* ---------------------------------------------------------------- form */

  function clearFormError() {
    els.formError.textContent = "";
    els.formError.hidden = true;
  }

  function showFormError(message, focusElement) {
    els.formError.textContent = message;
    els.formError.hidden = false;
    if (focusElement) focusElement.focus();
  }

  function parseLab(input, label) {
    var raw = input.value.trim();
    if (!raw) return null;
    var normalized = raw.replace(",", ".");
    if (!/^\d*\.?\d+$/.test(normalized)) {
      throw { field: input, message: label + " harus berupa angka (titik atau koma desimal), atau dikosongkan." };
    }
    var number = Number(normalized);
    if (!Number.isFinite(number) || number < 0) {
      throw { field: input, message: label + " tidak boleh negatif." };
    }
    return number;
  }

  function buildPayload() {
    clearFormError();
    if (!state.drugs.length) {
      throw { field: els.drugsInput, message: "Tambahkan minimal satu obat sebelum memeriksa resep." };
    }
    return {
      conditions: state.conditions.slice(),
      drugs: state.drugs.slice(),
      egfr: parseLab(els.egfrInput, "eGFR"),
      alt: parseLab(els.altInput, "ALT")
    };
  }

  function handleSubmit(event) {
    if (event) event.preventDefault();
    if (state.loading) return;
    clearFormError();
    clearTokenError("conditions");
    clearTokenError("drugs");

    var payload;
    try {
      payload = buildPayload();
    } catch (error) {
      showFormError(error.message || "Periksa kembali input.", error.field);
      return;
    }

    state.lastPayload = payload;
    state.loading = true;
    var seq = ++state.requestSeq;
    setLoading(true);

    var request = state.demo ? demoEvaluate(payload) : apiFetch("/evaluate", {
      method: "POST",
      body: JSON.stringify(payload)
    }, 25000);

    request.then(function (data) {
      if (seq !== state.requestSeq) return;
      if (!isValidResponse(data)) {
        throw new ApiError(502, { detail: "Respons API tidak sesuai Kontrak 2." });
      }
      renderResult(data, payload);
      if (!state.demo) setApiStatus("online", "API terhubung");
    }).catch(function (error) {
      if (seq !== state.requestSeq) return;
      if (error && error.name === "AbortError") {
        renderError({ message: "Permintaan melebihi batas waktu." }, payload, 0);
        return;
      }
      var status = error instanceof ApiError ? error.status : 0;
      if (!state.demo) {
        if (status === 0) setApiStatus("offline", "API tidak terjangkau");
        else setApiStatus("online", "API terhubung");
      }
      renderError(error, payload, status);
    }).finally(function () {
      if (seq !== state.requestSeq) return;
      state.loading = false;
      setLoading(false);
    });
  }

  function isValidResponse(data) {
    return Boolean(data) && typeof data === "object" &&
      VALID_STATUS.has(data.status) &&
      Array.isArray(data.alerts) &&
      Array.isArray(data.alternatives) &&
      Array.isArray(data.missing_data);
  }

  function setLoading(loading) {
    els.result.setAttribute("aria-busy", loading ? "true" : "false");
    els.submitBtn.disabled = loading;
    els.submitLabel.textContent = loading ? "Memeriksa…" : "Periksa resep";
    els.spinner.hidden = !loading;

    if (!loading) return;
    els.result.replaceChildren();
    var card = el("div", "loading-card");
    card.append(el("div", "skeleton skeleton--title"));
    card.append(el("div", "skeleton skeleton--line"));
    card.append(el("div", "skeleton skeleton--line skeleton--short"));
    card.append(el("div", "skeleton skeleton--block"));
    card.append(el("p", "loading-label", "Menjalankan aturan klinis dan menyusun alternatif…"));
    els.result.append(card);
  }

  /* --------------------------------------------------------------- demo */

  function setupDemoPatients() {
    var list = els.demoPatientList;
    if (!list) return;
    list.replaceChildren();
    (FIX.demoPatients || []).forEach(function (patient) {
      var button = el("button", "chip", patient.label);
      button.type = "button";
      button.dataset.patient = patient.id;
      button.title = patient.description || patient.label;
      list.append(button);
    });
  }

  function applyDemoPatient(id) {
    var patient = (FIX.demoPatients || []).find(function (item) { return item.id === id; });
    if (!patient || state.loading) return;
    state.conditions = patient.input.conditions.slice();
    state.drugs = patient.input.drugs.slice();
    els.egfrInput.value = patient.input.egfr === null ? "" : String(patient.input.egfr);
    els.altInput.value = patient.input.alt === null ? "" : String(patient.input.alt);
    clearFormError();
    clearTokenError("conditions");
    clearTokenError("drugs");
    renderTokens("conditions");
    renderTokens("drugs");
    renderCatalogPeek("conditions");
    renderCatalogPeek("drugs");
    els.result.innerHTML = initialResultHTML;
    if (els.demoPatientHint) {
      els.demoPatientHint.textContent = patient.label + " dimuat. Tekan Periksa resep untuk mengevaluasi.";
      els.demoPatientHint.hidden = false;
    }
    els.submitBtn.focus();
  }

  function setupDemo() {
    state.demo = true;
    state.catalog = normalizeCatalog(FIX.catalog || {});
    state.catalogSource = "demo";
    state.rules = normalizeRules(FIX.rules || []);
    state.rulesLoaded = true;
    els.demoBanner.hidden = false;
    els.demoScenarios.hidden = false;
    setApiStatus("demo", "Demo statis");
    renderCatalog();
    renderTokens("conditions");
    renderTokens("drugs");

    var list = els.demoScenarioList;
    list.replaceChildren();
    (FIX.scenarios || []).forEach(function (scenario) {
      var button = el("button", "chip", scenario.label);
      button.type = "button";
      button.dataset.scenario = scenario.id;
      button.title = scenario.description || scenario.label;
      list.append(button);
    });
  }

  function applyScenario(id) {
    var scenario = (FIX.scenarios || []).find(function (item) { return item.id === id; });
    if (!scenario || state.loading) return;
    state.conditions = scenario.input.conditions.slice();
    state.drugs = scenario.input.drugs.slice();
    els.egfrInput.value = scenario.input.egfr === null ? "" : String(scenario.input.egfr);
    els.altInput.value = scenario.input.alt === null ? "" : String(scenario.input.alt);
    clearFormError();
    clearTokenError("conditions");
    clearTokenError("drugs");
    renderTokens("conditions");
    renderTokens("drugs");
    renderCatalogPeek("conditions");
    renderCatalogPeek("drugs");
    els.rxForm.requestSubmit();
  }

  function demoEvaluate(payload) {
    return new Promise(function (resolve, reject) {
      var match = (FIX.scenarios || []).find(function (scenario) {
        return sameInput(scenario.input, payload);
      });
      window.setTimeout(function () {
        if (!match) {
          var error = new Error("Skenario tidak tersedia dalam mode demo.");
          error.code = "DEMO_MISS";
          reject(error);
          return;
        }
        resolve(clone(match.response));
      }, 450);
    });
  }

  function sameInput(a, b) {
    if (!a || !b) return false;
    var conditionsA = (a.conditions || []).map(String).sort();
    var conditionsB = (b.conditions || []).map(String).sort();
    var drugsA = (a.drugs || []).map(String).sort();
    var drugsB = (b.drugs || []).map(String).sort();
    if (conditionsA.join("|") !== conditionsB.join("|")) return false;
    if (drugsA.join("|") !== drugsB.join("|")) return false;
    return a.egfr === b.egfr && a.alt === b.alt;
  }

  /* ------------------------------------------------------------- result */

  function describeStatus(data) {
    var meta = STATUS_META[data.status];
    var base = meta ? meta.sub : "Status tidak dikenali.";
    if (data.status === "SAFE") {
      if (data.alerts.length && data.missing_data.length) {
        return "Hanya alert informasi yang muncul; sebagian data belum lengkap.";
      }
      if (data.alerts.length) {
        return "Tidak ada peringatan atau kontraindikasi; hanya alert informasi yang ditampilkan.";
      }
      if (data.missing_data.length) {
        return "Tidak ada aturan yang terpicu, tetapi sebagian data belum lengkap.";
      }
    }
    return base;
  }

  function formatMissing(item) {
    var labels = { egfr: "eGFR", alt: "ALT", conditions: "Kondisi", drugs: "Obat" };
    if (typeof item === "string") {
      return labels[item] || item;
    }
    if (item && typeof item === "object") {
      var field = item.field || item.name || item.key;
      var message = item.message || item.label || item.reason;
      if (field && message) return (labels[field] || field) + ": " + message;
      if (field) return labels[field] || field;
      if (message) return String(message);
      return JSON.stringify(item);
    }
    return String(item);
  }

  function severityMeta(severity) {
    return SEVERITY_META[severity] || { label: severity || "Alert", cls: "info", badge: "severity--info" };
  }

  function ruleTitle(id) {
    var rule = state.rules.find(function (item) { return item.id === id; });
    return rule ? rule.title : "";
  }

  function ruleNote(id) {
    var title = ruleTitle(id);
    return title ? id + " — " + title : String(id);
  }

  function alertCard(alert) {
    var severity = severityMeta(alert.severity);
    var card = el("article", "alert alert--" + severity.cls);
    var top = el("div", "alert-top");
    top.append(el("span", "rule-badge", alert.rule || "R?"));
    top.append(el("span", "severity-badge " + severity.badge, severity.label));
    var drugs = Array.isArray(alert.drugs) ? alert.drugs : [];
    if (drugs.length) {
      var chips = el("span", "alert-drugs");
      drugs.forEach(function (drug) {
        chips.append(el("span", "chip", formatDrug(drug)));
      });
      top.append(chips);
    }
    card.append(top);
    card.append(el("h3", "alert-title", alert.title || ruleTitle(alert.rule) || "Alert klinis"));
    if (alert.rationale) card.append(el("p", "alert-rationale", alert.rationale));
    if (alert.source) {
      var details = document.createElement("details");
      details.className = "source-details";
      details.append(el("summary", null, "Lihat sumber"));
      details.append(el("p", "source-text", alert.source));
      card.append(details);
    }
    return card;
  }

  function renderMissing(data) {
    var banner = el("section", "missing-banner");
    var title = el("p", "missing-title");
    title.append(iconEl("alert"));
    title.append(document.createTextNode(" Data belum lengkap"));
    banner.append(title);
    banner.append(el("p", "missing-note", "Hasil mungkin belum lengkap. Lengkapi data lalu periksa ulang."));
    var list = el("ul", "missing-list");
    data.missing_data.forEach(function (item) {
      list.append(el("li", null, formatMissing(item)));
    });
    banner.append(list);
    return banner;
  }

  function renderAlerts(data) {
    var block = el("section", "result-block");
    var title = el("h2", "section-title");
    title.append(document.createTextNode("Peringatan"));
    title.append(el("span", "count", "(" + data.alerts.length + ")"));
    block.append(title);

    var list = el("div", "alert-list");
    data.alerts.slice().sort(function (a, b) {
      var left = SEVERITY_ORDER[a.severity] === undefined ? 9 : SEVERITY_ORDER[a.severity];
      var right = SEVERITY_ORDER[b.severity] === undefined ? 9 : SEVERITY_ORDER[b.severity];
      if (left !== right) return left - right;
      return String(a.rule || "").localeCompare(String(b.rule || ""), undefined, { numeric: true });
    }).forEach(function (alert) {
      list.append(alertCard(alert));
    });
    block.append(list);
    return block;
  }

  function renderAlternatives(data) {
    var groups = Array.isArray(data.alternatives) ? data.alternatives : [];
    if (!groups.length) {
      if (!data.alerts.length) return null;
      var empty = el("section", "result-block");
      empty.append(el("h2", "section-title", "Saran alternatif"));
      empty.append(el("div", "empty-inline", "Tidak ada alternatif dalam kelompok terapi yang sama untuk kombinasi ini."));
      return empty;
    }

    var block = el("section", "result-block");
    var title = el("h2", "section-title");
    title.append(document.createTextNode("Saran alternatif"));
    title.append(el("span", "count", "(simulasi substitusi)"));
    block.append(title);

    var wrap = el("div", "alternatives");
    groups.forEach(function (group) {
      var card = el("div", "alt-group");
      var head = el("div", "alt-head");
      head.append(el("h4", null, "Pengganti " + formatDrug(group.replaces)));
      card.append(head);

      var candidates = Array.isArray(group.candidates) ? group.candidates : [];
      if (!candidates.length) {
        card.append(el("div", "empty-inline", "Tidak ada kandidat untuk obat ini."));
      } else {
        var list = el("ul", "alt-list");
        candidates.forEach(function (candidate) {
          var verdict = VERDICT_META[candidate.verdict] || { label: String(candidate.verdict || "?"), cls: "" };
          var row = el("li", "alt-candidate");
          var body = el("div", "alt-drug");
          body.append(el("strong", null, formatDrug(candidate.drug)));
          if (Array.isArray(candidate.notes) && candidate.notes.length) {
            var notes = el("div", "alt-notes");
            candidate.notes.forEach(function (note) {
              notes.append(el("span", "note-item", ruleNote(note)));
            });
            body.append(notes);
          }
          row.append(body);
          row.append(el("span", "verdict " + verdict.cls, verdict.label));
          list.append(row);
        });
        card.append(list);
      }

      // Backend baru mengirim remaining_alerts per grup; fallback untuk
      // respons lama yang belum menyertakannya.
      var remaining = Array.isArray(group.remaining_alerts)
        ? group.remaining_alerts
        : data.alerts.filter(function (alert) {
            var drugs = Array.isArray(alert.drugs) ? alert.drugs.map(formatDrug) : [];
            return !drugs.some(function (drug) { return sameName(drug, group.replaces); });
          }).map(function (alert) {
            return { rule: alert.rule, drugs: alert.drugs || [] };
          });
      if (remaining.length) {
        var callout = el("div", "callout callout--warn");
        var summary = remaining.map(function (alert) {
          var drugs = Array.isArray(alert.drugs) ? alert.drugs.map(formatDrug).join(", ") : "";
          return (alert.rule || "?") + (drugs ? " (" + drugs + ")" : "");
        }).join(", ");
        var lead = data.status !== "SAFE"
          ? "Mengganti " + formatDrug(group.replaces) + " belum membuat seluruh resep aman. "
          : "Mengganti " + formatDrug(group.replaces) + " masih menyisakan alert lain. ";
        callout.append(el("p", null, lead + "Alert lain yang masih berlaku: " + summary + "."));
        card.append(callout);
      }

      wrap.append(card);
    });
    block.append(wrap);
    return block;
  }

  function renderResult(data, payload) {
    void payload;
    var meta = STATUS_META[data.status];
    els.result.replaceChildren();
    var stack = el("div", "result-stack");

    var card = el("section", "status-card " + meta.cls);
    card.setAttribute("aria-label", "Status resep: " + data.status);
    var top = el("div", "status-top");
    var icon = el("div", "status-icon");
    icon.append(iconEl(meta.icon));
    top.append(icon);

    var body = el("div", "status-body");
    body.append(el("p", "status-kicker", "Status resep · " + data.status));
    body.append(el("h2", "status-title", meta.label));
    body.append(el("p", "status-sub", describeStatus(data)));

    var counts = { CONTRAINDICATED: 0, WARNING: 0, INFO: 0 };
    data.alerts.forEach(function (alert) {
      if (counts[alert.severity] !== undefined) counts[alert.severity] += 1;
    });
    var pills = [];
    if (counts.CONTRAINDICATED) pills.push(counts.CONTRAINDICATED + " kontraindikasi");
    if (counts.WARNING) pills.push(counts.WARNING + " peringatan");
    if (counts.INFO) pills.push(counts.INFO + " informasi");
    if (data.missing_data.length) pills.push(data.missing_data.length + " data hilang");
    if (!pills.length) pills.push("Tidak ada alert");

    var countRow = el("div", "status-counts");
    pills.forEach(function (text) { countRow.append(el("span", "count-pill", text)); });
    body.append(countRow);
    top.append(body);
    card.append(top);
    stack.append(card);

    if (data.missing_data.length) stack.append(renderMissing(data));
    if (data.alerts.length) stack.append(renderAlerts(data));
    var alternatives = renderAlternatives(data);
    if (alternatives) stack.append(alternatives);

    stack.append(el("p", "result-disclaimer",
      "Saran alternatif adalah simulasi dalam kelompok terapi yang sama, bukan resep pengganti. " +
      "Keputusan akhir tetap pada klinisi."));

    els.result.append(stack);
    scrollToResult();
  }

  function extractErrorDetails(data) {
    if (!data) return [];
    if (typeof data === "string") return [data];
    var detail = data.detail !== undefined ? data.detail : (data.errors !== undefined ? data.errors : data);
    if (Array.isArray(detail)) {
      return detail.map(function (item) {
        if (typeof item === "string") return item;
        if (item && typeof item === "object") {
          var loc = Array.isArray(item.loc) ? item.loc.filter(function (part) { return part !== "body"; }).join(".") : "";
          var message = item.msg || item.message || JSON.stringify(item);
          return loc ? loc + ": " + message : String(message);
        }
        return String(item);
      });
    }
    if (typeof detail === "string") return [detail];
    if (detail && typeof detail === "object") {
      var message = detail.message || detail.msg;
      if (message) return [String(message)];
    }
    return [];
  }

  function renderError(error, payload, status) {
    void payload;
    els.result.replaceChildren();
    var card = el("div", "error-card");
    var title = "Pemeriksaan gagal";
    var message = "Terjadi kesalahan saat memanggil API.";
    var details = [];

    if (error && error.code === "DEMO_MISS") {
      title = "Skenario tidak ada di mode demo";
      message = "Mode demo hanya berisi beberapa respons statis. Pilih salah satu skenario di atas, " +
        "atau jalankan backend dan buka halaman tanpa ?demo=1.";
    } else if (status === 422) {
      title = "Input ditolak (HTTP 422)";
      message = "API menolak input. Periksa ID kondisi/obat dan nilai laboratorium.";
      details = extractErrorDetails(error && error.data);
    } else if (status === 0) {
      title = "Tidak dapat menghubungi API";
      message = "Pastikan backend berjalan dan halaman dibuka dari server yang sama. " +
        "Untuk sekadar melihat tampilan, gunakan mode demo ?demo=1.";
    } else if (status === 502) {
      title = "Respons API tidak sesuai kontrak";
      message = "Backend merespons, tetapi bentuk JSON tidak memuat status, alerts, alternatives, dan missing_data.";
    } else if (status >= 500) {
      title = "Kesalahan server (HTTP " + status + ")";
      message = "Backend mengalami error. Coba lagi atau periksa log server.";
      details = extractErrorDetails(error && error.data);
    } else if (status) {
      title = "Permintaan ditolak (HTTP " + status + ")";
      details = extractErrorDetails(error && error.data);
    } else {
      message = (error && error.message) || message;
    }

    card.append(el("h2", null, title));
    card.append(el("p", null, message));
    if (details.length) {
      var list = el("ul", "error-list");
      details.forEach(function (detailText) { list.append(el("li", null, detailText)); });
      card.append(list);
    }
    var actions = el("div", "error-actions");
    if (error && error.code !== "DEMO_MISS") {
      var retry = el("button", "btn btn-primary", "Coba lagi");
      retry.type = "button";
      retry.addEventListener("click", function () { els.rxForm.requestSubmit(); });
      actions.append(retry);
    }
    var reset = el("button", "btn btn-ghost", "Reset form");
    reset.type = "button";
    reset.addEventListener("click", resetForm);
    actions.append(reset);
    card.append(actions);
    els.result.append(card);
    scrollToResult();
  }

  function scrollToResult() {
    if (!window.matchMedia("(max-width: 980px)").matches) return;
    var behavior = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";
    window.setTimeout(function () {
      els.result.scrollIntoView({ behavior: behavior, block: "start" });
    }, 60);
  }

  function resetForm() {
    state.requestSeq += 1;
    state.loading = false;
    state.lastPayload = null;
    state.conditions = [];
    state.drugs = [];
    els.egfrInput.value = "";
    els.altInput.value = "";
    clearFormError();
    clearTokenError("conditions");
    clearTokenError("drugs");
    renderTokens("conditions");
    renderTokens("drugs");
    renderCatalogPeek("conditions");
    renderCatalogPeek("drugs");
    els.result.innerHTML = initialResultHTML;
    els.result.setAttribute("aria-busy", "false");
    setLoading(false);
    els.conditionsInput.focus();
  }

  /* ----------------------------------------------------------- knowledge */

  function renderRules() {
    var root = els.rulesContent;
    root.replaceChildren();
    if (!state.rules.length) {
      root.append(el("div", "empty-inline", "Daftar aturan belum tersedia."));
      return;
    }
    state.rules.forEach(function (rule) {
      var row = el("div", "rule-row");
      row.append(el("span", "rule-badge", rule.id));

      var body = el("div");
      body.append(el("h3", null, rule.title));
      if (rule.description) body.append(el("p", null, rule.description));
      if (rule.source) {
        var details = document.createElement("details");
        details.className = "source-details";
        details.append(el("summary", null, "Sumber"));
        details.append(el("p", "source-text", rule.source));
        body.append(details);
      }
      row.append(body);

      var meta = SEVERITY_META[rule.severity];
      if (meta) row.append(el("span", "severity-badge rule-sev " + meta.badge, meta.label));
      root.append(row);
    });
  }

  function loadRules(options) {
    var opts = options || {};
    if (state.rulesLoading) return Promise.resolve();
    if (state.rulesLoaded && !opts.force) { renderRules(); return Promise.resolve(); }

    state.rulesLoading = true;
    state.rulesError = null;
    if (!opts.silent) {
      els.rulesStatus.hidden = false;
      els.rulesStatus.className = "inline-status";
      els.rulesStatus.textContent = "Memuat aturan…";
    }

    var promise;
    if (state.demo) {
      state.rules = normalizeRules(FIX.rules || []);
      state.rulesLoaded = true;
      promise = Promise.resolve();
    } else {
      promise = apiFetch("/rules", {}, 8000).then(function (raw) {
        state.rules = normalizeRules(raw);
        if (!state.rules.length) throw new Error("Daftar aturan kosong.");
        state.rulesLoaded = true;
      });
    }

    return promise.then(function () {
      els.rulesStatus.hidden = true;
      renderRules();
      if (!state.demo) setApiStatus("online", "API terhubung");
    }).catch(function (error) {
      state.rulesLoaded = false;
      state.rulesError = error;
      els.rulesStatus.hidden = false;
      els.rulesStatus.className = "inline-status inline-status--error";
      els.rulesStatus.textContent = "Aturan belum dapat dimuat: " +
        (error instanceof ApiError ? "HTTP " + error.status : (error.message || "error jaringan"));
      els.rulesContent.replaceChildren();
      els.rulesContent.append(el("div", "empty-inline", "Tekan “Muat ulang” setelah backend aktif."));
    }).finally(function () {
      state.rulesLoading = false;
    });
  }

  function ensureKnowledge() {
    renderKnowledgeCatalog();
    if (state.rulesLoaded) {
      els.rulesStatus.hidden = true;
      renderRules();
      return;
    }
    if (state.rulesError) {
      els.rulesStatus.hidden = false;
      els.rulesStatus.className = "inline-status inline-status--error";
      els.rulesStatus.textContent = "Aturan belum dapat dimuat.";
      return;
    }
    loadRules();
  }

  function normalizeSparql(raw) {
    if (raw && raw.head && raw.results && Array.isArray(raw.results.bindings)) {
      var vars = Array.isArray(raw.head.vars) ? raw.head.vars.map(String) : [];
      return {
        columns: vars,
        rows: raw.results.bindings.map(function (binding) {
          return vars.map(function (name) {
            var cell = binding ? binding[name] : null;
            return cell && cell.value !== undefined ? String(cell.value) : "";
          });
        })
      };
    }
    if (raw && Array.isArray(raw.columns) && Array.isArray(raw.rows)) {
      var columns = raw.columns.map(String);
      return {
        columns: columns,
        rows: raw.rows.map(function (row) {
          if (Array.isArray(row)) return row.map(stringifyCell);
          return columns.map(function (name) { return stringifyCell(row ? row[name] : ""); });
        })
      };
    }
    var list = Array.isArray(raw) ? raw : (raw && Array.isArray(raw.results) ? raw.results : null);
    if (list) {
      if (!list.length) return { columns: [], rows: [] };
      if (list[0] && typeof list[0] === "object" && !Array.isArray(list[0])) {
        var keys = [];
        list.forEach(function (row) {
          Object.keys(row || {}).forEach(function (key) {
            if (keys.indexOf(key) === -1) keys.push(key);
          });
        });
        return {
          columns: keys,
          rows: list.map(function (row) {
            return keys.map(function (key) { return stringifyCell(row ? row[key] : ""); });
          })
        };
      }
    }
    return null;
  }

  function stringifyCell(value) {
    if (value === null || value === undefined) return "";
    if (typeof value === "object") {
      if (value.value !== undefined) return String(value.value);
      return JSON.stringify(value);
    }
    return String(value);
  }

  function renderSparqlResult(raw) {
    var output = els.sparqlOutput;
    output.replaceChildren();
    var table = normalizeSparql(raw);
    if (!table) {
      var rawDetails = document.createElement("details");
      rawDetails.open = true;
      rawDetails.append(el("summary", null, "JSON mentah"));
      var pre = el("pre", "raw-json");
      pre.textContent = JSON.stringify(raw, null, 2);
      rawDetails.append(pre);
      output.append(rawDetails);
      els.sparqlStatus.textContent = "Respons tidak dikenali sebagai tabel; JSON ditampilkan.";
      return;
    }

    if (!table.rows.length) {
      output.append(el("div", "empty-inline", "Query berhasil; tidak ada baris yang dikembalikan."));
      els.sparqlStatus.textContent = "0 baris";
      return;
    }

    var wrapper = el("div", "table-scroll");
    var tableEl = document.createElement("table");
    tableEl.append(el("caption", "sr-only", "Hasil query SPARQL"));
    var thead = document.createElement("thead");
    var headRow = document.createElement("tr");
    table.columns.forEach(function (column) { headRow.append(el("th", null, column)); });
    thead.append(headRow);
    tableEl.append(thead);
    var tbody = document.createElement("tbody");
    table.rows.forEach(function (row) {
      var tr = document.createElement("tr");
      row.forEach(function (cell) { tr.append(el("td", null, cell)); });
      tbody.append(tr);
    });
    tableEl.append(tbody);
    wrapper.append(tableEl);
    output.append(wrapper);

    var rawDetails = document.createElement("details");
    rawDetails.className = "source-details";
    rawDetails.append(el("summary", null, "JSON mentah"));
    var pre = el("pre", "raw-json");
    pre.textContent = JSON.stringify(raw, null, 2);
    rawDetails.append(pre);
    output.append(rawDetails);
    els.sparqlStatus.textContent = table.rows.length + " baris";
  }

  function runSparql() {
    var query = els.sparqlQuery.value.trim();
    if (!query) {
      els.sparqlStatus.textContent = "Query masih kosong.";
      els.sparqlStatus.className = "inline-status inline-status--error";
      return;
    }
    if (state.demo) {
      els.sparqlStatus.textContent = "Mode demo tidak menjalankan SPARQL. Jalankan backend untuk query nyata.";
      els.sparqlStatus.className = "inline-status inline-status--error";
      els.sparqlOutput.replaceChildren();
      return;
    }

    els.runSparqlBtn.disabled = true;
    els.sparqlStatus.className = "inline-status";
    els.sparqlStatus.textContent = "Menjalankan…";
    els.sparqlOutput.replaceChildren();

    apiFetch("/sparql", { method: "POST", body: JSON.stringify({ query: query }) }, 20000)
      .then(function (raw) {
        renderSparqlResult(raw);
        setApiStatus("online", "API terhubung");
      })
      .catch(function (error) {
        var details = error instanceof ApiError ? extractErrorDetails(error.data) : [];
        els.sparqlStatus.className = "inline-status inline-status--error";
        els.sparqlStatus.textContent = "Query gagal: " +
          (error instanceof ApiError ? "HTTP " + error.status : (error.message || "error jaringan"));
        var box = el("div", "error-card");
        box.append(el("h2", null, "Query tidak dapat dijalankan"));
        if (details.length) {
          var list = el("ul", "error-list");
          details.forEach(function (text) { list.append(el("li", null, text)); });
          box.append(list);
        }
        els.sparqlOutput.append(box);
      })
      .finally(function () {
        els.runSparqlBtn.disabled = false;
      });
  }

  function renderSparqlSamples() {
    els.sparqlSamples.replaceChildren();
    SAMPLES.forEach(function (sample, index) {
      var button = el("button", "chip", sample.label);
      button.type = "button";
      button.dataset.sample = String(index);
      els.sparqlSamples.append(button);
    });
  }

  /* ---------------------------------------------------------------- tabs */

  function setTab(name, updateHash) {
    state.tab = name;
    var isCheck = name === "check";
    els.panelCheck.hidden = !isCheck;
    els.panelKnowledge.hidden = isCheck;
    els.tabCheck.classList.toggle("is-active", isCheck);
    els.tabKnowledge.classList.toggle("is-active", !isCheck);
    els.tabCheck.setAttribute("aria-selected", isCheck ? "true" : "false");
    els.tabKnowledge.setAttribute("aria-selected", isCheck ? "false" : "true");
    els.tabCheck.tabIndex = isCheck ? 0 : -1;
    els.tabKnowledge.tabIndex = isCheck ? -1 : 0;
    if (updateHash !== false) {
      var hash = isCheck ? "#check" : "#knowledge";
      if (window.location.hash !== hash) window.history.replaceState(null, "", hash);
    }
    if (!isCheck) ensureKnowledge();
    window.scrollTo({ top: 0, behavior: "auto" });
  }

  function handleTabKey(event) {
    var keys = ["ArrowLeft", "ArrowRight", "Home", "End"];
    if (keys.indexOf(event.key) === -1) return;
    event.preventDefault();
    var next = state.tab === "check" ? "knowledge" : "check";
    if (event.key === "Home") next = "check";
    if (event.key === "End") next = "knowledge";
    setTab(next, true);
    (next === "check" ? els.tabCheck : els.tabKnowledge).focus();
  }

  /* ---------------------------------------------------------------- init */

  function cacheElements() {
    els.demoBanner = $("#demoBanner");
    els.demoPatients = $("#demoPatients");
    els.demoPatientList = $("#demoPatientList");
    els.demoPatientHint = $("#demoPatientHint");
    els.demoScenarios = $("#demoScenarios");
    els.demoScenarioList = $("#demoScenarioList");
    els.apiStatus = $("#apiStatus");
    els.apiStatusText = $("#apiStatusText");
    els.tabCheck = $("#tab-check");
    els.tabKnowledge = $("#tab-knowledge");
    els.panelCheck = $("#panel-check");
    els.panelKnowledge = $("#panel-knowledge");
    els.rxForm = $("#rxForm");
    els.formError = $("#formError");
    els.conditionsTokens = $("#conditionsTokens");
    els.conditionsInput = $("#conditionsInput");
    els.conditionsList = $("#conditionsList");
    els.conditionsCatalog = $("#conditionsCatalog");
    els.conditionsError = $("#conditionsError");
    els.drugsTokens = $("#drugsTokens");
    els.drugsInput = $("#drugsInput");
    els.drugsList = $("#drugsList");
    els.drugsCatalog = $("#drugsCatalog");
    els.drugsError = $("#drugsError");
    els.egfrInput = $("#egfrInput");
    els.altInput = $("#altInput");
    els.submitBtn = $("#submitBtn");
    els.submitLabel = $(".btn-label", els.submitBtn);
    els.spinner = $(".spinner", els.submitBtn);
    els.resetBtn = $("#resetBtn");
    els.result = $("#result");
    els.rulesStatus = $("#rulesStatus");
    els.rulesContent = $("#rulesContent");
    els.reloadRulesBtn = $("#reloadRulesBtn");
    els.knowledgeCatalog = $("#knowledgeCatalog");
    els.sparqlSamples = $("#sparqlSamples");
    els.sparqlQuery = $("#sparqlQuery");
    els.runSparqlBtn = $("#runSparqlBtn");
    els.sparqlStatus = $("#sparqlStatus");
    els.sparqlOutput = $("#sparqlOutput");
  }

  function bindEvents() {
    els.tabCheck.addEventListener("click", function () { setTab("check", true); });
    els.tabKnowledge.addEventListener("click", function () { setTab("knowledge", true); });
    els.tabCheck.addEventListener("keydown", handleTabKey);
    els.tabKnowledge.addEventListener("keydown", handleTabKey);

    els.rxForm.addEventListener("submit", handleSubmit);
    els.resetBtn.addEventListener("click", resetForm);

    els.conditionsInput.addEventListener("keydown", function (event) {
      if (event.key === "Enter" || event.key === ",") {
        event.preventDefault();
        addToken("conditions", els.conditionsInput.value);
      } else if (event.key === "Backspace" && !els.conditionsInput.value && state.conditions.length) {
        removeToken("conditions", state.conditions[state.conditions.length - 1]);
      }
    });
    els.drugsInput.addEventListener("keydown", function (event) {
      if (event.key === "Enter" || event.key === ",") {
        event.preventDefault();
        addToken("drugs", els.drugsInput.value);
      } else if (event.key === "Backspace" && !els.drugsInput.value && state.drugs.length) {
        removeToken("drugs", state.drugs[state.drugs.length - 1]);
      }
    });

    document.addEventListener("click", function (event) {
      var add = event.target.closest("[data-add-kind]");
      if (add) {
        addToken(add.dataset.addKind, add.dataset.value);
        return;
      }
      var addButton = event.target.closest("[data-add]");
      if (addButton) {
        var kind = addButton.dataset.add;
        addToken(kind, kind === "conditions" ? els.conditionsInput.value : els.drugsInput.value);
        return;
      }
      var remove = event.target.closest("[data-remove-kind]");
      if (remove) {
        removeToken(remove.dataset.removeKind, remove.dataset.value);
        return;
      }
      var patient = event.target.closest("[data-patient]");
      if (patient) {
        applyDemoPatient(patient.dataset.patient);
        return;
      }
      var scenario = event.target.closest("[data-scenario]");
      if (scenario) {
        applyScenario(scenario.dataset.scenario);
        return;
      }
      var sample = event.target.closest("[data-sample]");
      if (sample) {
        var chosen = SAMPLES[Number(sample.dataset.sample)];
        if (chosen) {
          els.sparqlQuery.value = chosen.query;
          els.sparqlQuery.focus();
        }
      }
    });

    [els.conditionsInput, els.drugsInput, els.egfrInput, els.altInput].forEach(function (input) {
      input.addEventListener("input", clearFormError);
    });

    els.reloadRulesBtn.addEventListener("click", function () { loadRules({ force: true }); });
    els.runSparqlBtn.addEventListener("click", runSparql);

    document.addEventListener("keydown", function (event) {
      if (!(event.ctrlKey || event.metaKey) || event.key !== "Enter") return;
      if (document.activeElement === els.sparqlQuery) {
        event.preventDefault();
        runSparql();
      } else if (els.rxForm.contains(document.activeElement)) {
        event.preventDefault();
        els.rxForm.requestSubmit();
      }
    });

    window.addEventListener("hashchange", function () {
      setTab(window.location.hash === "#knowledge" ? "knowledge" : "check", false);
    });
  }

  function loadCatalog() {
    setApiStatus("loading", "Menghubungkan…");
    return apiFetch("/catalog", {}, 7000).then(function (raw) {
      var catalog = normalizeCatalog(raw);
      if (!catalog.drugs.length && !catalog.conditions.length) {
        throw new Error("Katalog kosong.");
      }
      state.catalog = catalog;
      state.catalogSource = "api";
      setApiStatus("online", "API terhubung");
    }).catch(function () {
      state.catalog = normalizeCatalog(FIX.catalog || {});
      state.catalogSource = "fixture";
      setApiStatus("offline", "API belum aktif");
    }).finally(function () {
      renderCatalog();
    });
  }

  function init() {
    cacheElements();
    initialResultHTML = els.result.innerHTML;
    bindEvents();
    renderSparqlSamples();
    setupDemoPatients();
    els.sparqlQuery.value = SAMPLES[0].query;
    renderTokens("conditions");
    renderTokens("drugs");

    if (state.demo) {
      setupDemo();
    } else {
      renderCatalog();
      loadCatalog().then(function () {
        if (!state.demo) loadRules({ silent: true });
      });
    }

    setTab(window.location.hash === "#knowledge" ? "knowledge" : "check", false);
  }

  init();
})();
