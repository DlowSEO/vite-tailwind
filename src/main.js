// Geist and Geist Mono, self-hosted. Imported here rather than in style.css
// so Vite resolves the font files and ships them with the build.
import "@fontsource-variable/geist";
import "@fontsource-variable/geist-mono";
import "@fontsource-variable/newsreader";

// Privacy-friendly event tracking (Umami). Safe no-op if the script is blocked.
const track = (name, data) => {
  try {
    window.umami?.track(name, data);
  } catch {
    /* analytics must never break the page */
  }
};
document.addEventListener("click", (event) => {
  const link = event.target.closest?.("a[href]");
  if (!link) return;
  const href = link.getAttribute("href");
  if (href.startsWith("https://buy.polar.sh"))
    track("checkout-click", { page: location.pathname });
  else if (href.includes("seo-agent-lite")) track("lite-github-click");
  else if (href === "/audit-request/")
    track("audit-request-click", { page: location.pathname });
  else if (href === "/pricing/" && /get pro/i.test(link.textContent))
    track("get-pro-click", { page: location.pathname });
});

// Colour theme: follows the system unless the visitor picks Light or Dark.
// The head script applies the stored choice before paint; this keeps it in
// step with the menu and with system changes.
const systemDark = window.matchMedia("(prefers-color-scheme: dark)");
const storedTheme = () => {
  try {
    return localStorage.getItem("theme") || "system";
  } catch {
    return "system";
  }
};
const applyTheme = () => {
  const choice = storedTheme();
  const dark = choice === "dark" || (choice === "system" && systemDark.matches);
  document.documentElement.classList.toggle("dark", dark);
  document.querySelectorAll("[data-theme-set]").forEach((button) => {
    button.setAttribute(
      "aria-pressed",
      String(button.dataset.themeSet === choice),
    );
  });
};
// Which colourway visitors actually get. The theme menu only ever told us about
// people who switched, so nothing recorded what everyone else was served.
track("theme-view", {
  theme: document.documentElement.classList.contains("dark") ? "dark" : "light",
  source: storedTheme() === "system" ? "system" : "chosen",
});

document.querySelectorAll("[data-theme-set]").forEach((button) => {
  button.addEventListener("click", () => {
    try {
      if (button.dataset.themeSet === "system")
        localStorage.removeItem("theme");
      else localStorage.setItem("theme", button.dataset.themeSet);
    } catch {
      /* private mode: the choice lasts for this page only */
    }
    applyTheme();
    track("theme-change", { theme: button.dataset.themeSet });
    button.closest("details")?.removeAttribute("open");
  });
});
systemDark.addEventListener("change", applyTheme);
applyTheme();

// Close the Commands and theme dropdowns on outside click or Escape.
const menus = document.querySelectorAll("details.nav-menu, details.theme-menu");
document.addEventListener("click", (event) => {
  menus.forEach((menu) => {
    if (!menu.contains(event.target)) menu.removeAttribute("open");
  });
});
// Escape closes an open dropdown and hands focus back to its trigger. Returns
// true if it closed one, so the phone menu below stays open on that press.
const closeMenus = () => {
  let closed = false;
  menus.forEach((menu) => {
    if (!menu.open) return;
    if (menu.contains(document.activeElement))
      menu.querySelector("summary")?.focus();
    menu.removeAttribute("open");
    closed = true;
  });
  return closed;
};

// Phone menu: the header links sit in a panel opened by the Menu button.
const navToggle = document.getElementById("nav-toggle");
if (navToggle) {
  const siteHeader = navToggle.closest("header");
  const navOpen = () => navToggle.getAttribute("aria-expanded") === "true";
  const setNav = (open) => {
    siteHeader.classList.toggle("nav-open", open);
    // Lets the CSS hide the WhatsApp button while the panel is open.
    document.documentElement.classList.toggle("menu-open", open);
    navToggle.setAttribute("aria-expanded", String(open));
  };
  navToggle.addEventListener("click", () => setNav(!navOpen()));
  document.addEventListener("click", (event) => {
    if (navOpen() && !siteHeader.contains(event.target)) setNav(false);
  });
}
document.addEventListener("keydown", (event) => {
  if (event.key !== "Escape" || closeMenus()) return;
  if (navToggle?.getAttribute("aria-expanded") === "true") {
    navToggle.click();
    navToggle.focus();
  }
});

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const area = document.createElement("textarea");
    area.value = text;
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    document.execCommand("copy");
    area.remove();
  }
}

