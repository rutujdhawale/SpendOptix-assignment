(function () {
  "use strict";

  var DATA = window.SPENDOPTIX_DATA;
  if (!DATA) return;

  var $ = function (sel) { return document.querySelector(sel); };

  // Populate sidebar nav badges
  var invBadge = $("#nav-badge-inventory");
  var issBadge = $("#nav-badge-issues");
  var verBadge = $("#nav-badge-verification");
  if (invBadge) invBadge.textContent = DATA.kpis.rows;
  if (issBadge) issBadge.textContent = DATA.kpis.issue_count;
  if (verBadge) verBadge.textContent = DATA.kpis.verified_rows + "/" + DATA.kpis.rows;

  // Update topbar page title when tabs are clicked
  var titleMap = {
    overview: { title: "Executive Overview", sub: "Audit health, reach inflation & trust distribution" },
    inventory: { title: "Inventory Explorer", sub: "16 exported rows — click any row to inspect defects" },
    issues: { title: "Issue Register", sub: "Row-level & dataset-wide defects ranked by severity" },
    planner: { title: "Planner Brief Simulation", sub: "Live query evaluation against audited inventory" },
    verification: { title: "Source Verification", sub: "Direct ads.txt & app-ads.txt evidence check" },
    audience: { title: "Audience Demographics", sub: "tv9hindi.com split & coverage gaps" }
  };

  Array.prototype.forEach.call(document.querySelectorAll(".tab"), function (tab) {
    tab.addEventListener("click", function () {
      var key = tab.getAttribute("data-tab");
      var info = titleMap[key];
      if (info) {
        var tEl = $("#page-title");
        var sEl = $("#page-subtitle");
        if (tEl) tEl.textContent = info.title;
        if (sEl) sEl.textContent = info.sub;
      }
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
  });

  // Methodology modal toggle
  var modal = $("#methodology-modal");
  var openBtn = $("#open-methodology");
  var closeBtn = $("#close-methodology");
  if (openBtn && modal) {
    openBtn.addEventListener("click", function () { modal.hidden = false; });
  }
  if (closeBtn && modal) {
    closeBtn.addEventListener("click", function () { modal.hidden = true; });
  }
  if (modal) {
    modal.addEventListener("click", function (e) {
      if (e.target === modal) modal.hidden = true;
    });
  }

  // Slide-over drawer backdrop close
  var backdrop = $("#drawer-backdrop");
  var drawerClose = $("#drawer-close");
  if (backdrop && drawerClose) {
    backdrop.addEventListener("click", function () {
      drawerClose.click();
    });
  }

  // Quick-filter pills for Inventory (delegates to existing app.js inputs)
  var quickPills = document.querySelectorAll("[data-quick-filter]");
  Array.prototype.forEach.call(quickPills, function (btn) {
    btn.addEventListener("click", function () {
      Array.prototype.forEach.call(quickPills, function (b) { b.classList.remove("active"); });
      btn.classList.add("active");

      var mode = btn.getAttribute("data-quick-filter");
      var search = $("#f-search");
      var channel = $("#f-channel");
      var lang = $("#f-language");
      var ver = $("#f-verification");
      var floor = $("#f-floor");
      var clean = $("#f-clean");

      // Reset all first
      if (search) { search.value = ""; search.dispatchEvent(new Event("input")); }
      if (channel) { channel.value = ""; channel.dispatchEvent(new Event("change")); }
      if (lang) { lang.value = ""; lang.dispatchEvent(new Event("change")); }
      if (ver) { ver.value = ""; ver.dispatchEvent(new Event("change")); }
      if (floor) { floor.value = "650"; floor.dispatchEvent(new Event("input")); }
      if (clean) { clean.checked = false; clean.dispatchEvent(new Event("change")); }

      if (mode === "verified" && ver) {
        ver.value = "verified";
        ver.dispatchEvent(new Event("change"));
      } else if (mode === "rejected" && ver) {
        ver.value = "rejected";
        ver.dispatchEvent(new Event("change"));
      } else if (mode === "unverified" && ver) {
        ver.value = "unverified";
        ver.dispatchEvent(new Event("change"));
      } else if (mode === "clean" && clean) {
        clean.checked = true;
        clean.dispatchEvent(new Event("change"));
      } else if (mode === "low-floor" && floor) {
        floor.value = "100";
        floor.dispatchEvent(new Event("input"));
      }
    });
  });

  // Render Charts using Chart.js if available
  function initCharts() {
    if (typeof window.Chart === "undefined") {
      document.querySelectorAll(".chart-fallback").forEach(function (el) {
        el.hidden = false;
      });
      return;
    }

    var Chart = window.Chart;
    Chart.defaults.font.family = '"Inter", ui-sans-serif, system-ui, -apple-system, sans-serif';
    Chart.defaults.color = "#64748b";

    // 1. Verification Doughnut Chart
    var verCtx = $("#chart-verification");
    if (verCtx) {
      new Chart(verCtx, {
        type: "doughnut",
        data: {
          labels: ["Verified", "Unverified", "Contradicted"],
          datasets: [{
            data: [DATA.kpis.verified_rows, DATA.kpis.unverified_rows, DATA.kpis.rejected_rows],
            backgroundColor: ["#10b981", "#94a3b8", "#ef4444"],
            borderWidth: 0,
            hoverOffset: 6
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          cutout: "70%",
          plugins: {
            legend: {
              position: "bottom",
              labels: { usePointStyle: true, pointStyle: "circle", padding: 14, font: { size: 12, weight: "600" } }
            },
            tooltip: {
              callbacks: {
                label: function (ctx) {
                  return " " + ctx.label + ": " + ctx.raw + " rows";
                }
              }
            }
          }
        }
      });
    }

    // 2. Reach Inflation Comparison Bar Chart
    var reachCtx = $("#chart-reach");
    if (reachCtx) {
      new Chart(reachCtx, {
        type: "bar",
        data: {
          labels: ["Naive Row Sum", "Unique Entity Max", "Overstatement"],
          datasets: [{
            label: "Reach (Millions)",
            data: [
              DATA.kpis.reach_row_sum_m,
              DATA.kpis.reach_entity_max_m,
              DATA.kpis.reach_overstatement_m
            ],
            backgroundColor: ["#ef4444", "#2563eb", "#f59e0b"],
            borderRadius: 8,
            barPercentage: 0.56
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                label: function (ctx) { return " " + ctx.raw.toLocaleString("en-IN") + "M reach"; }
              }
            }
          },
          scales: {
            y: {
              beginAtZero: true,
              grid: { color: "#f1f5f9" },
              ticks: {
                callback: function (v) { return v + "M"; },
                font: { size: 11 }
              }
            },
            x: {
              grid: { display: false },
              ticks: { font: { size: 11.5, weight: "600" } }
            }
          }
        }
      });
    }

    // 3. Issue Severity Horizontal Bar Chart
    var sevCtx = $("#chart-severity");
    if (sevCtx) {
      var s = DATA.kpis.severity;
      new Chart(sevCtx, {
        type: "bar",
        data: {
          labels: ["Critical", "High", "Medium", "Low"],
          datasets: [{
            label: "Issues",
            data: [s.critical, s.high, s.medium, s.low],
            backgroundColor: ["#dc2626", "#f59e0b", "#eab308", "#94a3b8"],
            borderRadius: 6,
            barPercentage: 0.62
          }]
        },
        options: {
          indexAxis: "y",
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                label: function (ctx) { return " " + ctx.raw + " issues"; }
              }
            }
          },
          scales: {
            x: {
              beginAtZero: true,
              grid: { color: "#f1f5f9" },
              ticks: { stepSize: 5, font: { size: 11 } }
            },
            y: {
              grid: { display: false },
              ticks: { font: { size: 12, weight: "600" } }
            }
          }
        }
      });
    }

    // 4. Publisher Trust Score Landscape
    var trustCtx = $("#chart-trust");
    if (trustCtx) {
      var sorted = DATA.inventory.slice().sort(function (a, b) { return a.trust_score - b.trust_score; });
      new Chart(trustCtx, {
        type: "bar",
        data: {
          labels: sorted.map(function (r) { return r.site_or_app + " (" + r.channel + ")"; }),
          datasets: [{
            label: "Trust Score",
            data: sorted.map(function (r) { return r.trust_score; }),
            backgroundColor: sorted.map(function (r) {
              if (r.verification === "rejected") return "#ef4444";
              if (r.trust_score < 50) return "#f97316";
              if (r.verification === "verified") return "#10b981";
              return "#3b82f6";
            }),
            borderRadius: 5,
            barPercentage: 0.7
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                afterLabel: function (ctx) {
                  var row = sorted[ctx.dataIndex];
                  return [
                    "Verification: " + row.verification,
                    "Reach: " + row.reach_m + "M | Floor: INR " + row.floor_cpm_inr,
                    "Issues: " + row.issue_count
                  ];
                }
              }
            }
          },
          scales: {
            y: {
              beginAtZero: true,
              max: 100,
              grid: { color: "#f1f5f9" },
              ticks: { font: { size: 11 } }
            },
            x: {
              grid: { display: false },
              ticks: { font: { size: 10.5 }, maxRotation: 35, minRotation: 20 }
            }
          }
        }
      });
    }
  }

  initCharts();
})();
