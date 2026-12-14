(function () {
  "use strict";

  var DATA = window.SPENDOPTIX_DATA;
  var VERIFY = window.SPENDOPTIX_VERIFICATION;
  if (!DATA) {
    document.body.innerHTML = "<p style='padding:24px'>dataset.js is missing. Run <code>python scripts/clean_data.py</code> first.</p>";
    return;
  }

  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var esc = function (value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  };
  var num = function (value, digits) {
    var n = Number(value);
    if (isNaN(n)) return esc(value);
    return n.toLocaleString("en-IN", { maximumFractionDigits: digits == null ? 1 : digits });
  };
  var trustColor = function (score) {
    if (score < 50) return "var(--critical)";
    if (score < 70) return "var(--high)";
    if (score < 85) return "var(--medium)";
    return "var(--ok)";
  };
  var severityBadge = function (severity) {
    return '<span class="badge ' + esc(severity) + '">' + esc(severity) + "</span>";
  };
  var verifyBadge = function (status) {
    if (status === "verified") return '<span class="badge ok">verified</span>';
    if (status === "rejected") return '<span class="badge critical">contradicted</span>';
    return '<span class="badge neutral">unverified</span>';
  };
  var trustCell = function (score) {
    return '<span class="trust"><span class="trust-bar"><span style="width:' + score + "%;background:" +
      trustColor(score) + '"></span></span>' + score + "</span>";
  };

  function renderHeader() {
    $("#as-of").textContent = "Audited " + DATA.as_of;
    $("#issue-pill").textContent = DATA.kpis.issue_count + " issues found";
  }

  function renderKpis() {
    var k = DATA.kpis;
    var cards = [
      { label: "Rows exported", value: k.rows, note: k.entities + " distinct publishers", cls: "" },
      {
        label: "Reach if you add rows",
        value: num(k.reach_row_sum_m) + "<small>M</small>",
        note: "Overstated by " + num(k.reach_overstatement_m) + "M versus entity totals",
        cls: "bad"
      },
      {
        label: "Reach by publisher",
        value: num(k.reach_entity_max_m) + "<small>M</small>",
        note: "Largest surface per publisher, still unverified",
        cls: "warn"
      },
      {
        label: "Seller evidence",
        value: k.verified_rows + " <small>of " + k.rows + "</small>",
        note: k.rejected_rows + " contradicted, " + k.unverified_rows + " unverified",
        cls: "warn"
      },
      {
        label: "Average trust",
        value: num(k.average_trust) + "<small>/100</small>",
        note: "Lowest row " + Math.min.apply(null, DATA.inventory.map(function (r) { return r.trust_score; })),
        cls: "warn"
      },
      {
        label: "Floors under INR 100",
        value: k.floor_under_100 + " <small>of " + k.rows + "</small>",
        note: k.flat_floor_rows + " rows sit at exactly INR 60",
        cls: ""
      }
    ];
    $("#kpis").innerHTML = cards.map(function (c) {
      return '<div class="kpi ' + c.cls + '"><div class="kpi-label">' + esc(c.label) +
        '</div><div class="kpi-value">' + c.value + '</div><div class="kpi-note">' + esc(c.note) + "</div></div>";
    }).join("");
  }

  function renderFindings() {
    $("#findings").innerHTML = DATA.top_findings.map(function (f) {
      return '<article class="finding"><div class="finding-top"><span class="finding-rank">#' + f.rank +
        "</span><h3>" + esc(f.title) + '</h3></div><p>' + esc(f.harm) +
        '</p><p class="fix"><b>Fix.</b> ' + esc(f.fix) + "</p></article>";
    }).join("");
  }

  function renderShape() {
    var k = DATA.kpis;
    var facts = [
      k.duplicate_rows + " of " + k.rows + " rows repeat a publisher already listed.",
      k.rows + " rows resolve to " + k.entities + " publishers.",
      "Only 1 of " + k.entities + " publishers has an audience split, and it is not on sale.",
      "Income buckets sum to 101%, so the split fails its own total check.",
      k.severity.critical + " critical and " + k.severity.high + " high severity issues across the export."
    ];
    $("#shape-facts").innerHTML = facts.map(function (f) { return "<li>" + esc(f) + "</li>"; }).join("");
  }

  /* ---------------- inventory ---------------- */

  var filters = { search: "", channel: "", language: "", verification: "", floor: 650, clean: false };

  function renderInventoryControls() {
    var channels = Array.from(new Set(DATA.inventory.map(function (r) { return r.channel; }))).sort();
    var langs = {};
    DATA.inventory.forEach(function (r) {
      r.languages.forEach(function (l) { langs[l] = true; });
    });
    $("#f-channel").innerHTML = '<option value="">All channels</option>' + channels.map(function (c) {
      return '<option value="' + esc(c) + '">' + esc(c) + "</option>";
    }).join("");
    $("#f-language").innerHTML = '<option value="">All languages</option>' + Object.keys(langs).sort().map(function (l) {
      return '<option value="' + esc(l) + '">' + esc(l) + "</option>";
    }).join("");

    $("#f-search").addEventListener("input", function (e) { filters.search = e.target.value.toLowerCase(); renderInventory(); });
    $("#f-channel").addEventListener("change", function (e) { filters.channel = e.target.value; renderInventory(); });
    $("#f-language").addEventListener("change", function (e) { filters.language = e.target.value; renderInventory(); });
    $("#f-verification").addEventListener("change", function (e) { filters.verification = e.target.value; renderInventory(); });
    $("#f-floor").addEventListener("input", function (e) {
      filters.floor = Number(e.target.value);
      $("#f-floor-value").textContent = filters.floor;
      renderInventory();
    });
    $("#f-clean").addEventListener("change", function (e) { filters.clean = e.target.checked; renderInventory(); });
  }

  function matches(row) {
    if (filters.search && row.site_or_app.toLowerCase().indexOf(filters.search) === -1) return false;
    if (filters.channel && row.channel !== filters.channel) return false;
    if (filters.language && row.languages.indexOf(filters.language) === -1) return false;
    if (filters.verification && row.verification !== filters.verification) return false;
    if (row.floor_cpm_inr > filters.floor) return false;
    if (filters.clean && row.trust_score < 70) return false;
    return true;
  }

  function renderInventory() {
    var rows = DATA.inventory.filter(matches);
    var body = $("#inventory-table tbody");
    $("#inventory-count").textContent = rows.length + " of " + DATA.inventory.length + " rows match";
    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="11" class="dim" style="padding:18px">No row matches these filters.</td></tr>';
      return;
    }
    body.innerHTML = rows.map(function (r) {
      var top = r.issue_codes.length ? r.issue_codes.length : 0;
      var worst = "low";
      DATA.issues.forEach(function (issue) {
        if (issue.row === r.row) {
          if (issue.severity === "critical") worst = "critical";
          else if (issue.severity === "high" && worst !== "critical") worst = "high";
          else if (issue.severity === "medium" && worst !== "critical" && worst !== "high") worst = "medium";
        }
      });
      var lang = esc(r.language_raw);
      if (r.language_corrected) {
        lang = '<span class="strike">' + esc(r.language_raw) + '</span> <span class="dim">&rarr;</span> ' +
          esc(r.languages.join(", "));
      }
      return '<tr data-row="' + r.row + '">' +
        '<td class="num dim">' + r.row + "</td>" +
        "<td><strong>" + esc(r.site_or_app) + "</strong>" +
          (r.site_or_app !== r.canonical_name ? '<div class="dim mono">' + esc(r.canonical_name) + "</div>" : "") + "</td>" +
        "<td>" + esc(r.channel) + "</td>" +
        "<td>" + esc(r.device) + "</td>" +
        "<td>" + esc(r.media_type) + "</td>" +
        '<td class="num">' + num(r.reach_m) + "</td>" +
        '<td class="num">' + num(r.floor_cpm_inr, 0) + "</td>" +
        '<td class="wrap">' + lang + "</td>" +
        '<td class="num">' + trustCell(r.trust_score) + "</td>" +
        "<td>" + verifyBadge(r.verification) + "</td>" +
        '<td><span class="badge ' + worst + '">' + top + (top === 1 ? " issue" : " issues") + "</span></td>" +
        "</tr>";
    }).join("");

    Array.prototype.forEach.call(body.querySelectorAll("tr[data-row]"), function (tr) {
      tr.addEventListener("click", function () { openDrawer(Number(tr.getAttribute("data-row"))); });
    });
  }

  function openDrawer(rowNumber) {
    var row = DATA.inventory.filter(function (r) { return r.row === rowNumber; })[0];
    var issues = DATA.issues.filter(function (i) { return i.scope === "row" && i.row === rowNumber; });
    $("#drawer").hidden = false;
    $("#drawer-title").textContent = "Row " + row.row + " / " + row.site_or_app;
    var html = "";
    html += '<p class="muted">' + esc(row.channel) + " / " + esc(row.device) + " / " + esc(row.media_type) +
      " / " + num(row.reach_m) + "M reach / INR " + num(row.floor_cpm_inr, 0) + " floor / " +
      esc(row.languages.join(", ") || "no language") + "</p>";
    html += "<p><b>Verification.</b> " + verifyBadge(row.verification) + " " + esc(row.verification_note) + "</p>";
    html += issues.map(function (i) {
      return '<div class="issue-row"><div class="issue-row-head">' + severityBadge(i.severity) +
        '<span class="badge neutral mono">' + esc(i.code) + "</span><strong>" + esc(i.title) + "</strong></div>" +
        "<p>" + esc(i.detail) + "</p><p><b>Planner impact.</b> " + esc(i.planner_impact) + "</p>" +
        '<p class="fixline"><b>Fix.</b> ' + esc(i.fix) + "</p></div>";
    }).join("");
    $("#drawer-body").innerHTML = html;
    $("#drawer").scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  /* ---------------- issues ---------------- */

  var issueFilters = { severity: "", scope: "" };

  function renderIssues() {
    var issues = DATA.issues.filter(function (i) {
      if (issueFilters.severity && i.severity !== issueFilters.severity) return false;
      if (issueFilters.scope && i.scope !== issueFilters.scope) return false;
      return true;
    });
    var order = { critical: 0, high: 1, medium: 2, low: 3 };
    issues.sort(function (a, b) {
      if (order[a.severity] !== order[b.severity]) return order[a.severity] - order[b.severity];
      return a.issue_id.localeCompare(b.issue_id);
    });
    $("#issues-table tbody").innerHTML = issues.map(function (i) {
      return "<tr><td class=\"mono\">" + esc(i.issue_id) + "</td><td>" + severityBadge(i.severity) +
        "</td><td>" + (i.scope === "dataset" ? '<span class="badge neutral">dataset</span>' :
          '<span class="badge neutral">row ' + i.row + "</span>") +
        "</td><td class=\"mono wrap\">" + esc(i.code) + "</td><td><strong>" + esc(i.title) + "</strong></td>" +
        "<td class=\"wrap\">" + esc(i.planner_impact) + "</td><td class=\"wrap\">" + esc(i.fix) + "</td></tr>";
    }).join("");
    $("#i-severity").addEventListener("change", function (e) { issueFilters.severity = e.target.value; renderIssues(); });
    $("#i-scope").addEventListener("change", function (e) { issueFilters.scope = e.target.value; renderIssues(); });
  }

  /* ---------------- planner ---------------- */

  function renderPlanner() {
    var q = DATA.query;
    $("#query-text").textContent = "\u201C" + q.text + "\u201D";
    var chips = [
      { label: "Hindi language", state: "known" },
      { label: "News", state: "known" },
      { label: "Mobile", state: "known" },
      { label: "Uttar Pradesh", state: "unknown" },
      { label: "Women 25-34", state: "unknown" },
      { label: "Floor under INR " + q.floor_max, state: "known" }
    ];
    $("#query-chips").innerHTML = chips.map(function (c) {
      return '<span class="chip' + (c.state === "unknown" ? " unknown" : "") + '">' + esc(c.label) +
        (c.state === "unknown" ? " (no data)" : "") + "</span>";
    }).join("");

    var clean = DATA.planner.results.filter(function (r) { return !r.flagged; });
    var flagged = DATA.planner.results.filter(function (r) { return r.flagged; });

    $("#planner-results").innerHTML = clean.slice(0, 5).map(function (r, index) {
      return resultCard(r, index + 1);
    }).join("") || '<p class="dim">No row passes the language filter.</p>';

    $("#planner-flagged").innerHTML = flagged.map(function (r) { return resultCard(r, null); }).join("") ||
      '<p class="dim">None.</p>';

    var labels = {
      language: "Hindi available",
      mobile: "Mobile delivery",
      news: "News vertical",
      floor: "Floor under INR 100",
      geo: "Uttar Pradesh reach",
      gender_age: "Women 25-34 cell"
    };
    $("#coverage").innerHTML = Object.keys(labels).map(function (key) {
      var ok = DATA.coverage[key];
      return '<div class="cov"><span>' + esc(labels[key]) + '</span><span class="state ' +
        (ok ? "yes" : "no") + '">' + (ok ? "available in data" : "missing") + "</span></div>";
    }).join("");

    $("#hidden-label").innerHTML = DATA.planner.hidden_by_bad_label.length
      ? DATA.planner.hidden_by_bad_label.map(function (h) {
          return "<p><b>Row " + h.row + " " + esc(h.site_or_app) + ".</b> Exported as " +
            esc(h.exported_language) + ", actually " + esc(h.would_be) + ". " + esc(h.note) + "</p>";
        }).join("")
      : "<p>None.</p>";

    $("#requirements").innerHTML = DATA.planner.console_requirements.map(function (r) {
      return "<li>" + esc(r) + "</li>";
    }).join("");
  }

  function resultCard(r, rank) {
    var bars = r.score_parts.map(function (p) {
      var pct = Math.round((p.points / p.max) * 100);
      return '<div class="bar-row"><span title="' + esc(p.note) + '">' + esc(p.label) + "</span>" +
        '<span class="track"><span class="' + (p.points ? "" : "zero") + '" style="width:' + pct + '%"></span></span>' +
        '<span class="num">' + p.points + "/" + p.max + "</span></div>";
    }).join("");
    return '<article class="result' + (r.flagged ? " flagged" : "") + '">' +
      '<div class="result-head">' + (rank ? '<span class="result-rank">' + rank + "</span>" : "") +
      "<h3>" + esc(r.site_or_app) + "</h3>" + verifyBadge(r.verification) +
      '<span class="meta">' + esc(r.channel) + " / " + esc(r.device) + " / " +
      num(r.reach_m) + "M / INR " + num(r.floor_cpm_inr, 0) + " / trust " + r.trust_score + "</span>" +
      '<span class="score">' + r.score + "/90</span></div>" +
      '<div class="bars">' + bars + "</div>" +
      '<ul class="gaps">' + r.gaps.map(function (g) { return "<li>" + esc(g) + "</li>"; }).join("") + "</ul>" +
      "</article>";
  }

  /* ---------------- verification ---------------- */

  function renderVerification() {
    var rows = (VERIFY && VERIFY.rows) || [];
    var filter = "";
    function paint() {
      var list = rows.filter(function (r) { return !filter || r.verdict === filter; });
      $("#verification-cards").innerHTML = list.map(function (r) {
        var bad = r.verdict === "contradicted";
        var sources = r.sources.map(function (s) {
          return "<li>" + esc(s.type) + " &middot; " + esc(s.url) + " &middot; HTTP " + esc(s.http_status) +
            (s.lines ? " &middot; " + s.lines + " lines" : "") + "</li>";
        }).join("");
        var sellers = (r.sellers_found || []).map(function (s) { return "<li>" + esc(s) + "</li>"; }).join("");
        return '<article class="verify-card' + (bad ? " bad" : "") + '"><div class="verify-head">' +
          '<span class="badge ' + (bad ? "critical" : "ok") + '">' +
          (bad ? "contradicted" : "verified programmatic") + "</span>" +
          "<h3>Row " + r.row + " / " + esc(r.site_or_app) + "</h3></div>" +
          '<p class="muted">' + esc(r.claim) + "</p>" +
          "<p>" + esc(r.conclusion) + "</p>" +
          '<div class="verify-grid"><div><h4>Sources read</h4><ul>' + sources + "</ul></div>" +
          "<div><h4>Authorized sellers found</h4>" + (sellers ? "<ul>" + sellers + "</ul>" :
            '<ul><li>None listed</li></ul>') + "</div></div>" +
          (r.sources && r.sources[0] && r.sources[0].verbatim
            ? '<div class="quote">&ldquo;' + esc(r.sources[0].verbatim) + "&rdquo;</div>" : "") +
          '<div class="verify-grid"><div><h4>What the row gets wrong</h4><ul>' +
          r.row_errors.map(function (e) { return "<li>" + esc(e) + "</li>"; }).join("") +
          "</ul></div><div><h4>Evidence file</h4><ul>" +
          r.sources.map(function (s) { return "<li class=\"mono\">" + esc(s.file) + "</li>"; }).join("") +
          "</ul></div></div></article>";
      }).join("") || '<p class="dim">No rows for this verdict.</p>';
    }
    $("#v-verdict").addEventListener("change", function (e) { filter = e.target.value; paint(); });
    paint();
  }

  /* ---------------- audience ---------------- */

  function renderAudience() {
    var a = DATA.audience;
    var groups = [
      { key: "gender", title: "Gender", rows: a.gender, sum: a.sums.gender },
      { key: "age", title: "Age", rows: a.age, sum: a.sums.age },
      { key: "income", title: "Household income", rows: a.income, sum: a.sums.income }
    ];
    $("#audience-grid").innerHTML = groups.map(function (g) {
      var ok = g.sum === 100;
      var rows = g.rows.map(function (r) {
        return '<div class="aud-row"><span>' + esc(r.bucket) + '</span><span class="track"><span class="' +
          (g.key === "income" ? "income" : "") + '" style="width:' + r.share + '%"></span></span>' +
          '<span class="num">' + r.share + "%</span></div>";
      }).join("");
      return '<div class="aud-card"><h3>' + esc(g.title) + '<span class="' + (ok ? "ok" : "bad") + '">' +
        "sum " + g.sum + "%" + (ok ? "" : " (fails)") + "</span></h3>" + rows +
        '<div class="aud-foot">' + (ok ? "Adds to 100%." : "Does not add to 100%, so at least one bucket is rounded or wrong.") +
        "</div></div>";
    }).join("");

    $("#audience-callout").innerHTML = "<h3>What this split cannot answer</h3><ul>" +
      a.notes.map(function (n) { return "<li>" + esc(n) + "</li>"; }).join("") +
      "<li>The mechanical women 25-34 estimate is " + num(a.mechanical_women_25_34_m) +
      "M of 18M, but it assumes gender and age are independent. It is an illustration, not a measurement.</li>" +
      "<li>tv9hindi.com has no row in the inventory table, so this audience cannot be bought even if it were correct.</li>" +
      "</ul>";
  }

  /* ---------------- shell ---------------- */

  function renderTabs() {
    Array.prototype.forEach.call(document.querySelectorAll(".tab"), function (tab) {
      tab.addEventListener("click", function () {
        Array.prototype.forEach.call(document.querySelectorAll(".tab"), function (t) { t.classList.remove("active"); });
        Array.prototype.forEach.call(document.querySelectorAll(".panel"), function (p) { p.classList.remove("active"); });
        tab.classList.add("active");
        $("#panel-" + tab.getAttribute("data-tab")).classList.add("active");
      });
    });
    $("#drawer-close").addEventListener("click", function () { $("#drawer").hidden = true; });
  }

  renderHeader();
  renderKpis();
  renderFindings();
  renderShape();
  renderInventoryControls();
  renderInventory();
  renderIssues();
  renderPlanner();
  renderVerification();
  renderAudience();
  renderTabs();
})();