// "Copy" button on every code block, so commands can be copied in one tap.
document.querySelectorAll("pre > code").forEach((code) => {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "copy-btn";
  button.textContent = "Copy";
  button.setAttribute("aria-label", "Copy code to clipboard");

  button.addEventListener("click", async () => {
    await copyText(code.innerText.trim());
    track("copy-command");
    button.textContent = "Copied";
    setTimeout(() => (button.textContent = "Copy"), 1600);
  });

  code.parentElement.appendChild(button);
});

// Nokia-style Snake, playing itself in the hero background.
const canvas = document.getElementById("snake-canvas");
if (canvas) {
  const ctx = canvas.getContext("2d");
  const CELL = 16;
  const MAX_LENGTH = 40;
  const isDark = () => document.documentElement.classList.contains("dark");

  let cols = 0;
  let rows = 0;
  let snake = [];
  let dir = { x: 1, y: 0 };
  let food = { x: 0, y: 0 };
  let intervalId = null;

  function placeFood() {
    food = {
      x: Math.floor(Math.random() * cols),
      y: Math.floor(Math.random() * rows),
    };
  }

  function reset() {
    snake = [{ x: Math.floor(cols / 2), y: Math.floor(rows / 2) }];
    dir = { x: 1, y: 0 };
    placeFood();
  }

  function resize() {
    const rect = canvas.getBoundingClientRect();
    canvas.width = Math.max(1, Math.floor(rect.width));
    canvas.height = Math.max(1, Math.floor(rect.height));
    cols = Math.max(1, Math.floor(canvas.width / CELL));
    rows = Math.max(1, Math.floor(canvas.height / CELL));
    reset();
  }

  function step() {
    const head = snake[0];
    const occupied = new Set(snake.slice(0, -1).map((s) => `${s.x},${s.y}`));

    const candidates = [];
    const dx = food.x - head.x;
    const dy = food.y - head.y;
    if (dx !== 0) candidates.push({ x: Math.sign(dx), y: 0 });
    if (dy !== 0) candidates.push({ x: 0, y: Math.sign(dy) });
    candidates.push(
      dir,
      { x: 1, y: 0 },
      { x: -1, y: 0 },
      { x: 0, y: 1 },
      { x: 0, y: -1 },
    );

    const next = candidates.find((option) => {
      const nx = (head.x + option.x + cols) % cols;
      const ny = (head.y + option.y + rows) % rows;
      return !occupied.has(`${nx},${ny}`);
    });
    dir = next || dir;

    const newHead = {
      x: (head.x + dir.x + cols) % cols,
      y: (head.y + dir.y + rows) % rows,
    };

    snake.unshift(newHead);
    if (newHead.x === food.x && newHead.y === food.y) {
      placeFood();
      if (snake.length >= MAX_LENGTH) reset();
    } else {
      snake.pop();
    }
  }

  function draw() {
    const dark = isDark();
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    ctx.strokeStyle = dark ? "rgba(168,162,158,0.06)" : "rgba(68,64,60,0.06)";
    ctx.lineWidth = 1;
    for (let x = 0; x <= cols; x++) {
      ctx.beginPath();
      ctx.moveTo(x * CELL + 0.5, 0);
      ctx.lineTo(x * CELL + 0.5, rows * CELL);
      ctx.stroke();
    }
    for (let y = 0; y <= rows; y++) {
      ctx.beginPath();
      ctx.moveTo(0, y * CELL + 0.5);
      ctx.lineTo(cols * CELL, y * CELL + 0.5);
      ctx.stroke();
    }

    // Ember food from the logo; a stone snake that stays behind the text.
    ctx.fillStyle = dark ? "rgba(255,106,61,0.7)" : "rgba(192,61,20,0.55)";
    ctx.fillRect(food.x * CELL + 3, food.y * CELL + 3, CELL - 6, CELL - 6);

    snake.forEach((segment, index) => {
      const alpha = 0.3 - (index / snake.length) * 0.2;
      ctx.fillStyle = dark
        ? `rgba(214,211,209,${alpha})`
        : `rgba(28,25,23,${alpha})`;
      ctx.fillRect(
        segment.x * CELL + 1,
        segment.y * CELL + 1,
        CELL - 2,
        CELL - 2,
      );
    });
  }

  function tick() {
    step();
    draw();
  }

  function start() {
    if (intervalId) return;
    intervalId = setInterval(tick, 140);
  }

  function stop() {
    clearInterval(intervalId);
    intervalId = null;
  }

  // With reduced motion the board is drawn once and stays still.
  const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  resize();
  if (still) {
    draw();
    window.addEventListener("resize", () => {
      resize();
      draw();
    });
  } else {
    start();
    window.addEventListener("resize", resize);
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) stop();
      else start();
    });
  }
}

