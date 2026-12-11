(() => {
  const D = window.GTA6_DATA;
  if (!D) return;

  const PLAT_NAMES = ["YouTube", "Reddit", "TikTok", "X / Twitter"];
  const PLAT_COLORS = ["#ff4f79", "#ffbe46", "#2ee6d6", "#9b87ff"];
  const DOM_NAMES = [
    "Unregisterable Vehicles",
    "Vehicle Reg. Mechanics",
    "Money Duplication",
    "God Mode / OOB",
    "Other / Technical",
  ];
  const ERA_NAMES = ["Pre-Launch", "Launch v1.002", "Patch 1.003.000", "Patch 1.003.001"];
  const SVG_NS = "http://www.w3.org/2000/svg";

  function el(tag, attrs = {}, text = null) {
    const n = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (text !== null) n.textContent = text;
    return n;
  }

  // =========================================================================
  // 1. HERO TELEMETRY: PATCH COMPLEXITY RATCHET SVG
  // =========================================================================
  const ERA_INFO = {
    launch_1_002: {
      title: "Launch Window · v1.002 (Nov 19–29, 2026)",
      note: "Early discovery phase: simpler 1–2 step exploits and registration guides dominate (complexity 1.43/3), with the highest baseline causal explanation (0.46/3). Only 20.6% mention patches.",
    },
    patch_1_003_000: {
      title: "First Major Title Update · v1.003.000 (Nov 30–Dec 7, 2026)",
      note: "Rockstar ships 117 fixes targeting Chapter 3 character-switching and progression bugs. Surviving exploit recipes climb in procedural complexity (1.73/3) while causal explanation drops (0.35/3); 33.6% mention patches.",
    },
    patch_1_003_001: {
      title: "Exploit Hotfix · v1.003.001 (Dec 8–10, 2026)",
      note: "Rockstar patches a major money exploit, phone-clipping OOB bugs, and Mod Shop traps. Post-patch workarounds hit peak complexity (1.98/3) and 50.9% mention patches—yet causal explanation falls to its lowest point (0.30/3).",
    },
  };

  const ratchetSvg = document.getElementById("ratchet-svg");
  const eraKeys = ["launch_1_002", "patch_1_003_000", "patch_1_003_001"];
  const eraXs = [95, 290, 485];
  const yScaleR = (v) => 185 - (v / 2.35) * 145;

  function renderRatchetSvg(activeEra) {
    ratchetSvg.innerHTML = "";
    // Horizontal grid
    [0, 0.5, 1.0, 1.5, 2.0].forEach((v) => {
      const y = yScaleR(v);
      ratchetSvg.appendChild(el("line", { x1: 48, x2: 530, y1: y, y2: y, stroke: "#232c47", "stroke-dasharray": v === 0 ? "" : "3 4" }));
      ratchetSvg.appendChild(el("text", { x: 40, y: y + 4, fill: "#6c7794", "font-size": 10.5, "font-family": "ui-monospace,monospace", "text-anchor": "end" }, v.toFixed(1)));
    });
    // Vertical era dividers
    eraXs.forEach((x, i) => {
      const isAct = eraKeys[i] === activeEra;
      ratchetSvg.appendChild(el("line", { x1: x, x2: x, y1: 28, y2: 188, stroke: isAct ? "rgba(46,230,214,.4)" : "#1e253b", "stroke-width": isAct ? 1.5 : 1 }));
      ratchetSvg.appendChild(el("text", { x, y: 206, fill: isAct ? "#f3f1ea" : "#8893ae", "font-size": 11, "font-weight": isAct ? 700 : 500, "font-family": "ui-monospace,monospace", "text-anchor": "middle" }, ["Nov 19–29", "Nov 30–Dec 7", "Dec 8–10"][i]));
    });

    const compPts = eraKeys.map((k, i) => [eraXs[i], yScaleR(D.patch_eras[k].mean_procedural_complexity), D.patch_eras[k].mean_procedural_complexity]);
    const causPts = eraKeys.map((k, i) => [eraXs[i], yScaleR(D.patch_eras[k].mean_causal_depth), D.patch_eras[k].mean_causal_depth]);

    // Shaded gap polygon between Complexity and Causal Depth
    const polyPts = [...compPts.map((p) => `${p[0]},${p[1]}`), ...[...causPts].reverse().map((p) => `${p[0]},${p[1]}`)].join(" ");
    ratchetSvg.appendChild(el("polygon", { points: polyPts, fill: "rgba(46,230,214,.07)" }));

    // Curves
    ratchetSvg.appendChild(el("polyline", { points: compPts.map((p) => `${p[0]},${p[1]}`).join(" "), fill: "none", stroke: "#2ee6d6", "stroke-width": 3, "stroke-linecap": "round" }));
    ratchetSvg.appendChild(el("polyline", { points: causPts.map((p) => `${p[0]},${p[1]}`).join(" "), fill: "none", stroke: "#ff4f79", "stroke-width": 2.8, "stroke-dasharray": "6 4", "stroke-linecap": "round" }));

    // Legend top-left
    ratchetSvg.appendChild(el("circle", { cx: 64, cy: 16, r: 4.5, fill: "#2ee6d6" }));
    ratchetSvg.appendChild(el("text", { x: 74, y: 20, fill: "#2ee6d6", "font-size": 11.5, "font-weight": 700 }, "Procedural Complexity (↑)"));
    ratchetSvg.appendChild(el("circle", { cx: 256, cy: 16, r: 4.5, fill: "#ff4f79" }));
    ratchetSvg.appendChild(el("text", { x: 266, y: 20, fill: "#ff4f79", "font-size": 11.5, "font-weight": 700 }, "Causal Mechanism Depth (↓)"));

    // Nodes + value callouts
    eraKeys.forEach((k, i) => {
      const isAct = k === activeEra;
      const [cx, cy, cv] = compPts[i];
      const [kx, ky, kv] = causPts[i];
      const cNode = el("circle", { cx, cy, r: isAct ? 7.5 : 5.5, fill: "#090b12", stroke: "#2ee6d6", "stroke-width": isAct ? 3 : 2.2, style: "cursor:pointer" });
      const kNode = el("circle", { cx: kx, cy: ky, r: isAct ? 7 : 5, fill: "#090b12", stroke: "#ff4f79", "stroke-width": isAct ? 3 : 2.2, style: "cursor:pointer" });
      cNode.addEventListener("click", () => selectEra(k));
      kNode.addEventListener("click", () => selectEra(k));
      ratchetSvg.appendChild(cNode);
      ratchetSvg.appendChild(kNode);
      ratchetSvg.appendChild(el("text", { x: cx, y: cy - 12, fill: "#2ee6d6", "font-size": 12, "font-weight": 700, "font-family": "ui-monospace,monospace", "text-anchor": "middle" }, (cv + 1e-9).toFixed(2)));
      ratchetSvg.appendChild(el("text", { x: kx, y: ky - 11, fill: "#ff4f79", "font-size": 12, "font-weight": 700, "font-family": "ui-monospace,monospace", "text-anchor": "middle" }, (kv + 1e-9).toFixed(2)));
    });
  }

  const eraBtns = document.querySelectorAll(".era-btn");
  const eraDetail = document.getElementById("era-detail");
  function selectEra(eraKey) {
    eraBtns.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.era === eraKey)));
    renderRatchetSvg(eraKey);
    const info = ERA_INFO[eraKey];
    const st = D.patch_eras[eraKey];
    eraDetail.innerHTML = `<b>${info.title}</b><br>${info.note} <span style="display:block;margin-top:6px;font:600 12px/1.3 var(--mono);color:var(--gold)">n=${st.n} artifacts · Epistemic Norms ${st.mean_epistemic_norms.toFixed(2)}/2 · Patch mentions ${st.pct_mentions_patch_kw}%</span>`;
  }
  eraBtns.forEach((b) => b.addEventListener("click", () => selectEra(b.dataset.era)));
  selectEra("patch_1_003_001");

  // =========================================================================
  // 2. INTERACTIVE 922-ARTIFACT EFFICIENCY VS INNOVATION SCATTER PLOT
  // =========================================================================
  const scatterSvg = document.getElementById("scatter-svg");
  const quadCount = document.getElementById("quad-count");
  const quadBlind = document.getElementById("quad-blind");
  const quadBlindLbl = document.getElementById("quad-blind-lbl");
  const pointCard = document.getElementById("point-card");
  const filterBtns = document.querySelectorAll("#scatter-filters .chip");

  // Deterministic tiny jitter so overlapping rounded points breathe cleanly
  function jitter(idx, salt) {
    const x = Math.sin(idx * 12.9898 + salt * 78.233) * 43758.5453;
    return (x - Math.floor(x) - 0.5) * 0.08;
  }

  const sx = (v) => 58 + (Math.max(0, Math.min(3, v)) / 3) * 556;
  const sy = (v) => 368 - (Math.max(0, Math.min(3, v)) / 3) * 336;

  function matchesFilter(pt, flt) {
    if (flt === "all") return true;
    if (flt.startsWith("plat:")) return pt[0] === Number(flt.split(":")[1]);
    if (flt.startsWith("dom:")) return pt[1] === Number(flt.split(":")[1]);
    if (flt === "flag:tech") return (pt[7] & 1) !== 0;
    if (flt === "flag:gtagl") return (pt[7] & 2) !== 0;
    return true;
  }

  function showPoint(pt) {
    const plat = PLAT_NAMES[pt[0]];
    const dom = DOM_NAMES[pt[1]];
    const era = ERA_NAMES[pt[2]];
    const creator = pt[8] || "Public creator";
    const url = pt[9];
    pointCard.innerHTML = `
      <h4>${plat} · ${dom}</h4>
      <p><strong>${creator}</strong> <span style="color:var(--muted)">(${era})</span></p>
      <div class="p-stats">
        <div>Complexity: <b>${pt[3].toFixed(2)} / 3</b></div>
        <div>Causal Depth: <b>${pt[4].toFixed(2)} / 3</b></div>
        <div>Worked Ex.: <b>${pt[5].toFixed(2)} / 3</b></div>
        <div>Clickbait Hype: <b>${pt[6].toFixed(2)} / 3</b></div>
      </div>
      ${url ? `<a href="${url}" target="_blank" rel="noopener noreferrer">Open original ${plat} source ↗</a>` : ""}
    `;
  }

  function renderScatter(flt) {
    filterBtns.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.filter === flt)));
    scatterSvg.innerHTML = "";

    // Quadrant tint boxes
    scatterSvg.appendChild(el("rect", { x: sx(1.5), y: sy(1.5), width: sx(3) - sx(1.5), height: sy(0) - sy(1.5), fill: "rgba(255,79,121,.065)" }));
    scatterSvg.appendChild(el("rect", { x: sx(1.5), y: sy(3), width: sx(3) - sx(1.5), height: sy(1.5) - sy(3), fill: "rgba(46,230,214,.05)" }));

    // Grid & axes
    [0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0].forEach((v) => {
      const x = sx(v), y = sy(v);
      const isMid = v === 1.5;
      scatterSvg.appendChild(el("line", { x1: 58, x2: 614, y1: y, y2: y, stroke: isMid ? "#46557d" : "#1b2236", "stroke-dasharray": isMid ? "5 4" : "" }));
      scatterSvg.appendChild(el("line", { x1: x, x2: x, y1: 32, y2: 368, stroke: isMid ? "#46557d" : "#1b2236", "stroke-dasharray": isMid ? "5 4" : "" }));
      if (v % 1 === 0 || v === 1.5) {
        scatterSvg.appendChild(el("text", { x: 48, y: y + 4, fill: "#7d89a8", "font-size": 10.5, "font-family": "ui-monospace,monospace", "text-anchor": "end" }, v.toFixed(1)));
        scatterSvg.appendChild(el("text", { x, y: 386, fill: "#7d89a8", "font-size": 10.5, "font-family": "ui-monospace,monospace", "text-anchor": "middle" }, v.toFixed(1)));
      }
    });

    // Axis titles & quadrant callouts
    scatterSvg.appendChild(el("text", { x: 336, y: 408, fill: "#9aa5bf", "font-size": 11.5, "font-weight": 600, "text-anchor": "middle" }, "Procedural Complexity of Glitch / Task (0–3) →"));
    scatterSvg.appendChild(el("text", { x: 18, y: 200, fill: "#9aa5bf", "font-size": 11.5, "font-weight": 600, "text-anchor": "middle", transform: "rotate(-90 18 200)" }, "Causal Mechanism Depth / 'Why' (0–3) →"));
    scatterSvg.appendChild(el("text", { x: 604, y: 52, fill: "#2ee6d6", "font-size": 11, "font-weight": 700, "font-family": "ui-monospace,monospace", "text-anchor": "end" }, "ADAPTIVE EXPERTISE ZONE (0.0% of glitches)"));
    scatterSvg.appendChild(el("text", { x: 604, y: 215, fill: "#ff4f79", "font-size": 11, "font-weight": 700, "font-family": "ui-monospace,monospace", "text-anchor": "end" }, "BLIND 'SYMBOL PUSHING' ZONE"));

    // Legend
    PLAT_NAMES.forEach((nm, i) => {
      const lx = 70 + i * 95;
      scatterSvg.appendChild(el("circle", { cx: lx, cy: 17, r: 4, fill: PLAT_COLORS[i] }));
      scatterSvg.appendChild(el("text", { x: lx + 8, y: 21, fill: "#9aa5bf", "font-size": 11 }, nm));
    });

    // Draw background (dimmed) then active points
    const activePts = [];
    D.points.forEach((pt, idx) => {
      const hit = matchesFilter(pt, flt);
      if (hit) activePts.push([pt, idx]);
      else {
        scatterSvg.appendChild(el("circle", {
          cx: sx(pt[3] + jitter(idx, 1)),
          cy: sy(pt[4] + jitter(idx, 2)),
          r: 2.3,
          fill: "#3a4564",
          opacity: 0.22,
        }));
      }
    });

    activePts.forEach(([pt, idx]) => {
      const c = el("circle", {
        class: "scatter-dot",
        cx: sx(pt[3] + jitter(idx, 1)),
        cy: sy(pt[4] + jitter(idx, 2)),
        r: flt === "all" ? 3.2 : 4.2,
        fill: PLAT_COLORS[pt[0]],
        opacity: flt === "all" ? 0.72 : 0.88,
      });
      c.addEventListener("mouseenter", () => showPoint(pt));
      c.addEventListener("click", () => {
        showPoint(pt);
        if (pt[9]) window.open(pt[9], "_blank", "noopener,noreferrer");
      });
      scatterSvg.appendChild(c);
    });

    // Update stats
    const highC = activePts.filter(([p]) => p[3] >= 1.5);
    const lowCaus = highC.filter(([p]) => p[4] < 1.0);
    quadCount.textContent = activePts.length.toLocaleString();
    if (highC.length > 0) {
      quadBlind.textContent = ((100 * lowCaus.length) / highC.length).toFixed(1) + "%";
      quadBlindLbl.textContent = `of ${highC.length} high-complexity items (≥1.5) in this slice score <1.0 on causal depth`;
    } else {
      const meanC = activePts.reduce((a, [p]) => a + p[4], 0) / Math.max(1, activePts.length);
      quadBlind.textContent = meanC.toFixed(2);
      quadBlindLbl.textContent = "mean causal mechanism depth (0–3) in this slice";
    }
  }
  filterBtns.forEach((b) => b.addEventListener("click", () => renderScatter(b.dataset.filter)));
  renderScatter("all");

  // =========================================================================
  // 3. BEFORE VS. AFTER PATCH INTERACTIVE DUMBBELL CHART
  // =========================================================================
  const DECAY_ROWS = [
    { key: "patch_or_edge_case_audit", src: "response_types", lbl: "Patch / Edge-Case Audit", abcs: "ABCs Ch. C & U", quote: "“Patched in 1.003.001 on PS5 — the trailer police truck no longer lets you drive into Pay 'n' Spray.”", note: "Patch auditing nearly doubles (+12.3 pp) as latecomers discover exploits broken by Title Update 1.003.001." },
    { key: "challenges_or_debunks_claim", src: "binary_metrics", lbl: "Challenges / Debunks Claim", abcs: "ABCs Ch. U (Undoing)", quote: "“Clickbait — Rockstar hotfixed this two days ago and the pinned comment still claims it works.”", note: "Skepticism and claim debunking surge by +8.7 pp in newest comments as outdated tutorials stay ranked in search." },
    { key: "frustrated_stuck", src: "efficacy", lbl: "Frustrated / Stuck Efficacy", abcs: "ABCs Ch. Y (Yes I Can)", quote: "“Spent an hour farming the sheriff spawn in Port Gellhorn and it despawned anyway. Giving up.”", note: "Learner frustration rises nearly 50% relative (10.7% → 15.9%) when brittle recipes fail without causal mental models." },
    { key: "mastery_confident", src: "efficacy", lbl: "Mastery / Confident Efficacy", abcs: "ABCs Ch. Y (Yes I Can)", quote: "“Got the unmarked Bison registered on my second attempt—stored safely in my La Perle garage!”", note: "Expressed mastery drops sharply (−5.5 pp) between the early upvoted wave and post-patch arrivals." },
    { key: "peer_teaching_scaffolding", src: "response_types", lbl: "Peer Teaching / Scaffolding", abcs: "ABCs Ch. T & L", quote: "“You have to finish Randy's Chapter 3 mission for the Keyless Cloner first, then unhook the trailer outside.”", note: "Early helpful peers move on to newer glitches, causing peer-scaffolding rates to fall by −7.9 pp right when novices need help most." },
    { key: "reports_empirical_test", src: "binary_metrics", lbl: "Firsthand Empirical Test", abcs: "ABCs Ch. H & F", quote: "“Tested on Xbox Series X v1.0.3.1 — still works for monster trucks if you reload near the boundary.”", note: "Roughly a third of commenters across both streams run hands-on empirical verification tests in their own playthroughs." },
  ];

  const dbList = document.getElementById("dumbbell-list");
  const dbDetail = document.getElementById("decay-detail");

  function fmtP(p) {
    if (p < 1e-12) return "p < 10⁻¹²";
    if (p < 1e-6) return "p < 10⁻⁶";
    if (p < 0.001) return "p < 0.001";
    if (p < 0.01) return "p < 0.01";
    return "p = " + p.toFixed(3);
  }

  function renderDecayDetail(idx) {
    const item = DECAY_ROWS[idx];
    const row = D.top_vs_newest[item.src][item.key];
    document.querySelectorAll(".db-row").forEach((r, i) => r.setAttribute("aria-selected", String(i === idx)));
    const sign = row.diff_pp > 0 ? "+" : "";
    dbDetail.innerHTML = `
      <span class="tag-mono coral">${item.abcs} · ${fmtP(row.p)}</span>
      <h3 style="margin-top:10px;font-size:23px;font-family:News,Georgia,serif">${item.lbl}</h3>
      <div style="display:flex;gap:18px;margin-top:14px;font:700 14px/1.2 var(--mono)">
        <div><span style="color:var(--cyan)">● Top (Early):</span> ${row.top_pct.toFixed(1)}%</div>
        <div><span style="color:var(--coral)">● Newest:</span> ${row.newest_pct.toFixed(1)}%</div>
        <div><span style="color:var(--gold)">Δ ${sign}${row.diff_pp.toFixed(1)} pp</span></div>
      </div>
      <blockquote>${item.quote}</blockquote>
      <p style="font-size:14.5px">${item.note}</p>
      <p style="font-size:12.5px;color:var(--dim);margin-top:12px">Matched sample: ${D.top_vs_newest.n_dual_stream_videos} YouTube videos · ${D.top_vs_newest.n_top_comments.toLocaleString()} top vs. ${D.top_vs_newest.n_newest_comments.toLocaleString()} newest top-level comments. Quotes are illustrative composites to preserve viewer privacy.</p>
    `;
  }

  dbList.innerHTML = "";
  DECAY_ROWS.forEach((item, idx) => {
    const row = D.top_vs_newest[item.src][item.key];
    const x1 = (row.top_pct / 40) * 100;
    const x2 = (row.newest_pct / 40) * 100;
    const left = Math.min(x1, x2);
    const width = Math.max(0.8, Math.abs(x2 - x1));
    const isUp = row.diff_pp > 0;
    const sign = isUp ? "+" : "";

    const div = document.createElement("div");
    div.className = "db-row";
    div.setAttribute("role", "option");
    div.innerHTML = `
      <div class="db-label">${item.lbl}<small>${item.abcs}</small></div>
      <div>
        <svg viewBox="0 0 260 34" width="100%" height="34" aria-hidden="true">
          <line x1="6" x2="254" y1="17" y2="17" stroke="#232c47" stroke-width="2" stroke-linecap="round"/>
          <line x1="${6 + left * 2.48}" x2="${6 + (left + width) * 2.48}" y1="17" y2="17" stroke="${isUp ? "#ff4f79" : "#2ee6d6"}" stroke-width="4" stroke-linecap="round"/>
          <circle cx="${6 + x1 * 2.48}" cy="17" r="5.5" fill="#2ee6d6" stroke="#090b12" stroke-width="1.5"/>
          <circle cx="${6 + x2 * 2.48}" cy="17" r="6" fill="#ff4f79" stroke="#090b12" stroke-width="1.5"/>
        </svg>
      </div>
      <div class="db-delta ${isUp ? "up" : "down"}">${sign}${row.diff_pp.toFixed(1)} pp<small>${row.top_pct.toFixed(1)}% → ${row.newest_pct.toFixed(1)}%</small></div>
    `;
    div.addEventListener("click", () => renderDecayDetail(idx));
    dbList.appendChild(div);
  });
  renderDecayDetail(0);

  // =========================================================================
  // 4. INTERACTIVE SVG PEER-TUTORING DYAD FLOW + DEPTH-1 LIFT
  // =========================================================================
  const dyadSvg = document.getElementById("dyad-svg");
  const dyadCallout = document.getElementById("dyad-callout");
  const dyadChips = document.querySelectorAll("#dyad-chips .chip");
  const CHILD_ORDER = [
    { key: "peer_teaching_scaffolding", lbl: "Peer Teaching / Scaffolding", color: "#2ee6d6" },
    { key: "troubleshooting_failure", lbl: "Follow-up Question / Stuck", color: "#ffbe46" },
    { key: "patch_or_edge_case_audit", lbl: "Patch / Edge-Case Audit", color: "#ff4f79" },
    { key: "replication_success", lbl: "Success Confirmation", color: "#5ce68a" },
    { key: "causal_theorizing_or_transfer", lbl: "Causal / Transfer Idea", color: "#9b87ff" },
    { key: "social_appreciation_or_hype", lbl: "Thanks / Social / Other", color: "#6c7794" },
  ];
  const PARENT_LBL = {
    troubleshooting_failure: "Stuck / Question",
    peer_teaching_scaffolding: "Peer Teaching",
    patch_or_edge_case_audit: "Patch Audit",
    causal_theorizing_or_transfer: "Causal / Transfer",
    replication_success: "Success Report",
  };

  function renderDyadFlow(pKey) {
    dyadChips.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.parent === pKey)));
    const info = D.dyads.by_parent_type[pKey];
    if (!info) return;
    dyadSvg.innerHTML = "";

    // Left source node
    dyadSvg.appendChild(el("rect", { x: 10, y: 112, width: 170, height: 106, rx: 16, fill: "#181e32", stroke: "#2ee6d6", "stroke-width": 1.8 }));
    dyadSvg.appendChild(el("text", { x: 95, y: 146, fill: "#2ee6d6", "font-size": 10.5, "font-weight": 700, "font-family": "ui-monospace,monospace", "text-anchor": "middle" }, "PARENT COMMENT"));
    dyadSvg.appendChild(el("text", { x: 95, y: 171, fill: "#f3f1ea", "font-size": 15.5, "font-weight": 700, "text-anchor": "middle" }, PARENT_LBL[pKey]));
    dyadSvg.appendChild(el("text", { x: 95, y: 194, fill: "#9aa5bf", "font-size": 12, "font-family": "ui-monospace,monospace", "text-anchor": "middle" }, `${info.n_replies.toLocaleString()} direct replies`));

    const startX = 180, endX = 432;
    CHILD_ORDER.forEach((ch, i) => {
      let pct = (info.child_dist[ch.key] || 0) * 100;
      if (ch.key === "social_appreciation_or_hype") pct += (info.child_dist["off_topic_or_spam"] || 0) * 100;
      const ty = 32 + i * 53;
      const sy0 = 132 + i * 13;
      const sw = Math.max(2.5, pct * 0.62);

      const d = `M ${startX} ${sy0} C ${startX + 115} ${sy0}, ${endX - 115} ${ty}, ${endX} ${ty}`;
      dyadSvg.appendChild(el("path", { d, fill: "none", stroke: ch.color, "stroke-width": sw, opacity: Math.max(0.22, Math.min(0.88, pct / 34)) }));

      // Right pill node
      dyadSvg.appendChild(el("rect", { x: endX, y: ty - 18, width: 238, height: 36, rx: 10, fill: "#181e32", stroke: pct >= 20 ? ch.color : "#26304d", "stroke-width": pct >= 20 ? 1.6 : 1 }));
      dyadSvg.appendChild(el("circle", { cx: endX + 14, cy: ty, r: 4.5, fill: ch.color }));
      dyadSvg.appendChild(el("text", { x: endX + 26, y: ty + 4, fill: "#f3f1ea", "font-size": 12.5, "font-weight": 600 }, ch.lbl));
      dyadSvg.appendChild(el("text", { x: endX + 228, y: ty + 4, fill: ch.color, "font-size": 12.5, "font-weight": 700, "font-family": "ui-monospace,monospace", "text-anchor": "end" }, pct.toFixed(1) + "%"));
    });

    dyadCallout.innerHTML = `<strong>${info.child_corrective_fb_pct.toFixed(1)}%</strong> of direct replies deliver actionable corrective feedback, and <strong>${info.child_op_reply_pct.toFixed(1)}%</strong> come from the original poster or video creator.`;
  }
  dyadChips.forEach((b) => b.addEventListener("click", () => renderDyadFlow(b.dataset.parent)));
  renderDyadFlow("troubleshooting_failure");

  // Depth-0 vs Depth>=1 Lift cards
  const liftGrid = document.getElementById("lift-grid");
  const liftMeta = [
    { k: "tiktok", name: "TikTok · 2.5× Hidden Tutoring", hi: true },
    { k: "reddit", name: "Reddit · Highest OP Tutoring", hi: false },
    { k: "youtube", name: "YouTube · Broad Depth-0 & 1", hi: false },
  ];
  liftGrid.innerHTML = liftMeta
    .map(({ k, name, hi }) => {
      const r = D.depth_lift[k];
      return `
        <div class="lift-card ${hi ? "highlight" : ""}">
          <div class="lift-top">${name}<span>${r.peer_teaching_d0_pct.toFixed(1)}% → ${r.peer_teaching_d1_pct.toFixed(1)}%</span></div>
          <div class="lift-bar-wrap">
            <div class="lift-bar"><i style="width:${r.peer_teaching_d0_pct * 3.2}%;background:#6c7794"></i></div>
            <div class="lift-bar"><i style="width:${r.peer_teaching_d1_pct * 3.2}%;background:${hi ? "#2ee6d6" : "#ffbe46"}"></i></div>
          </div>
          <div class="lift-sub">Depth 0 (n=${r.n_depth0.toLocaleString()}) vs. Depth ≥1 (n=${r.n_depth1plus.toLocaleString()}) · OP replies at d≥1: <strong>${r.op_reply_d1_pct.toFixed(1)}%</strong></div>
        </div>
      `;
    })
    .join("");

  // =========================================================================
  // 5. NINE-AXIS 4-PLATFORM ABCS RADAR CHART + FIGURES GALLERY
  // =========================================================================
  const RADAR_AXES = [
    ["worked_example_quality", 3, "Worked Ex. (W)"],
    ["procedural_complexity", 3, "Complexity (D)"],
    ["causal_mechanism_depth", 3, "Causal Why (S/K)"],
    ["just_in_time_scaffolding", 3, "JIT Scaff. (J/F)"],
    ["contrasting_cases", 1, "Contrast (C)"],
    ["undoing_misconceptions", 2, "Undoing (U)"],
    ["spatial_visual_structuring", 2, "Visual (V)"],
    ["community_norms_epistemic", 2, "Norms (N)"],
    ["extrinsic_hype_vs_mastery", 3, "Clickbait (R/X)"],
  ];
  const RADAR_COLORS = { youtube: "#ff4f79", reddit: "#ffbe46", tiktok: "#2ee6d6", x: "#9b87ff" };
  const activePlats = new Set(["youtube", "reddit", "tiktok"]);
  const radarSvg = document.getElementById("radar-svg");
  const radarBtns = document.querySelectorAll("#radar-toggles .chip");

  function renderRadar() {
    radarSvg.innerHTML = "";
    const cx = 270, cy = 210, maxR = 132;
    const n = RADAR_AXES.length;
    const angle = (i) => -Math.PI / 2 + (i * 2 * Math.PI) / n;

    // Concentric rings
    [0.25, 0.5, 0.75, 1.0].forEach((frac) => {
      const pts = Array.from({ length: n }, (_, i) => `${cx + Math.cos(angle(i)) * maxR * frac},${cy + Math.sin(angle(i)) * maxR * frac}`).join(" ");
      radarSvg.appendChild(el("polygon", { points: pts, fill: "none", stroke: "#232c47", "stroke-dasharray": frac === 1 ? "" : "3 3" }));
    });
    // Spokes + labels
    RADAR_AXES.forEach(([, , lbl], i) => {
      const a = angle(i);
      const x2 = cx + Math.cos(a) * maxR, y2 = cy + Math.sin(a) * maxR;
      radarSvg.appendChild(el("line", { x1: cx, y1: cy, x2, y2, stroke: "#1f2740" }));
      const lx = cx + Math.cos(a) * (maxR + 22), ly = cy + Math.sin(a) * (maxR + 18);
      const anchor = Math.abs(Math.cos(a)) < 0.2 ? "middle" : Math.cos(a) > 0 ? "start" : "end";
      radarSvg.appendChild(el("text", { x: lx, y: ly + 4, fill: "#9aa5bf", "font-size": 11, "font-weight": 600, "text-anchor": anchor }, lbl));
    });

    // Platform polygons
    ["youtube", "reddit", "tiktok", "x"].forEach((p) => {
      if (!activePlats.has(p)) return;
      const pts = RADAR_AXES.map(([dim, scale], i) => {
        const val = (D.platforms[dim][p]?.mean || 0) / scale;
        const r = Math.max(0.03, Math.min(1, val)) * maxR;
        return `${cx + Math.cos(angle(i)) * r},${cy + Math.sin(angle(i)) * r}`;
      }).join(" ");
      radarSvg.appendChild(el("polygon", { points: pts, fill: RADAR_COLORS[p], "fill-opacity": 0.14, stroke: RADAR_COLORS[p], "stroke-width": 2.4 }));
    });
  }
  radarBtns.forEach((b) => {
    b.addEventListener("click", () => {
      const p = b.dataset.plat;
      if (activePlats.has(p) && activePlats.size > 1) activePlats.delete(p);
      else activePlats.add(p);
      radarBtns.forEach((btn) => btn.setAttribute("aria-pressed", String(activePlats.has(btn.dataset.plat))));
      renderRadar();
    });
  });
  renderRadar();

  // Publication figures gallery
  const FIGS = [
    { title: "Four-Platform ABCs Learning Mechanics (N = 922)", img: "figures/fig1_platform_abcs.png", pdf: "figures/fig1_platform_abcs.pdf", cap: "Normalized means (± SEM) across nine ABCs learning mechanics. All cross-platform Kruskal–Wallis tests are significant (p < 0.001)." },
    { title: "The Efficiency vs. Innovation Gap (ABCs Ch. K & W)", img: "figures/fig2_efficiency_vs_innovation.png", pdf: "figures/fig2_efficiency_vs_innovation.pdf", cap: "94.0% of high-complexity glitch tutorials score below 1.0/3 on causal mechanism depth, breeding brittle blind recipes." },
    { title: "Temporal Post-Patch Decay on YouTube (145 Matched Videos)", img: "figures/fig5_top_vs_newest_patch_decay.png", pdf: "figures/fig5_top_vs_newest_patch_decay.pdf", cap: "Top (early) vs. Newest (post-patch) comments: patch auditing nearly doubles (13.7% → 25.9%, p < 10⁻²⁸) while peer teaching drops." },
    { title: "Reply-Depth Symmetry & 3,427 Peer-Tutoring Dyads", img: "figures/fig6_depth_symmetry_and_dyads.png", pdf: "figures/fig6_depth_symmetry_and_dyads.pdf", cap: "TikTok peer teaching jumps 2.5× inside nested replies (6.2% → 15.4%); 35.4% of direct replies to stuck learners offer peer teaching." },
    { title: "Community Learner Discourse by Platform & Domain (N = 15,956)", img: "figures/fig3_learner_discourse.png", pdf: "figures/fig3_learner_discourse.pdf", cap: "Unregisterable-vehicle glitches spark the highest causal theorizing and transfer ideation across all five domains." },
    { title: "Artifact Pedagogy Predicting Community Learner Responses", img: "figures/fig4_pedagogy_to_outcomes.png", pdf: "figures/fig4_pedagogy_to_outcomes.pdf", cap: "Contrasting Cases and Undoing Misconceptions reduce stuck/troubleshooting rates; Extrinsic Hype triggers strong Claim Debunking (ρ = +0.36***)." },
  ];
  const figBtns = document.querySelectorAll("#fig-chips .chip");
  const figImg = document.getElementById("fig-img");
  const figTitle = document.getElementById("fig-title");
  const figCap = document.getElementById("fig-cap");
  const figPdf = document.getElementById("fig-pdf");
  function renderFig(i) {
    const f = FIGS[i];
    figBtns.forEach((b, j) => b.setAttribute("aria-pressed", String(j === i)));
    figImg.src = f.img;
    figImg.alt = f.title;
    figTitle.textContent = f.title;
    figCap.textContent = f.cap;
    figPdf.href = f.pdf;
  }
  figBtns.forEach((b, i) => b.addEventListener("click", () => renderFig(i)));
  renderFig(0);

  // =========================================================================
  // 6. RELIABILITY STRIP & PATCH TIMELINE TABLE
  // =========================================================================
  const relBars = document.getElementById("rel-bars");
  const relTabs = document.querySelectorAll("#rel-tabs .chip");
  function renderRel(kind) {
    relTabs.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.rel === kind)));
    const entries = Object.entries(D.reliability[kind])
      .filter(([k, v]) => v !== null && k !== "is_informal_learning")
      .sort((a, b) => b[1] - a[1]);
    relBars.innerHTML = entries
      .map(
        ([k, v]) => `
        <div class="rel-row">
          <code>${k}</code>
          <div class="rel-track"><div style="width:${Math.max(4, v * 100)}%"></div></div>
          <span class="rel-val">${v.toFixed(3)}</span>
        </div>`
      )
      .join("");
  }
  relTabs.forEach((b) => b.addEventListener("click", () => renderRel(b.dataset.rel)));
  renderRel("artifacts");

  const patchTbody = document.getElementById("patch-tbody");
  patchTbody.innerHTML = D.patches
    .filter((p) => ["official_launch", "major_patch", "exploit_and_bug_patch", "snapshot"].includes(p.event_type))
    .map((p) => `<tr><td>${p.date_utc}</td><td>${p.version_ps5}</td><td>${p.summary_notes}</td></tr>`)
    .join("");
})();
