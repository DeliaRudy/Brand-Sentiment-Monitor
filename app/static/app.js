/* Vibe Check front end: form, job polling and results rendering. No build step. */

const $ = (sel) => document.querySelector(sel);
const COLORS = { positive: "#1f9d6b", neutral: "#9a9aa3", negative: "#d6455d" };
const PLACEHOLDERS = {
  hashtag: "#sunwavefest", profile: "@sunwavefest", search: "sunwave festival tickets", url: "https://…",
};
let config = { min_context_chars: 200, scraping_enabled: true };
let charts = [];
let lastResult = null;

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

// ------------------------------------------------------------------ form

function addSource(platform = "tiktok", kind = "hashtag", value = "") {
  const row = $("#source-row").content.firstElementChild.cloneNode(true);
  row.querySelector(".platform").value = platform;
  row.querySelector(".kind").value = kind;
  const input = row.querySelector(".value");
  input.value = value;
  input.placeholder = PLACEHOLDERS[kind];
  row.querySelector(".kind").addEventListener("change", (e) => (input.placeholder = PLACEHOLDERS[e.target.value]));
  row.querySelector(".remove").addEventListener("click", () => row.remove());
  $("#sources").appendChild(row);
}

function readSources() {
  return [...document.querySelectorAll("#sources .source")]
    .map((r) => ({
      platform: r.querySelector(".platform").value,
      kind: r.querySelector(".kind").value,
      value: r.querySelector(".value").value.trim(),
    }))
    .filter((s) => s.value);
}

function updateCount() {
  const n = $("#context").value.trim().length;
  const min = config.min_context_chars;
  const el = $("#context-count");
  el.textContent = n >= min ? `${n} characters ✓` : `${n} / ${min} characters minimum`;
  el.classList.toggle("ok", n >= min);
}

async function loadConfig() {
  try {
    config = await (await fetch("/api/config")).json();
  } catch { /* keep defaults */ }
  $("#provider-name").textContent = { claude: "Claude", gemini: "Gemini", offline: "offline heuristics" }[config.provider] || config.provider;
  if (!config.scraping_enabled) {
    $("#use-sample").checked = true;
    $("#use-sample").disabled = true;
    $("#scrape-note").classList.remove("hidden");
  }
  if (config.access_code_required) $("#access-step").classList.remove("hidden");
  updateCount();
}

function showError(msg) { $("#form-error").textContent = msg || ""; }

async function submit(e) {
  e.preventDefault();
  showError("");
  const useSample = $("#use-sample").checked;
  const body = {
    title: $("#title").value.trim(),
    context: $("#context").value.trim(),
    mode: document.querySelector("input[name=mode]:checked").value,
    sources: readSources(),
    use_sample_data: useSample,
  };
  if (body.context.length < config.min_context_chars) {
    return showError(`Add a little more context: at least ${config.min_context_chars} characters.`);
  }
  if (!useSample && body.sources.length === 0) return showError("Add at least one source, or use the sample posts.");

  $("#run").disabled = true;
  try {
    const headers = { "Content-Type": "application/json" };
    const code = $("#access-code").value;
    if (code) headers["X-Access-Code"] = code;
    const res = await fetch("/api/checks", { method: "POST", headers, body: JSON.stringify(body) });
    const data = await res.json();
    if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Please check the form and try again.");
    $("#check-form").classList.add("hidden");
    $("#progress").classList.remove("hidden");
    poll(data.id);
  } catch (err) {
    showError(err.message);
  } finally {
    $("#run").disabled = false;
  }
}

async function poll(id) {
  try {
    const job = await (await fetch(`/api/checks/${id}`)).json();
    $("#progress-text").textContent = job.message || job.status;
    if (job.status === "done") return renderResults(job.result);
    if (job.status === "failed" || job.detail) {
      $("#progress").classList.add("hidden");
      $("#check-form").classList.remove("hidden");
      return showError(job.error || job.detail || "Something went wrong.");
    }
  } catch { /* network blip: keep polling */ }
  setTimeout(() => poll(id), 2000);
}

// ------------------------------------------------------------------ results

function insightList(el, items) {
  el.innerHTML = items.length
    ? items.map((i) => `<li><strong>${esc(i.title)}</strong>${esc(i.detail)}</li>`).join("")
    : `<li class="muted">Nothing stood out.</li>`;
}

function renderPosts(filter = "all") {
  const posts = lastResult.posts.filter((p) => filter === "all" || p.sentiment === filter);
  $("#r-posts").innerHTML = posts.map((p) => `
    <div class="post ${p.sentiment}">
      <div class="meta">
        <span>${esc(p.platform)}</span>
        ${p.author ? `<span>@${esc(String(p.author).replace(/^@/, ""))}</span>` : ""}
        ${p.created_at ? `<span>${new Date(p.created_at).toLocaleDateString()}</span>` : ""}
        <span>${esc(p.sentiment)} (${p.score > 0 ? "+" : ""}${p.score.toFixed(2)})</span>
        ${p.themes.map((t) => `<span class="tag">${esc(t)}</span>`).join("")}
        ${p.url ? `<a href="${esc(p.url)}" target="_blank" rel="noopener noreferrer">open ↗</a>` : ""}
      </div>
      <p>${esc(p.text)}</p>
    </div>`).join("") || `<p class="muted">No posts in this group.</p>`;
}

function themeColor(score) {
  return score > 0.15 ? COLORS.positive : score < -0.15 ? COLORS.negative : COLORS.neutral;
}