// ---- Motion and polish ------------------------------------------------
const reduceMotion = window.matchMedia(
  "(prefers-reduced-motion: reduce)",
).matches;
if (reduceMotion) document.documentElement.classList.add("no-motion");

// Reveal sections and animate the report card as they scroll into view.
const revealTargets = document.querySelectorAll(
  ".reveal, .report-card, .bv, .receipt-wrap",
);
if ("IntersectionObserver" in window && !reduceMotion) {
  const io = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("in");
        io.unobserve(entry.target);
        if (entry.target.classList.contains("report-card"))
          countUp(entry.target);
      });
    },
    { rootMargin: "0px 0px -8% 0px", threshold: 0.12 },
  );
  revealTargets.forEach((el) => io.observe(el));
} else {
  revealTargets.forEach((el) => el.classList.add("in"));
}

function countUp(card) {
  const el = card.querySelector(".score-count");
  if (!el) return;
  const target = Number(el.dataset.target || 0);
  const start = performance.now();
  const duration = 1400;
  const frame = (now) => {
    const t = Math.min(1, (now - start) / duration);
    const eased = 1 - Math.pow(1 - t, 3);
    el.textContent = String(Math.round(target * eased));
    if (t < 1) requestAnimationFrame(frame);
  };
  el.textContent = "0";
  requestAnimationFrame(frame);
}

