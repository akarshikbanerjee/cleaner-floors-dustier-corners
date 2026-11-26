// Cleaner Floors, Dustier Corners: front end. Reads precomputed aggregates from data/.
const C = { NBER: "#2a78d6", arXiv: "#eb6834" };
const CHATGPT = "2022-11-30";
const fmt = (x, d = 2) => (x == null ? "–" : Number(x).toFixed(d));
const sgn = (x, d = 2) => (x == null ? "–" : (x > 0 ? "+" : "") + Number(x).toFixed(d));
const $ = (id) => document.getElementById(id);

const RIVALS = {
  H1: "Grammar tools in use before 2022; journal copy-editing changes; shifts in which countries' authors are in the sample.",
  H2: "Reference-list norms; longer appendices; better reference capture by OpenAlex over time.",
  H3: "More papers mechanically shrink nearest-neighbour distances; topic waves (COVID, inflation); shared wording without shared ideas.",
  H4: "A decline in theory share that began before 2022; growth of applied fields; changes in who posts working papers.",
  H5: "A change in the mix of fields; coding scales compressing at the top or bottom.",
  H6: "Career-stage proxies misclassify people with gaps or name changes; group composition shifts.",
  H7: "Exploratory; no rival list pre-stated.",
};
const CLAIMS = {
  H1: "Abstracts become more polished, more readable and more uniform, most for authors based in non-English-speaking countries.",
  H2: "Papers cover more ground: more references, methods and specifications.",
  H3: "Papers become less distinctive relative to the prior year, especially in crowded subfields.",
  H4: "The share of theoretical content falls relative to empirical and computational content.",
  H5: "The spread of depth measures widens, not just the mean.",
  H6: "The changes in H1–H5 differ by career stage and coding background.",
  H7: "Collaboration across career stages changes (exploratory).",
};
const MEASURE = {
  H1: "Primary: grammar-error rate (not yet computed). Shown: Flesch–Kincaid grade, lexical diversity.",
  H2: "References per paper (primary). Methods and specifications mentioned need LLM coding.",
  H3: "Mean distance to 10 nearest prior-year neighbours (embedding).",
  H4: "Share of papers coded as theory (LLM).",
  H5: "90th minus 10th percentile of references per paper; theory depth needs LLM coding.",
  H6: "Career stage and coding background from publication histories.",
  H7: "Share of teams mixing career stages.",
};
const VALID = {
  H1: "Readability formulas are deterministic; no validation needed. Grammar checker pending.",
  H2: "OpenAlex reference capture checked for coverage by year (see Methods).",
  H3: "Embedding model: BAAI bge-small-en-v1.5 (open). Hand-check of nearest neighbours pending.",
  H4: "Pending: hand-labelled set of ~200 papers, prompt-sensitivity and second-model checks.",
  H5: "As H2 for references; LLM depth codes pending validation.",
  H6: "Pending.",
  H7: "Pending.",
};

