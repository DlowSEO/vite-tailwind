/*!
 * SEO Agent instant preview widget.
 * Drop on any page:
 *   <div id="seo-agent-preview"
 *        data-endpoint="https://seo-agent-preview.<account>.workers.dev"
 *        data-sitekey="<Turnstile site key>"
 *        data-lite-url="/download/" data-pro-url="/pricing/"
 *        data-pro-label="See SEO Agent Pro"></div>
 *   <script src="/seo-agent-preview.js" defer></script>
 * Brand colours: override the --sap-* variables on #seo-agent-preview in your own CSS.
 */
(function () {
  "use strict";
  var root = document.getElementById("seo-agent-preview");
  if (!root) return;
  var cfg = {
    endpoint: (root.dataset.endpoint || "").replace(/\/+$/, ""),
    sitekey: root.dataset.sitekey || "",
    lite: root.dataset.liteUrl || "/lite/",
    pro: root.dataset.proUrl || "/pricing/",
    proLabel: root.dataset.proLabel || "See SEO Agent Pro",
    liteLabel: root.dataset.liteLabel || "Try SEO Agent Lite free",
    // data-heading="" hides the widget's own heading and intro, for pages that already have one.
    showHeading: root.dataset.heading !== "",
    heading: root.dataset.heading || "Free instant SEO check",
  };

  var CSS =
    "" +
    "#seo-agent-preview{--sap-ink:#111418;--sap-mute:#5b6270;--sap-line:#e3e6ea;--sap-bg:#fff;--sap-soft:#f5f7f9;--sap-accent:#1f6feb;--sap-good:#1a7f4b;--sap-warn:#b26a00;--sap-bad:#c4321b;--sap-r:14px;color:var(--sap-ink);font:inherit;line-height:1.5}" +
    "#seo-agent-preview *{box-sizing:border-box}" +
    ".sap{background:var(--sap-bg);border:1px solid var(--sap-line);border-radius:var(--sap-r);padding:clamp(18px,3vw,28px);width:100%;max-width:760px;margin:0 auto}" +
    ".sap h2,.sap h3{margin:0;line-height:1.15;color:var(--sap-ink)}" +
    ".sap h2{font-size:clamp(22px,3vw,28px)}.sap h3{font-size:17px}" +
    ".sap p{margin:0}.sap-mute{color:var(--sap-mute);font-size:15px}" +
    ".sap-form{display:flex;gap:8px;margin-top:14px;flex-wrap:wrap}.sap>.sap-form:first-child{margin-top:0}" +
    ".sap-form input{flex:1 1 240px;min-height:48px;font-size:16px;padding:10px 14px;border:1px solid var(--sap-line);border-radius:10px;background:var(--sap-bg);color:var(--sap-ink)}" +
    ".sap-btn{min-height:48px;padding:0 20px;border-radius:10px;border:0;background:var(--sap-accent);color:#fff;font-weight:600;font-size:16px;cursor:pointer;text-decoration:none;display:inline-flex;align-items:center;justify-content:center}" +
    ".sap-btn.sap-alt{background:transparent;color:var(--sap-ink);border:1px solid var(--sap-line)}" +
    ".sap-btn:disabled{opacity:.6;cursor:wait}" +
    ".sap-btn:focus-visible,.sap-form input:focus-visible,.sap-link:focus-visible{outline:3px solid var(--sap-accent);outline-offset:2px}" +
    ".sap-ts{margin-top:10px;min-height:0}" +
    ".sap-err{margin-top:10px;color:var(--sap-bad);font-size:15px}" +
    ".sap-steps{list-style:none;padding:0;margin:16px 0 0;display:grid;gap:8px}" +
    ".sap-steps li{display:flex;gap:10px;align-items:center;color:var(--sap-mute);font-size:15px}" +
    ".sap-steps li.on{color:var(--sap-ink);font-weight:600}.sap-steps li.done{color:var(--sap-good)}" +
    ".sap-dot{width:18px;height:18px;border-radius:50%;border:2px solid currentColor;flex:none;display:inline-grid;place-items:center;font-size:11px}" +
    ".sap-steps li.on .sap-dot{border-top-color:transparent;animation:sap-spin .8s linear infinite}" +
    "@keyframes sap-spin{to{transform:rotate(360deg)}}" +
    ".sap-head{display:grid;grid-template-columns:auto 1fr;gap:18px;align-items:center}" +
    ".sap-ring{width:112px;height:112px;position:relative}.sap-ring svg{width:100%;height:100%;transform:rotate(-90deg)}" +
    ".sap-ring b{position:absolute;inset:0;display:grid;place-items:center;font-size:32px;font-weight:700}" +
    ".sap-checks{list-style:none;padding:0;margin:18px 0 0;border-top:1px solid var(--sap-line)}" +
    ".sap-checks li{display:grid;grid-template-columns:22px minmax(0,11em) 1fr;gap:10px;align-items:baseline;padding:9px 0;border-bottom:1px solid var(--sap-line);font-size:15px}" +
    ".sap-checks .n{font-weight:600}.sap-checks .s{color:var(--sap-mute)}" +
    ".sap-i{width:20px;height:20px;border-radius:50%;display:inline-grid;place-items:center;color:#fff;font-size:12px;font-weight:700;transform:translateY(3px)}" +
    ".sap-i.pass{background:var(--sap-good)}.sap-i.warn{background:var(--sap-warn)}.sap-i.fail{background:var(--sap-bad)}.sap-i.unknown{background:var(--sap-mute)}" +
    ".sap-cards{display:grid;gap:12px;margin-top:20px}" +
    ".sap-card{border:1px solid var(--sap-line);border-radius:12px;padding:16px;background:var(--sap-bg)}" +
    ".sap-card .tag{font-size:13px;font-weight:600;margin-bottom:4px}.sap-card .tag.fail{color:var(--sap-bad)}.sap-card .tag.warn{color:var(--sap-warn)}" +
    ".sap-card p{margin-top:6px;font-size:15px}.sap-card .fx{background:var(--sap-soft);border-radius:8px;padding:10px 12px;margin-top:10px}" +
    ".sap-lock{display:grid;margin-top:12px;border-radius:12px;overflow:hidden;border:1px solid var(--sap-line)}" +
    ".sap-lock>*{grid-area:1/1}" +
    ".sap-lock .ghost{padding:16px;filter:blur(5px);opacity:.55;user-select:none;pointer-events:none}" +
    ".sap-lock .ghost div{height:12px;border-radius:6px;background:var(--sap-line);margin:10px 0}" +
    ".sap-lock .over{position:relative;display:grid;place-content:center;gap:12px;text-align:center;padding:20px 16px;background:color-mix(in srgb,var(--sap-bg) 78%,transparent)}" +
    ".sap-ctas{display:flex;gap:8px;flex-wrap:wrap;justify-content:center}" +
    ".sap-foot{margin-top:16px;display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;font-size:14px;color:var(--sap-mute)}" +
    ".sap-link{background:none;border:0;padding:0;color:var(--sap-accent);font:inherit;cursor:pointer;text-decoration:underline}" +
    "@media(max-width:520px){.sap-head{grid-template-columns:1fr;justify-items:start}.sap-checks li{grid-template-columns:22px 1fr}.sap-checks .s{grid-column:2}}" +
    "@media(prefers-reduced-motion:reduce){.sap-steps li.on .sap-dot{animation:none}}";

  var style = document.createElement("style");
  style.textContent = CSS;
  // Added first in <head>, so the site's own CSS can override the --sap-* colours.
  document.head.insertBefore(style, document.head.firstChild);

  function esc(v) {
    return String(v == null ? "" : v).replace(/[&<>"']/g, function (c) {
      return {
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      }[c];
    });
  }
  function safeHref(u) {
    return /^(https:\/\/|\/)/.test(u) ? u : "#";
  }

  var STEPS = [
    "Loading your page",
    "Checking indexability and HTTPS",
    "Reading your title, description and headings",
    "Measuring mobile speed (the slowest part)",
    "Writing your results",
  ];
  var ICON = { pass: "✓", warn: "!", fail: "✕", unknown: "?" };
  var STATE_LABEL = {
    pass: "Pass",
    warn: "Needs work",
    fail: "Fix",
    unknown: "Not measured",
  };
  var token = "",
    widgetId = null,
    stepTimer = null;

  function renderForm(error, value) {
    root.innerHTML =
      '<div class="sap" aria-live="polite">' +
      (cfg.showHeading
        ? "<h2>" +
          esc(cfg.heading) +
          "</h2>" +
          '<p class="sap-mute" style="margin-top:6px">See how your homepage scores on 8 checks that affect rankings, with the top fixes written out.</p>'
        : "") +
      '<form class="sap-form" novalidate><label for="sap-url" style="position:absolute;left:-9999px">Your website address</label>' +
      '<input id="sap-url" name="url" type="text" inputmode="url" autocomplete="url" placeholder="yourwebsite.co.uk" value="' +
      esc(value || "") +
      '" required>' +
      '<button class="sap-btn" type="submit">Check my site</button></form>' +
      '<div class="sap-ts"></div>' +
      (error ? '<p class="sap-err" role="alert">' + esc(error) + "</p>" : "") +
      "</div>";
    root.querySelector("form").addEventListener("submit", onSubmit);
    mountTurnstile(root.querySelector(".sap-ts"));
  }

  function mountTurnstile(el) {
    if (!cfg.sitekey) return;
    var go = function () {
      try {
        widgetId = window.turnstile.render(el, {
          sitekey: cfg.sitekey,
          size: "flexible",
          callback: function (t) {
            token = t;
          },
          "expired-callback": function () {
            token = "";
          },
          "error-callback": function () {
            token = "";
          },
        });
      } catch (e) {
        /* rendered already or blocked */
      }
    };
    if (window.turnstile) return go();
    if (!document.getElementById("sap-ts-js")) {
      var s = document.createElement("script");
      s.id = "sap-ts-js";
      s.src =
        "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
      s.async = true;
      s.defer = true;
      document.head.appendChild(s);
    }
    var wait = setInterval(function () {
      if (window.turnstile) {
        clearInterval(wait);
        go();
      }
    }, 150);
  }

  function waitForToken(ms) {
    return new Promise(function (resolve) {
      if (token || !cfg.sitekey) return resolve(token);
      var t0 = Date.now();
      var i = setInterval(function () {
        if (token || Date.now() - t0 > ms) {
          clearInterval(i);
          resolve(token);
        }
      }, 150);
    });
  }

  function renderProgress(domain) {
    root.innerHTML =
      '<div class="sap" aria-live="polite"><h2>Checking ' +
      esc(domain) +
      "</h2>" +
      '<p class="sap-mute" style="margin-top:6px">This can take up to a minute while we load your page and test it on mobile.</p>' +
      '<ol class="sap-steps">' +
      STEPS.map(function (s, i) {
        return (
          '<li data-i="' +
          i +
          '"><span class="sap-dot" aria-hidden="true"></span>' +
          esc(s) +
          "</li>"
        );
      }).join("") +
      "</ol></div>";
    var i = 0;
    var tick = function () {
      var lis = root.querySelectorAll(".sap-steps li");
      lis.forEach(function (li, k) {
        li.className = k < i ? "done" : k === i ? "on" : "";
        if (k < i) li.firstChild.textContent = "✓";
      });
      if (i < STEPS.length - 1) i++;
    };
    tick();
    var delays = [2500, 3500, 4000, 22000];
    var k = 0;
    var next = function () {
      if (k < delays.length)
        stepTimer = setTimeout(function () {
          tick();
          k++;
          next();
        }, delays[k]);
    };
    next();
  }

  function ring(score) {
    var c = 2 * Math.PI * 50,
      off = c * (1 - score / 100);
    var col =
      score >= 85
        ? "var(--sap-good)"
        : score >= 60
          ? "var(--sap-warn)"
          : "var(--sap-bad)";
    return (
      '<div class="sap-ring" role="img" aria-label="Score ' +
      score +
      ' out of 100"><svg viewBox="0 0 120 120"><circle cx="60" cy="60" r="50" fill="none" stroke="var(--sap-line)" stroke-width="12"/>' +
      '<circle cx="60" cy="60" r="50" fill="none" stroke="' +
      col +
      '" stroke-width="12" stroke-linecap="round" stroke-dasharray="' +
      c.toFixed(1) +
      '" stroke-dashoffset="' +
      off.toFixed(1) +
      '"/></svg><b>' +
      score +
      "</b></div>"
    );
  }

  function card(c) {
    return (
      '<article class="sap-card"><div class="tag ' +
      esc(c.status) +
      '">' +
      (c.status === "fail" ? "Fix first" : "Worth improving") +
      " &middot; " +
      (c.effort === "quick" ? "Quick win" : "Bigger job") +
      "</div>" +
      "<h3>" +
      esc(c.title) +
      "</h3><p>" +
      esc(c.why) +
      '</p><p class="fx"><strong>How to fix it:</strong> ' +
      esc(c.fix) +
      "</p></article>"
    );
  }

  function renderResult(r) {
    var flagged = r.checks.filter(function (c) {
      return c.status === "fail" || c.status === "warn";
    }).length;
    var html =
      '<div class="sap" aria-live="polite">' +
      '<div class="sap-head">' +
      ring(r.score) +
      '<div><p class="sap-mute">' +
      esc(r.domain) +
      "</p><h2>" +
      esc(r.grade) +
      "</h2>" +
      '<p class="sap-mute" style="margin-top:4px">' +
      (flagged
        ? flagged + " of 8 checks found something to improve."
        : "All 8 checks passed. Nice work.") +
      "</p></div></div>" +
      '<ul class="sap-checks">' +
      r.checks
        .map(function (c) {
          return (
            '<li><span class="sap-i ' +
            esc(c.status) +
            '" aria-label="' +
            esc(STATE_LABEL[c.status] || "") +
            '">' +
            (ICON[c.status] || "?") +
            '</span><span class="n">' +
            esc(c.name) +
            '</span><span class="s">' +
            esc(c.summary) +
            "</span></li>"
          );
        })
        .join("") +
      "</ul>";

    if (r.issues.length)
      html +=
        '<h3 style="margin-top:22px">Your top ' +
        (r.issues.length === 1 ? "fix" : r.issues.length + " fixes") +
        '</h3><div class="sap-cards">' +
        r.issues.map(card).join("") +
        "</div>";

    var ctas =
      '<div class="sap-ctas"><a class="sap-btn" href="' +
      esc(safeHref(cfg.lite)) +
      '">' +
      esc(cfg.liteLabel) +
      '</a><a class="sap-btn sap-alt" href="' +
      esc(safeHref(cfg.pro)) +
      '">' +
      esc(cfg.proLabel) +
      "</a></div>";
    if (r.lockedCount > 0) {
      html +=
        '<div class="sap-lock"><div class="ghost" aria-hidden="true"><div style="width:40%"></div><div></div><div style="width:85%"></div><div style="width:60%"></div><div></div><div style="width:70%"></div></div>' +
        '<div class="over"><h3>' +
        r.lockedCount +
        " more " +
        (r.lockedCount === 1 ? "fix" : "fixes") +
        ' found</h3><p class="sap-mute">SEO Agent audits your whole site, not just this page, and writes every fix into a report you can brand as your own.</p>' +
        ctas +
        "</div></div>";
    } else {
      html +=
        '<div style="margin-top:18px;text-align:center"><p class="sap-mute" style="margin-bottom:10px">This was one page and 8 checks. SEO Agent audits your whole site.</p>' +
        ctas +
        "</div>";
    }
    html +=
      '<div class="sap-foot"><span>Checked ' +
      esc(
        new Date(r.checkedAt).toLocaleDateString("en-GB", {
          day: "numeric",
          month: "short",
          year: "numeric",
        }),
      ) +
      (r.vitals && r.vitals.source === "lab"
        ? " &middot; speed from a lab test"
        : "") +
      '</span><button type="button" class="sap-link" data-again>Check another site</button></div></div>';
    root.innerHTML = html;
    root.querySelector("[data-again]").addEventListener("click", function () {
      renderForm();
    });
  }

  function onSubmit(e) {
    e.preventDefault();
    var value = root.querySelector("#sap-url").value.trim();
    if (!value) return renderForm("Enter your website address.", value);
    if (!cfg.endpoint)
      return renderForm("This checker is not set up yet.", value);
    var btn = root.querySelector(".sap-btn");
    btn.disabled = true;
    btn.textContent = "Starting…";
    waitForToken(8000)
      .then(function (t) {
        if (cfg.sitekey && !t) {
          renderForm(
            "Please complete the quick security check, then try again.",
            value,
          );
          return;
        }
        var domain = value.replace(/^https?:\/\//i, "").replace(/\/.*$/, "");
        renderProgress(domain);
        return fetch(cfg.endpoint + "/preview", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({ url: value, token: t }),
        })
          .then(function (res) {
            return res.json().then(function (j) {
              return { ok: res.ok, j: j };
            });
          })
          .then(function (o) {
            clearTimeout(stepTimer);
            token = "";
            if (window.turnstile && widgetId !== null)
              try {
                window.turnstile.reset(widgetId);
              } catch (err) {
                /* ignore */
              }
            if (!o.ok)
              return renderForm(
                o.j && o.j.error
                  ? o.j.error
                  : "Something went wrong. Please try again.",
                value,
              );
            renderResult(o.j);
            if (window.umami && typeof window.umami.track === "function")
              window.umami.track("preview_teaser_shown", { score: o.j.score });
          });
      })
      .catch(function () {
        clearTimeout(stepTimer);
        renderForm(
          "We could not run the check just now. Please try again in a minute.",
          value,
        );
      });
    if (window.umami && typeof window.umami.track === "function")
      window.umami.track("preview_started");
  }

  window.SEOAgentPreview = { render: renderResult };
  renderForm();
})();