// Terminal demo: an illustrative /seo audit run, played when it comes into view.
function terminalRun(terminal) {
  const SPIN = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"];
  const agents = [
    ["seo-technical", "9 findings"],
    ["seo-content", "6 findings"],
    ["seo-performance", "4 findings"],
    ["seo-visual", "3 findings"],
    ["seo-geo", "5 findings"],
    ["seo-local", "4 findings"],
  ];
  const command = "/seo audit https://demo-bakery.co.uk --mode full";
  let timers = [];
  let running = false;

  const wait = (ms) =>
    new Promise((resolve) => timers.push(setTimeout(resolve, ms)));
  const line = (html = "") => {
    const div = document.createElement("div");
    div.className = "t-line";
    div.innerHTML = html;
    terminal.appendChild(div);
    return div;
  };
  const pad = (text, n) => text + " ".repeat(Math.max(1, n - text.length));

  function finalState() {
    terminal.innerHTML = "";
    line(`<span class="t-accent">&gt;</span> ${command}`);
    line(
      '<span class="t-dim">  Rendering homepage</span> <span class="t-ok">done</span>',
    );
    line('<span class="t-dim">  Business type:</span> local service');
    line('<span class="t-dim">  Crawled</span> 48 pages');
    agents.forEach(([name, result]) =>
      line(
        `  <span class="t-ok">✓</span> ${pad(name, 17)}<span class="t-dim">${result}</span>`,
      ),
    );
    line("");
    line('  Health score <span class="t-score">72/100</span>');
    line(
      '  <span class="t-ok">✓</span> FULL-AUDIT-REPORT.md  <span class="t-ok">✓</span> ACTION-PLAN.md  <span class="t-ok">✓</span> PDF report',
    );
  }

  async function play() {
    if (running) return;
    running = true;
    terminal.innerHTML = "";
    const prompt = line(
      '<span class="t-accent">&gt;</span> <span class="t-typed"></span><span class="t-caret"></span>',
    );
    const typed = prompt.querySelector(".t-typed");
    for (const ch of command) {
      typed.textContent += ch;
      await wait(28 + Math.random() * 40);
    }
    await wait(350);
    prompt.querySelector(".t-caret").remove();
    const render = line('<span class="t-dim">  Rendering homepage</span>');
    await wait(500);
    render.innerHTML += ' <span class="t-ok">done</span>';
    await wait(250);
    line('<span class="t-dim">  Business type:</span> local service');
    const crawl = line(
      '<span class="t-dim">  Crawling</span> <span class="t-n">0</span> pages',
    );
    const n = crawl.querySelector(".t-n");
    for (let i = 1; i <= 48; i += 1) {
      n.textContent = String(i);
      await wait(22);
    }
    crawl.innerHTML = '<span class="t-dim">  Crawled</span> 48 pages';
    await wait(250);
    const rows = agents.map(([name]) =>
      line(
        `  <span class="t-accent t-spin">${SPIN[0]}</span> ${pad(name, 17)}<span class="t-dim">running</span>`,
      ),
    );
    let frame = 0;
    const spinner = setInterval(() => {
      frame = (frame + 1) % SPIN.length;
      terminal
        .querySelectorAll(".t-spin")
        .forEach((el) => (el.textContent = SPIN[frame]));
    }, 80);
    timers.push(spinner);
    const order = [2, 0, 3, 5, 1, 4];
    for (const idx of order) {
      await wait(380 + Math.random() * 420);
      const [name, result] = agents[idx];
      rows[idx].innerHTML =
        `  <span class="t-ok">✓</span> ${pad(name, 17)}<span class="t-dim">${result}</span>`;
    }
    clearInterval(spinner);
    await wait(300);
    line("");
    const score = line('  Health score <span class="t-score">0/100</span>');
    const s = score.querySelector(".t-score");
    for (let v = 0; v <= 72; v += 2) {
      s.textContent = `${v}/100`;
      await wait(16);
    }
    s.textContent = "72/100";
    await wait(300);
    line(
      '  <span class="t-ok">✓</span> FULL-AUDIT-REPORT.md  <span class="t-ok">✓</span> ACTION-PLAN.md  <span class="t-ok">✓</span> PDF report',
    );
    running = false;
  }

  function reset() {
    timers.forEach((t) => {
      clearTimeout(t);
      clearInterval(t);
    });
    timers = [];
    running = false;
  }

  return { play, reset, finalState };
}

// The stand-alone demo (phones, tablets and no pinned layout): plays once
// when it comes into view.
const terminalDemo = document.getElementById("terminal-demo");
if (terminalDemo) {
  const run = terminalRun(terminalDemo);
  run.finalState();
  if (!reduceMotion && "IntersectionObserver" in window) {
    const tio = new IntersectionObserver(
      (entries) => {
        if (entries.some((e) => e.isIntersecting)) {
          tio.disconnect();
          run.play();
        }
      },
      { threshold: 0.35 },
    );
    tio.observe(terminalDemo);
  }
  terminalDemo
    .closest(".terminal")
    ?.querySelector(".terminal-replay")
    ?.addEventListener("click", () => {
      run.reset();
      if (reduceMotion) run.finalState();
      else run.play();
    });
}