function badge(label) {
  const cls = label.split(/[ :(]/)[0];
  return `<span class="badge ${cls}">${label}</span>`;
}

function layout(ytitle, extra = {}) {
  return Object.assign({
    margin: { l: 56, r: 12, t: 8, b: 36 },
    paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
    font: { family: "Inter, system-ui, sans-serif", size: 12, color: "#52514e" },
    xaxis: { gridcolor: "rgba(0,0,0,0)", linecolor: "#cfcdc6", ticks: "outside", tickcolor: "#cfcdc6" },
    yaxis: { title: { text: ytitle, font: { size: 12 } }, gridcolor: "#eeece7", zeroline: false },
    showlegend: true, legend: { orientation: "h", y: 1.12, x: 0, font: { size: 12 } },
    hovermode: "x unified",
    shapes: [
      { type: "rect", xref: "x", yref: "paper", x0: "2022-12-01", x1: "2023-03-01", y0: 0, y1: 1, fillcolor: "#000", opacity: 0.05, line: { width: 0 } },
      { type: "line", xref: "x", yref: "paper", x0: CHATGPT, x1: CHATGPT, y0: 0, y1: 1, line: { color: "#7a7974", width: 1, dash: "dot" } },
    ],
    annotations: [{ xref: "x", yref: "paper", x: CHATGPT, y: 1, yanchor: "bottom", text: "ChatGPT released", showarrow: false, font: { size: 11, color: "#7a7974" }, xanchor: "right" }],
  }, extra);
}
const CFG = { displayModeBar: false, responsive: true };

function lines(id, series, ytitle, opts = {}) {
  const traces = [];
  for (const src of ["NBER", "arXiv"]) {
    const s = series[src];
    if (!s) continue;
    if (s.lo && !opts.noband) {
      traces.push({ x: s.x.concat([...s.x].reverse()), y: s.hi.concat([...s.lo].reverse()), fill: "toself", fillcolor: C[src] + "22", line: { width: 0 }, hoverinfo: "skip", showlegend: false });
    }
    traces.push({ x: s.x, y: s.y, name: src, mode: "lines", line: { color: C[src], width: 2, dash: opts.dash || "solid" },
      customdata: s.n, hovertemplate: `${src}: %{y:.${opts.d ?? 2}f} <span style="color:#7a7974">(n=%{customdata})</span><extra></extra>` });
  }
  if (opts.more) traces.push(...opts.more);
  Plotly.newPlot(id, traces, layout(ytitle, opts.layout), CFG);
}

function card(h, H) {
  const r = H[h];
  let body = "";
  const row = (name, x) => x ? `<dt>${name}</dt><dd class="num">pre ${fmt(x.pre)} → post ${fmt(x.post)}; change ${sgn(x.diff)} [${sgn(x.lo)}, ${sgn(x.hi)}] (n=${x.n_pre.toLocaleString()} / ${x.n_post.toLocaleString()})</dd>` : "";
  if (h === "H1") {
    const s = r.secondary;
    body += row("FK grade, NBER", s.fk_grade.nber) + row("FK grade, arXiv", s.fk_grade.arxiv) + row("FK grade SD, NBER", s.fk_grade.nber_sd)
      + row("Lexical diversity, NBER", s.mtld.nber);
    for (const [k, v] of Object.entries(r.by_country || {})) body += row("FK grade, " + k, v);
  } else if (r.nber) {
    body += row("NBER", r.nber) + row("arXiv", r.arxiv);
    if (r.trend_gap_nber != null) body += `<dt>NBER vs pre-trend</dt><dd class="num">${sgn(r.trend_gap_nber)} (post mean minus the pre-2022 linear trend extended forward)</dd>`;
    if (r.fixed_pool) body += row("Fixed pool, NBER", r.fixed_pool.nber) + row("Fixed pool, arXiv", r.fixed_pool.arxiv);
    if (r.crowded) body += row("Crowded subfields, NBER", r.crowded) + row("Other subfields, NBER", r.other);
  }
  return `<div class="hcard"><h4>${h} ${badge(r.label)}</h4><p class="claim">${CLAIMS[h]}</p><dl>
    <dt>Measure</dt><dd>${MEASURE[h]}</dd>${body}
    ${r.note ? `<dt>Note</dt><dd>${r.note}</dd>` : ""}
    <dt>Rival explanations</dt><dd>${RIVALS[h]}</dd>
    <dt>Validation</dt><dd>${VALID[h]}</dd></dl></div>`;
}

function headline(series, src, noun, d = 2, unit = "") {
  const s = series[src];
  const pre = s.x.map((x, i) => [x, s.y[i]]).filter(([x]) => x < "2022-12-01" && x >= "2021-12-01").map(([, y]) => y);
  const post = s.x.map((x, i) => [x, s.y[i]]).filter(([x]) => x >= "2023-03-01").map(([, y]) => y);
  const m = (a) => a.reduce((p, q) => p + q, 0) / a.length;
  const a = m(pre), b = m(post);
  const dir = Math.abs(b - a) / Math.abs(a) < 0.02 ? "was roughly flat" : b > a ? "rose" : "fell";
  return `${noun} in ${src} papers ${dir}: ${fmt(a, d)}${unit} in the year before ChatGPT vs ${fmt(b, d)}${unit} since March 2023`;
}

async function main() {
  const get = (f) => fetch("data/" + f + ".json").then((r) => r.json());
  const [meta, vol, H, ch] = await Promise.all(["meta", "volume", "hypotheses", "charts"].map(get));
  $("status").textContent = `Pilot · ${meta.n_papers.toLocaleString()} papers (NBER ${meta.by_source.NBER.toLocaleString()}, arXiv econ ${meta.by_source.arXiv.toLocaleString()}) · ${meta.first.slice(0, 4)}–${meta.last.slice(0, 7)} · updated ${meta.built}`;
  $("foot").textContent = `Built ${meta.built}. Descriptive analysis; no claims about causes.`;

  // scorecard
  $("scoretable").innerHTML = "<tr><th>#</th><th>Hypothesis</th><th>Result</th><th>Measure</th></tr>" +
    ["H1", "H2", "H3", "H4", "H5", "H6", "H7"].map((h) => `<tr><td>${h}</td><td>${CLAIMS[h]}</td><td>${badge(H[h].label)}</td><td>${MEASURE[h]}</td></tr>`).join("");
  for (const h of ["H1", "H2", "H3", "H4", "H5"]) $("card-" + h).innerHTML = card(h, H);

  // Section 1
  const q = vol.quarterly;
  const volS = {}; for (const s in q) volS[s] = { x: q[s].x, y: q[s].papers, n: q[s].papers };
  lines("c-vol", volS, "papers per quarter", { noband: true, d: 0 });
  const avg = (s, from, to) => { const v = volS[s].x.map((x, i) => [x, volS[s].y[i]]).filter(([x]) => x >= from && x < to).map(([, y]) => y); return v.reduce((a, b) => a + b, 0) / v.length; };
  $("h-vol").textContent = `Papers per quarter, year before ChatGPT vs since March 2023: arXiv econ ${fmt(avg("arXiv", "2021-12-01", "2022-12-01"), 0)} → ${fmt(avg("arXiv", "2023-03-01", "2100"), 0)}; NBER ${fmt(avg("NBER", "2021-12-01", "2022-12-01"), 0)} → ${fmt(avg("NBER", "2023-03-01", "2100"), 0)}`;
  const ppa = vol.papers_per_author;
  Plotly.newPlot("c-ppa", ["NBER", "arXiv"].map((s) => ({ x: ppa[s].x, y: ppa[s].y, name: s, mode: "lines+markers", marker: { size: 8, color: C[s], line: { color: "#fff", width: 2 } }, line: { color: C[s], width: 2 }, hovertemplate: `${s}: %{y:.3f}<extra></extra>` })),
    layout("papers per author per year", { hovermode: "x unified", shapes: [], annotations: [] }), CFG);
  const last = (s) => ppa[s].y[ppa[s].y.length - 2];
  $("h-ppa").textContent = `Papers per author per year: NBER ${fmt(ppa.NBER.y[ppa.NBER.x.indexOf(2022)], 2)} in 2022, ${fmt(last("NBER"), 2)} in ${ppa.NBER.x[ppa.NBER.x.length - 2]}`;
  const neS = {}; for (const s in q) neS[s] = { x: q[s].x, y: q[s].nonenglish_share.map((v) => v * 100), n: q[s].papers };
  lines("c-ne", neS, "% outside English-speaking countries", { noband: true, d: 1 });
  $("h-ne").textContent = headline(neS, "NBER", "The share of first authors outside English-speaking countries", 1, "%");

  // Section 2
  lines("c-fk", ch.fk_grade, "Flesch–Kincaid grade");
  $("h-fk").textContent = headline(ch.fk_grade, "NBER", "Reading grade level of abstracts", 1);
  lines("c-fksd", ch.fk_sd, "SD of grade level", { noband: true });
  $("h-fksd").textContent = headline(ch.fk_sd, "NBER", "Spread of grade level across abstracts", 2);
  lines("c-mk", ch.marker, "per 1,000 words", { d: 2 });
  $("h-mk").textContent = headline(ch.marker, "NBER", "Use of post-2022 marker words", 2);

  // Section 3
  lines("c-ref", ch.n_refs, "references per paper", { d: 1 });
  $("h-ref").textContent = headline(ch.n_refs, "NBER", "References per paper", 1);

  // Section 4
  const dashed = ["NBER", "arXiv"].filter((s) => ch.distinct_fixed[s]).map((s) => ({ x: ch.distinct_fixed[s].x, y: ch.distinct_fixed[s].y, name: s + " (fixed pool)", mode: "lines", line: { color: C[s], width: 2, dash: "dash" }, hovertemplate: `${s} fixed pool: %{y:.3f}<extra></extra>` }));
  lines("c-ds", ch.distinct, "distance to 10 nearest (cosine)", { d: 3, more: dashed });
  $("h-ds").textContent = headline(ch.distinct, "NBER", "Distance to nearest prior-year neighbours", 3);

  vacuum();
}

// ---------------- Robot Vacuum Model (stylized) ----------------
// Floor quality F = 0.85 + 0.15 d. Time saved S = 0.54 d.
// Corner quality C = 0.85 + d (0.5 r - 0.35). Extra floor (more output) = (1 - r) S.
function model(d, r) {
  return { F: 0.85 + 0.15 * d, C: Math.max(0, Math.min(1, 0.85 + d * (0.5 * r - 0.35))), extra: (1 - r) * 0.54 * d };
}
function vacuum() {
  const svg = $("room");
  const W = 400, H = 300, cell = 20;
  // deterministic dust specks
  let seed = 7; const rnd = () => ((seed = (seed * 9301 + 49297) % 233280) / 233280);
  const specks = Array.from({ length: 900 }, () => ({ x: rnd() * W, y: rnd() * H, k: rnd() }));
  const isCorner = (x, y) => {
    const cs = [[0, 0], [W, 0], [0, H], [W, H], [250, 0], [250, 120]]; // room corners + an inner wall corner
    return cs.some(([cx, cy]) => Math.hypot(x - cx, y - cy) < 62);
  };
  function draw() {
    const d = $("d").value / 100, r = $("r").value / 100, m = model(d, r);
    $("dv").textContent = Math.round(d * 100) + "%"; $("rv").textContent = Math.round(r * 100) + "%";
    let s = `<rect x="0" y="0" width="${W}" height="${H}" fill="#fbfaf7"/>`;
    for (let x = 0; x < W; x += cell) s += `<line x1="${x}" y1="0" x2="${x}" y2="${H}" stroke="#f0eee8"/>`;
    for (let y = 0; y < H; y += cell) s += `<line x1="0" y1="${y}" x2="${W}" y2="${y}" stroke="#f0eee8"/>`;
    for (const [cx, cy] of [[0, 0], [W, 0], [0, H], [W, H], [250, 0], [250, 120]])
      s += `<circle cx="${cx}" cy="${cy}" r="62" fill="#a58e6a" opacity=".08"/>`;
    // dust: a speck shows if k > cleanliness of its zone
    for (const p of specks) {
      const c = isCorner(p.x, p.y) ? m.C : m.F;
      if (p.k > c + 0.03) s += `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${isCorner(p.x, p.y) ? 2.2 : 1.6}" fill="#a58e6a" opacity=".75"/>`;
    }
    // walls
    s += `<path d="M2 2 H398 V298 H2 Z" fill="none" stroke="#3b3a37" stroke-width="4"/>`;
    s += `<path d="M250 2 V120" stroke="#3b3a37" stroke-width="4"/>`;
    // vacuum path (zig-zag across open floor; longer when more saved time goes to floor)
    const rows = 3 + Math.round(m.extra * 10);
    let path = "M70 70";
    for (let i = 0; i < rows; i++) { const y = 70 + i * (160 / Math.max(rows - 1, 1)); path += ` L${i % 2 ? 70 : 330} ${y.toFixed(0)}`; }
    s += `<path d="${path}" fill="none" stroke="#2a78d6" stroke-width="2" stroke-dasharray="4 4" opacity=".5"/>`;
    s += `<g transform="translate(200 150)"><circle r="20" fill="#2b2b2b"/><circle r="15" fill="#3a3a3a"/><circle cx="0" cy="-9" r="3" fill="#7fc3ff"/></g>`;
    s += `<text x="8" y="292" font-size="11" fill="#7a7974">Specks = unfinished work. Corners: shaded circles near walls.</text>`;
    svg.innerHTML = s;
    const meter = (name, v, color, txt) => `<div class="meter">${name} <b class="num">${txt ?? Math.round(v * 100) + "%"}</b><div class="bar"><div style="width:${Math.min(100, v * 100)}%;background:${color}"></div></div></div>`;
    $("meters").innerHTML = meter("Open floor done well", m.F, "#2a78d6") + meter("Corners done well", m.C, "#a58e6a") + meter("Extra floor covered (more output)", m.extra / 0.54, "#7a7974", "+" + Math.round(m.extra * 100) + "% of time");
    const ds = Array.from({ length: 21 }, (_, i) => i / 20);
    const tr = (rr, name, color, dash) => ({ x: ds.map((v) => v * 100), y: ds.map((v) => model(v, rr).C * 100), name, mode: "lines", line: { color, width: 2, dash }, hovertemplate: `${name}: %{y:.0f}%<extra></extra>` });
    Plotly.react("gapplot", [tr(0.9, "Careful author (90% reinvested)", "#1c5cab"), tr(0.1, "Less careful author (10%)", "#a58e6a", "dash"),
      { x: [d * 100], y: [m.C * 100], mode: "markers", name: "Your settings", marker: { size: 10, color: "#0b0b0b", line: { color: "#fff", width: 2 } }, hovertemplate: "Your settings: %{y:.0f}%<extra></extra>" }],
      { margin: { l: 44, r: 8, t: 52, b: 36 }, paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)", font: { size: 11, color: "#52514e" },
        xaxis: { title: { text: "% delegated to AI" }, range: [0, 100] }, yaxis: { title: { text: "corners done well (%)" }, range: [40, 101], gridcolor: "#eeece7" },
        legend: { orientation: "h", y: 1.38, x: 0 }, hovermode: "closest" }, CFG);
  }
  $("d").oninput = draw; $("r").oninput = draw;
  draw();
}

window.addEventListener("load", main);