function renderCharts(r) {
  charts.forEach((c) => c.destroy());
  charts = [];
  if (!window.Chart) return;
  Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
  Chart.defaults.color = "#6b6b73";
  Chart.defaults.maintainAspectRatio = false;

  const tl = r.timeline;
  $("#timeline-empty").textContent = tl.length ? "" : "These posts have no dates, so there's no timeline.";
  if (tl.length) {
    charts.push(new Chart($("#timeline-chart"), {
      data: {
        labels: tl.map((b) => new Date(b.period + "T00:00:00").toLocaleDateString(undefined, { day: "numeric", month: "short" })),
        datasets: [
          { type: "bar", label: "Positive", data: tl.map((b) => b.positive), backgroundColor: COLORS.positive, stack: "s" },
          { type: "bar", label: "Neutral", data: tl.map((b) => b.neutral), backgroundColor: COLORS.neutral, stack: "s" },
          { type: "bar", label: "Negative", data: tl.map((b) => b.negative), backgroundColor: COLORS.negative, stack: "s" },
          { type: "line", label: "Average mood", data: tl.map((b) => b.avg_score), yAxisID: "y2", borderColor: "#1c1c1e", backgroundColor: "#1c1c1e", tension: 0.3 },
        ],
      },
      options: {
        interaction: { mode: "index", intersect: false },
        scales: {
          x: { stacked: true, grid: { display: false }, title: { display: true, text: "Week starting" } },
          y: { stacked: true, title: { display: true, text: "Posts" }, beginAtZero: true },
          y2: { position: "right", min: -1, max: 1, grid: { display: false }, title: { display: true, text: "Mood (−1 to +1)" } },
        },
      },
    }));
  }

  const c = r.sentiment_counts;
  charts.push(new Chart($("#mix-chart"), {
    type: "doughnut",
    data: {
      labels: ["Positive", "Neutral", "Negative"],
      datasets: [{ data: [c.positive, c.neutral, c.negative], backgroundColor: [COLORS.positive, COLORS.neutral, COLORS.negative], borderWidth: 2, borderColor: "#fff" }],
    },
    options: { cutout: "62%", plugins: { legend: { position: "bottom" } } },
  }));

  charts.push(new Chart($("#themes-chart"), {
    type: "bar",
    data: {
      labels: r.themes.map((t) => t.theme),
      datasets: [{ label: "Posts", data: r.themes.map((t) => t.count), backgroundColor: r.themes.map((t) => themeColor(t.avg_score)), borderRadius: 4, maxBarThickness: 22 }],
    },
    options: {
      indexAxis: "y",
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: { afterLabel: (ctx) => `Average mood ${r.themes[ctx.dataIndex].avg_score.toFixed(2)}` } },
      },
      scales: { x: { beginAtZero: true, grid: { display: false } }, y: { grid: { display: false } } },
    },
  }));
}

function renderResults(r) {
  lastResult = r;
  $("#progress").classList.add("hidden");
  $("#results").classList.remove("hidden");
  const goal = r.mode === "goal_match";
  const platforms = Object.entries(r.platforms).map(([k, v]) => `${v} ${k}`).join(" · ");
  $("#r-eyebrow").textContent = `${r.title} · ${goal ? "Goal match" : "Vibe over time"} · ${r.total_posts} posts (${platforms})${r.used_sample_data ? " · sample data" : ""}`;
  $("#r-headline").textContent = r.report.headline;
  $("#r-summary").textContent = r.report.summary;
  $("#r-vibe").textContent = r.report.vibe_score;
  $("#r-goal-wrap").classList.toggle("hidden", !goal || r.report.goal_alignment_score == null);
  $("#r-goal").textContent = r.report.goal_alignment_score ?? "";
  $("#h-highlights").textContent = goal ? "Where you're on track" : "What people love";
  $("#h-risks").textContent = goal ? "Gaps against your goals" : "Risks";
  insightList($("#r-highlights"), r.report.highlights);
  insightList($("#r-risks"), r.report.risks);
  insightList($("#r-recs"), r.report.recommendations);
  $("#r-warnings").innerHTML = r.warnings.length
    ? `<div class="warn"><strong>Some sources didn't return posts:</strong><br>${r.warnings.map(esc).join("<br>")}</div>` : "";
  renderPosts($("#post-filter").value);
  renderCharts(r);
  window.scrollTo({ top: 0, behavior: "smooth" });
}

// ------------------------------------------------------------------ export

function download(name, text, type) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type }));
  a.download = name;
  a.click();
  URL.revokeObjectURL(a.href);
}

function toCsv(posts) {
  const cols = ["created_at", "platform", "author", "sentiment", "score", "relevance", "themes", "likes", "comments", "shares", "url", "text"];
  const cell = (v) => `"${String(Array.isArray(v) ? v.join("; ") : v ?? "").replace(/"/g, '""')}"`;
  return [cols.join(","), ...posts.map((p) => cols.map((c) => cell(p[c])).join(","))].join("\n");
}

// ------------------------------------------------------------------ wire up

document.addEventListener("DOMContentLoaded", () => {
  addSource();
  loadConfig();
  $("#context").addEventListener("input", updateCount);
  $("#add-source").addEventListener("click", () => addSource());
  $("#fill-sample").addEventListener("click", () => {
    $("#title").value = "Sunwave Fest";
    $("#context").value = config.sample_context || "";
    updateCount();
  });
  $("#check-form").addEventListener("submit", submit);
  $("#post-filter").addEventListener("change", (e) => renderPosts(e.target.value));
  $("#export-json").addEventListener("click", () => download("vibe-check.json", JSON.stringify(lastResult, null, 2), "application/json"));
  $("#export-csv").addEventListener("click", () => download("vibe-check-posts.csv", toCsv(lastResult.posts), "text/csv"));
  $("#new-check").addEventListener("click", () => {
    $("#results").classList.add("hidden");
    $("#check-form").classList.remove("hidden");
  });
});