// How it works on desktop: the terminal stays pinned while the steps scroll
// past, and shows the screen for whichever step crosses the middle of the
// window.
const pin = document.querySelector(".pin");
if (pin && "IntersectionObserver" in window) {
  const panes = [...pin.querySelectorAll(".pin-pane")];
  const steps = [...pin.querySelectorAll(".pin-steps > li")];
  const count = pin.querySelector(".pin-count");
  const bar = pin.querySelector(".pin-bar");
  const runPane = pin.querySelector(".terminal-run");
  const run = runPane && terminalRun(runPane);
  run?.finalState();
  let active = -1;
  const show = (index, replay = false) => {
    if (index === active && !replay) return;
    active = index;
    panes.forEach((pane, i) => {
      // Dropping the class first restarts the line-by-line animation.
      if (replay && i === index) {
        pane.classList.remove("is-active");
        void pane.offsetWidth;
      }
      pane.classList.toggle("is-active", i === index);
    });
    steps.forEach((step, i) => step.classList.toggle("is-active", i === index));
    count.textContent = `${index + 1} / ${steps.length}`;
    bar.style.width = `${((index + 1) / steps.length) * 100}%`;
    if (!run) return;
    run.reset();
    if (panes[index] === runPane && !reduceMotion) run.play();
    else run.finalState();
  };
  const pio = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) show(steps.indexOf(entry.target));
      });
    },
    { rootMargin: "-50% 0px -50% 0px" },
  );
  steps.forEach((step) => pio.observe(step));
  show(0);
  pin
    .querySelector(".terminal-replay")
    .addEventListener("click", () => show(active, true));
}

// PDF preview: scales an A4 page to fit, cycles pages while in view, and
// replays each page's charts when it becomes active.
const pdfFrame = document.querySelector(".pdf-frame");
if (pdfFrame) {
  const scaler = pdfFrame.querySelector(".pdf-scaler");
  const pages = [...pdfFrame.querySelectorAll(".pdf-page")];
  const tabs = [...document.querySelectorAll(".pdf-tab")];
  const DWELL = 5500;
  let current = 0;
  let timer = null;
  let inView = false;
  let paused = false;

  const fit = () =>
    scaler.style.setProperty("--s", String(pdfFrame.clientWidth / 600));
  fit();
  if ("ResizeObserver" in window) new ResizeObserver(fit).observe(pdfFrame);
  else window.addEventListener("resize", fit);

  const countIn = (page) => {
    page.querySelectorAll(".pdf-count").forEach((el) => {
      const target = Number(el.dataset.target || 0);
      if (reduceMotion) {
        el.textContent = String(target);
        return;
      }
      const start = performance.now();
      const step = (now) => {
        const t = Math.min(1, (now - start) / 1300);
        el.textContent = String(Math.round(target * (1 - Math.pow(1 - t, 3))));
        if (t < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    });
  };

  const schedule = () => {
    clearTimeout(timer);
    tabs.forEach((t) => t.classList.remove("is-timing"));
    if (!inView || paused || reduceMotion) return;
    const tab = tabs[current];
    void tab.offsetWidth;
    tab.classList.add("is-timing");
    timer = setTimeout(() => show((current + 1) % pages.length), DWELL);
  };

  function show(i) {
    const prev = pages[current];
    if (i !== current) {
      prev.classList.remove("is-active", "play");
      prev.classList.add("is-leaving");
      setTimeout(() => prev.classList.remove("is-leaving"), 700);
    }
    current = i;
    const page = pages[i];
    page.classList.remove("play");
    page.classList.add("is-active");
    requestAnimationFrame(() =>
      requestAnimationFrame(() => page.classList.add("play")),
    );
    countIn(page);
    tabs.forEach((t, n) => t.classList.toggle("is-active", n === i));
    schedule();
  }

  tabs.forEach((tab) =>
    tab.addEventListener("click", () => {
      paused = false;
      show(Number(tab.dataset.go));
    }),
  );
  const stage = document.querySelector(".pdf-stage");
  stage?.addEventListener("mouseenter", () => {
    paused = true;
    schedule();
  });
  stage?.addEventListener("mouseleave", () => {
    paused = false;
    schedule();
  });
  stage?.addEventListener("click", () => show((current + 1) % pages.length));

  pages[0].classList.add("is-active");
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          const was = inView;
          inView = entry.isIntersecting;
          if (inView && !was) show(current);
          if (!inView) schedule();
        });
      },
      { threshold: 0.3 },
    ).observe(pdfFrame);
  } else {
    show(0);
  }
}

// On phones the floating WhatsApp button hides while a primary button is on
// screen, so it never sits on top of one (the CSS only acts below 768px).
const waChat = document.getElementById("wa-chat");
const ctas = document.querySelectorAll("[data-cta]");
if (!ctas.length || !("IntersectionObserver" in window)) {
  waChat?.classList.remove("is-tucked");
} else if (waChat) {
  const visible = new Set();
  const cio = new IntersectionObserver((entries) => {
    entries.forEach((entry) =>
      entry.isIntersecting
        ? visible.add(entry.target)
        : visible.delete(entry.target),
    );
    waChat.classList.toggle("is-tucked", visible.size > 0);
  });
  ctas.forEach((cta) => cio.observe(cta));
}

// WhatsApp buttons (the floating one and any element with data-wa). The number
// is stored reversed and in pieces so it is not sitting in the page for
// scrapers; it is only put together on click.
document.addEventListener("click", (event) => {
  const trigger = event.target.closest?.("#wa-chat, [data-wa]");
  if (!trigger) return;
  const number = ["02446", "5048", "744"].join("").split("").reverse().join("");
  let message = "Hi Dan, I have a question about SEO Agent.";
  if (trigger.dataset.wa === "audit") {
    const site = document.getElementById("af-website")?.value.trim();
    message = `Hi Dan, I would like an SEO audit${site ? ` of ${site}` : " of my website"}.`;
  }
  track("whatsapp-click", { page: location.pathname });
  window.open(
    `https://wa.me/${number}?text=${encodeURIComponent(message)}`,
    "_blank",
    "noopener",
  );
});

// Audit request form. Posts to the form service without leaving the page;
// without JavaScript the form still submits normally.
const auditForm = document.getElementById("audit-form");
if (auditForm) {
  const button = document.getElementById("audit-submit");
  const errorBox = document.getElementById("audit-error");
  const success = document.getElementById("audit-success");
  const idleLabel = button.textContent;
  const websiteInput = document.getElementById("af-website");

  auditForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    errorBox.hidden = true;
    websiteInput.setCustomValidity("");

    const data = Object.fromEntries(new FormData(auditForm));
    if (data.botcheck) return;

    let site = String(data.website || "").trim();
    if (site && !/^https?:\/\//i.test(site)) site = `https://${site}`;
    let host = "";
    try {
      host = new URL(site).hostname;
      if (!host.includes(".")) throw new Error("no dot");
    } catch {
      websiteInput.setCustomValidity("Please enter a valid website address.");
      websiteInput.reportValidity();
      return;
    }
    data.website = site;
    data.subject = `SEO audit request: ${host}`;

    button.disabled = true;
    button.textContent = "Sending...";
    try {
      const response = await fetch(auditForm.action, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: JSON.stringify(data),
      });
      const result = await response.json();
      if (!response.ok || !result.success) throw new Error("rejected");
      track("audit-request");
      auditForm.hidden = true;
      success.hidden = false;
      success.focus();
    } catch {
      errorBox.hidden = false;
      button.disabled = false;
      button.textContent = idleLabel;
    }
  });
  websiteInput.addEventListener("input", () =>
    websiteInput.setCustomValidity(""),
  );
}

// White-label cover gallery: native swipe and scroll-snap, plus previous and
// next buttons that step one cover at a time and disable at either end.
document.querySelectorAll(".wl-gallery").forEach((gallery) => {
  const track = gallery.querySelector(".wl-track");
  const slides = [...track.querySelectorAll(".wl-slide")];
  const [prev, next] = gallery.querySelectorAll(".wl-nav");
  const max = () => track.scrollWidth - track.clientWidth;
  const offset = (i) =>
    Math.min(max(), slides[i].offsetLeft - slides[0].offsetLeft);
  let index = 0;
  let moving = null;

  // The cover nearest the current scroll position, once a scroll settles.
  const sync = () => {
    const x = track.scrollLeft;
    index = slides.reduce(
      (best, _, i) =>
        Math.abs(offset(i) - x) < Math.abs(offset(best) - x) ? i : best,
      0,
    );
    prev.disabled = x <= 2;
    next.disabled = x >= max() - 2;
  };

  const go = (dir) => {
    // Step from where the user is now, or from the pending target while a
    // button scroll is still running, so quick repeat clicks add up.
    if (!moving) sync();
    index = Math.max(0, Math.min(slides.length - 1, index + dir));
    while (index > 0 && offset(index) === offset(index - 1) && dir > 0) {
      index -= 1;
    }
    const left = offset(index);
    prev.disabled = left <= 2;
    next.disabled = left >= max() - 2;
    clearTimeout(moving);
    moving = setTimeout(() => {
      moving = null;
      sync();
    }, 700);
    track.scrollTo({ left, behavior: reduceMotion ? "auto" : "smooth" });
  };

  prev.addEventListener("click", () => go(-1));
  next.addEventListener("click", () => go(1));
  track.addEventListener(
    "scroll",
    () => {
      if (!moving) sync();
    },
    { passive: true },
  );
  // A swipe, drag or wheel takes over from any button-driven scroll.
  ["pointerdown", "touchstart", "wheel"].forEach((type) =>
    track.addEventListener(
      type,
      () => {
        clearTimeout(moving);
        moving = null;
      },
      { passive: true },
    ),
  );
  track.addEventListener("scrollend", () => {
    clearTimeout(moving);
    moving = null;
    sync();
  });
  window.addEventListener("resize", sync);
  sync();
});

// ---- Homepage character: pointer light, bento tiles and the compare slider.
const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)");

// Dot grid: the lit patch follows the pointer across the section.
document.querySelectorAll(".dot-field").forEach((field) => {
  field.addEventListener("pointermove", (event) => {
    if (!finePointer.matches) return;
    const box = field.getBoundingClientRect();
    field.style.setProperty("--dx", `${event.clientX}px`);
    field.style.setProperty("--dy", `${event.clientY - box.top + 48}px`);
  });
});

// Bento tiles: an ember light under the pointer, and the tile's little
// visual plays again each time the pointer arrives.
document.querySelectorAll(".bento-tile").forEach((tile) => {
  tile.addEventListener("pointermove", (event) => {
    const box = tile.getBoundingClientRect();
    tile.style.setProperty("--mx", `${event.clientX - box.left}px`);
    tile.style.setProperty("--my", `${event.clientY - box.top}px`);
  });
  tile.addEventListener("pointerenter", () => {
    const visual = tile.querySelector(".bv");
    if (!finePointer.matches || reduceMotion || !visual) return;
    if (!visual.classList.contains("in")) return;
    if (visual.classList.contains("report-card")) return countUp(visual);
    visual.classList.remove("in");
    void visual.offsetWidth; // restart the CSS animations
    visual.classList.add("in");
  });
});

// Compare slider: the range input is the control (so keyboard and touch work
// natively); the handle eases towards its value instead of snapping.
document.querySelectorAll(".compare").forEach((compare) => {
  const range = compare.querySelector(".compare-range");
  let pos = Number(range.value);
  let target = pos;
  let frame = 0;
  let touched = false;
  const paint = () => {
    compare.style.setProperty("--pos", `${pos}%`);
    compare.classList.toggle("at-start", pos < 22);
    compare.classList.toggle("at-end", pos > 78);
  };
  const tick = () => {
    pos += (target - pos) * 0.22;
    if (Math.abs(target - pos) < 0.05) pos = target;
    paint();
    frame = pos === target ? 0 : requestAnimationFrame(tick);
  };
  const moveTo = (value) => {
    target = value;
    if (reduceMotion) {
      pos = target;
      paint();
    } else if (!frame) frame = requestAnimationFrame(tick);
  };
  range.addEventListener("input", () => {
    touched = true;
    moveTo(Number(range.value));
  });
  paint();
  // A one-off sweep when it first comes into view, to show that it moves.
  if (reduceMotion || !("IntersectionObserver" in window)) return;
  const cio = new IntersectionObserver(
    (entries) => {
      if (!entries.some((entry) => entry.isIntersecting)) return;
      cio.disconnect();
      const home = Number(range.value);
      [
        [350, 74],
        [1150, home],
      ].forEach(([delay, value]) =>
        setTimeout(() => !touched && moveTo(value), delay),
      );
    },
    { threshold: 0.6 },
  );
  cio.observe(compare);
});

// Integrations hub: pointing at a tool in the list or the diagram lights up
// its wire.
document.querySelectorAll("[data-hub]").forEach((el) => {
  const group = el
    .closest("section")
    ?.querySelectorAll(`[data-hub="${el.dataset.hub}"]`);
  if (!group) return;
  const set = (on) => group.forEach((g) => g.classList.toggle("is-active", on));
  el.addEventListener("pointerenter", () => set(true));
  el.addEventListener("pointerleave", () => set(false));
});

// Sale prices (the SALE settings in tools/generate_pages.py). US visitors, by
// time zone or ?currency=usd, see dollars, as Polar charges them in dollars,
// and the end time in their own zone (e.g. "6:59pm EST"). ?currency=gbp forces
// pounds. Hiding the sale after it ends is done by a script in the <head>.
const US_TIME_ZONE =
  /^(America\/(New_York|Detroit|Kentucky|Indiana|Chicago|Menominee|North_Dakota|Denver|Boise|Phoenix|Los_Angeles|Anchorage|Juneau|Sitka|Metlakatla|Yakutat|Nome|Adak)|Pacific\/Honolulu|US\/)/;
if (document.querySelector("[data-usd], [data-sale-time]")) {
  const asked = new URLSearchParams(location.search)
    .get("currency")
    ?.toLowerCase();
  const inUS = US_TIME_ZONE.test(
    Intl.DateTimeFormat().resolvedOptions().timeZone || "",
  );
  if (asked === "usd" || (inUS && asked !== "gbp")) {
    document
      .querySelectorAll("[data-usd]")
      .forEach((el) => (el.textContent = el.dataset.usd));
  }
  if (inUS) {
    document.querySelectorAll("[data-sale-time]").forEach((el) => {
      el.textContent = new Date(el.dataset.saleTime)
        .toLocaleTimeString("en-US", {
          hour: "numeric",
          minute: "2-digit",
          timeZoneName: "short",
        })
        .replace(/\s?([AP])M/, (_, x) => `${x.toLowerCase()}m`);
    });
  }
}

// ---- Reading progress on blog posts -----------------------------------
// Browsers with scroll-driven animations fill the bar from CSS alone. This is
// only the fallback for the ones that do not, and it stays off when the visitor
// has asked for reduced motion, matching the CSS.
const readProgress = document.querySelector(".read-progress");
if (
  readProgress &&
  !reduceMotion &&
  !CSS.supports("animation-timeline", "scroll()")
) {
  let ticking = false;
  const paint = () => {
    ticking = false;
    const scrollable =
      document.documentElement.scrollHeight - window.innerHeight;
    const ratio = scrollable > 0 ? window.scrollY / scrollable : 0;
    readProgress.style.transform = `scaleX(${Math.min(1, Math.max(0, ratio))})`;
  };
  const onScroll = () => {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(paint);
  };
  addEventListener("scroll", onScroll, { passive: true });
  addEventListener("resize", onScroll, { passive: true });
  paint();
}
