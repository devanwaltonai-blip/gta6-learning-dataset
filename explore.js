(() => {
  const D = window.GTA6_DATA;
  if (!D) return;

  const SVG_NS = "http://www.w3.org/2000/svg";
  const SANS = 'DM,-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif';

  const PLAT_NAMES = ["YouTube", "Reddit", "TikTok", "X / Twitter"];
  const DOM_NAMES = [
    "Blocked Vehicles",
    "Car Registration Rules",
    "Money Glitches",
    "God Mode & Wall Breaches",
    "Other Mechanics & Deep Dives",
  ];
  const ERA_NAMES = ["Before Launch", "Game Launch", "Update 1.003.000", "Hotfix 1.003.001"];

  function el(tag, attrs = {}, text = null) {
    const n = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (text !== null) n.textContent = text;
    return n;
  }

  function addHatchPattern(svg, id) {
    const defs = el("defs");
    const pat = el("pattern", {
      id,
      width: 7,
      height: 7,
      patternUnits: "userSpaceOnUse",
      patternTransform: "rotate(45)",
    });
    pat.appendChild(el("rect", { width: 7, height: 7, fill: "#ffffff" }));
    pat.appendChild(el("line", { x1: 0, y1: 0, x2: 0, y2: 7, stroke: "#111111", "stroke-width": 1.6 }));
    defs.appendChild(pat);
    svg.appendChild(defs);
  }

  function fmtP(p) {
    if (p == null) return "—";
    if (p < 1e-6) return "< 0.000001";
    if (p < 0.001) return "< 0.001";
    if (p < 0.01) return "< 0.01";
    return p.toFixed(3);
  }

  function stepsBand(v) {
    const r = Math.round(v * 10) / 10;
    if (r >= 2.3) return "Fragile 5+ step chain";
    if (r >= 1.5) return "Multi-step exploit";
    if (r >= 0.8) return "Simple 1–2 step trick";
    return "Single normal action";
  }

  function whyBand(v) {
    const r = Math.round(v * 10) / 10;
    if (r >= 2.0) return "Explains game logic";
    if (r >= 1.0) return "Gives a brief hint";
    return "Steps only (no “why”)";
  }

  function demoBand(v) {
    const r = Math.round(v * 10) / 10;
    if (r >= 2.0) return "Full step-by-step demo";
    if (r >= 1.0) return "Partial walkthrough";
    return "No full walkthrough";
  }

  function hypeBand(v) {
    const r = Math.round(v * 10) / 10;
    if (r >= 2.0) return "Heavy clickbait hype";
    if (r >= 1.0) return "Moderate hype";
    return "Calm / matter-of-fact";
  }

  // =========================================================================
  // 1. FIGURE 1: OPEN-L PATCH COMPLEXITY RATCHET
  // =========================================================================
  const ERA_META = {
    launch_1_002: {
      short: "Game Launch",
      dates: "Nov 19–29",
      note: "During launch week, simpler 1–2 step glitches dominate (1.43 out of 3), and explanations of why mechanics work start at their highest point (0.46 out of 3). Only 1 in 5 posts mention patches.",
    },
    patch_1_003_000: {
      short: "Update 1.003.000",
      dates: "Nov 30–Dec 7",
      note: "Rockstar ships 117 bug fixes. The tricks that still work require more fragile steps (rising to 1.73), while explanations of why they work dip to 0.35.",
    },
    patch_1_003_001: {
      short: "Hotfix 1.003.001",
      dates: "Dec 8–10",
      note: "Rockstar patches a major money exploit and garage bugs. Surviving workarounds climb to 1.98 out of 3 in step fragility—and half mention patches—yet explanation depth falls to 0.30.",
    },
  };

  const eraKeys = ["launch_1_002", "patch_1_003_000", "patch_1_003_001"];
  const ratchetSvg = document.getElementById("ratchet-svg");
  const ratchetTbody = document.getElementById("ratchet-tbody");
  const eraDetail = document.getElementById("era-detail");
  const eraBtns = document.querySelectorAll(".era-btn");

  function renderRatchet(activeEra) {
    eraBtns.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.era === activeEra)));
    ratchetSvg.innerHTML = "";

    const ml = 56, mr = 22, mt = 38, mb = 44;
    const W = 540, H = 235;
    const xPos = [122, 286, 450];
    const yScale = (v) => (H - mb) - (v / 3.0) * (H - mt - mb);

    const activeIdx = eraKeys.indexOf(activeEra);
    if (activeIdx >= 0) {
      ratchetSvg.appendChild(el("rect", {
        x: xPos[activeIdx] - 34, y: mt - 4, width: 68, height: (H - mb) - mt + 4, fill: "#ebf0f3",
      }));
    }

    // Open-L Axes ONLY (Zero gridlines)
    ratchetSvg.appendChild(el("line", { x1: ml, y1: mt, x2: ml, y2: H - mb, stroke: "#111111", "stroke-width": 1.3 }));
    ratchetSvg.appendChild(el("line", { x1: ml, y1: H - mb, x2: W - mr, y2: H - mb, stroke: "#111111", "stroke-width": 1.3 }));

    [0, 1, 2, 3].forEach((v) => {
      const y = yScale(v);
      ratchetSvg.appendChild(el("line", { x1: ml - 5, y1: y, x2: ml, y2: y, stroke: "#111111", "stroke-width": 1.2 }));
      ratchetSvg.appendChild(el("text", { x: ml - 10, y: y + 4, fill: "#111111", "font-size": 11.5, "font-family": SANS, "text-anchor": "end" }, v.toFixed(0)));
    });
    ratchetSvg.appendChild(el("text", {
      x: 16, y: (mt + H - mb) / 2, fill: "#111111", "font-size": 11.5, "font-weight": 600, "font-family": SANS,
      "text-anchor": "middle", transform: `rotate(-90 16 ${(mt + H - mb) / 2})`,
    }, "Average Rating (0 to 3)"));

    eraKeys.forEach((k, i) => {
      const x = xPos[i];
      const isAct = k === activeEra;
      ratchetSvg.appendChild(el("line", { x1: x, y1: H - mb, x2: x, y2: H - mb + 5, stroke: "#111111", "stroke-width": 1.2 }));
      ratchetSvg.appendChild(el("text", {
        x, y: H - mb + 20, fill: "#111111", "font-size": 11.5, "font-weight": isAct ? 700 : 500, "font-family": SANS, "text-anchor": "middle",
      }, ERA_META[k].short));
      ratchetSvg.appendChild(el("text", {
        x, y: H - mb + 34, fill: "#5c6268", "font-size": 10.5, "font-family": SANS, "text-anchor": "middle",
      }, ERA_META[k].dates));
    });

    const compPts = eraKeys.map((k, i) => [xPos[i], yScale(D.patch_eras[k].mean_procedural_complexity)]);
    const causPts = eraKeys.map((k, i) => [xPos[i], yScale(D.patch_eras[k].mean_causal_depth)]);

    ratchetSvg.appendChild(el("polyline", { points: compPts.map((p) => `${p[0]},${p[1]}`).join(" "), fill: "none", stroke: "#000000", "stroke-width": 2.2 }));
    ratchetSvg.appendChild(el("polyline", { points: causPts.map((p) => `${p[0]},${p[1]}`).join(" "), fill: "none", stroke: "#111111", "stroke-width": 1.9, "stroke-dasharray": "4 4" }));

    eraKeys.forEach((k, i) => {
      const isAct = k === activeEra;
      const [cx, cy] = compPts[i];
      const [kx, ky] = causPts[i];
      if (isAct) {
        ratchetSvg.appendChild(el("circle", { cx, cy, r: 9.5, fill: "none", stroke: "#2c4454", "stroke-width": 1.4 }));
        ratchetSvg.appendChild(el("circle", { cx: kx, cy: ky, r: 9.5, fill: "none", stroke: "#2c4454", "stroke-width": 1.4 }));
      }
      const cDot = el("circle", { cx, cy, r: 5.2, fill: "#000000", stroke: "#ffffff", "stroke-width": 1.2, style: "cursor:pointer" });
      const kDot = el("circle", { cx: kx, cy: ky, r: 5.2, fill: "#ffffff", stroke: "#000000", "stroke-width": 1.9, style: "cursor:pointer" });
      cDot.addEventListener("click", () => renderRatchet(k));
      kDot.addEventListener("click", () => renderRatchet(k));
      ratchetSvg.appendChild(cDot);
      ratchetSvg.appendChild(kDot);
    });

    // Clean Boxed Legend
    ratchetSvg.appendChild(el("rect", { x: 66, y: 8, width: 398, height: 26, fill: "#ffffff", stroke: "#111111", "stroke-width": 0.9 }));
    ratchetSvg.appendChild(el("line", { x1: 78, y1: 21, x2: 104, y2: 21, stroke: "#000000", "stroke-width": 2.2 }));
    ratchetSvg.appendChild(el("circle", { cx: 91, cy: 21, r: 4, fill: "#000000" }));
    ratchetSvg.appendChild(el("text", { x: 112, y: 25, fill: "#111111", "font-size": 11, "font-weight": 600, "font-family": SANS }, "How many fragile steps (rising)"));

    ratchetSvg.appendChild(el("line", { x1: 288, y1: 21, x2: 314, y2: 21, stroke: "#111111", "stroke-width": 1.9, "stroke-dasharray": "4 3" }));
    ratchetSvg.appendChild(el("circle", { cx: 301, cy: 21, r: 4, fill: "#ffffff", stroke: "#000000", "stroke-width": 1.8 }));
    ratchetSvg.appendChild(el("text", { x: 322, y: 25, fill: "#111111", "font-size": 11, "font-weight": 600, "font-family": SANS }, "Explains why (falling)"));

    ratchetTbody.innerHTML = eraKeys.map((k) => {
      const st = D.patch_eras[k];
      const m = ERA_META[k];
      return `
        <tr>
          <td>${m.short} (${m.dates})</td>
          <td class="num">${st.n}</td>
          <td class="num">${(st.mean_procedural_complexity + 1e-9).toFixed(2)}</td>
          <td class="num">${(st.mean_causal_depth + 1e-9).toFixed(2)}</td>
          <td class="num">${st.pct_mentions_patch_kw.toFixed(0)}%</td>
        </tr>`;
    }).join("");

    const m = ERA_META[activeEra];
    eraDetail.innerHTML = `<b>${m.short} (${m.dates}):</b> ${m.note}`;
  }
  eraBtns.forEach((b) => b.addEventListener("click", () => renderRatchet(b.dataset.era)));
  renderRatchet("patch_1_003_001");

  // =========================================================================
  // 2. FIGURE 2: 922-POST SCATTERPLOT (PLAIN ENGLISH)
  // =========================================================================
  const scatterSvg = document.getElementById("scatter-svg");
  const quadHeadline = document.getElementById("quad-headline");
  const quadSub = document.getElementById("quad-sub");
  const pointCard = document.getElementById("point-card");
  const filterBtns = document.querySelectorAll("#scatter-filters .chip");
  const domainTbody = document.getElementById("domain-tbody");

  function jitter(idx, salt) {
    const x = Math.sin(idx * 12.9898 + salt * 78.233) * 43758.5453;
    return (x - Math.floor(x) - 0.5) * 0.08;
  }

  const sx = (v) => 64 + (Math.max(0, Math.min(3, v)) / 3) * 548;
  const sy = (v) => 384 - (Math.max(0, Math.min(3, v)) / 3) * 332;

  function matchesFilter(pt, flt) {
    if (flt === "all") return true;
    if (flt.startsWith("plat:")) return pt[0] === Number(flt.split(":")[1]);
    if (flt.startsWith("dom:")) return pt[1] === Number(flt.split(":")[1]);
    if (flt === "flag:tech") return (pt[7] & 1) !== 0;
    return true;
  }

  function showPoint(pt) {
    const plat = PLAT_NAMES[pt[0]];
    const dom = DOM_NAMES[pt[1]];
    const era = ERA_NAMES[pt[2]];
    const creator = pt[8] || "Public creator";
    const url = pt[9];
    pointCard.innerHTML = `
      <h4>${plat} &middot; ${dom}</h4>
      <p class="meta"><strong>${creator}</strong> &middot; ${era}</p>
      <div class="p-stats">
        <div class="p-stat"><small>Fragile Steps</small><b>${pt[3].toFixed(1)} / 3</b><em>${stepsBand(pt[3])}</em></div>
        <div class="p-stat"><small>Explains Why</small><b>${pt[4].toFixed(1)} / 3</b><em>${whyBand(pt[4])}</em></div>
        <div class="p-stat"><small>Walkthrough</small><b>${pt[5].toFixed(1)} / 3</b><em>${demoBand(pt[5])}</em></div>
        <div class="p-stat"><small>Clickbait Hype</small><b>${pt[6].toFixed(1)} / 3</b><em>${hypeBand(pt[6])}</em></div>
      </div>
      ${url ? `<a class="src-link" href="${url}" target="_blank" rel="noopener noreferrer">Open original ${plat} post ↗</a>` : ""}
    `;
  }

  function drawScatterMark(platIdx, cx, cy, r, active) {
    const op = active ? 0.85 : 0.14;
    if (platIdx === 0) return el("circle", { cx, cy, r, fill: active ? "#111111" : "#999999", opacity: op });
    if (platIdx === 2) {
      const d = r * 1.18;
      return el("polygon", { points: `${cx},${cy - d} ${cx + d},${cy} ${cx},${cy + d} ${cx - d},${cy}`, fill: active ? "#555555" : "#aaaaaa", opacity: op });
    }
    if (platIdx === 1) {
      return el("circle", { cx, cy, r: r * 1.04, fill: active ? "#ffffff" : "none", stroke: active ? "#111111" : "#999999", "stroke-width": active ? 1.3 : 0.9, opacity: active ? 0.92 : 0.18 });
    }
    const h = r * 1.25;
    return el("polygon", { points: `${cx},${cy - h} ${cx + h},${cy + h * 0.85} ${cx - h},${cy + h * 0.85}`, fill: active ? "#ffffff" : "none", stroke: active ? "#2c4454" : "#999999", "stroke-width": active ? 1.3 : 0.9, opacity: active ? 0.92 : 0.18 });
  }

  function renderScatter(flt) {
    filterBtns.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.filter === flt)));
    scatterSvg.innerHTML = "";

    scatterSvg.appendChild(el("rect", { x: sx(0), y: sy(3), width: sx(3) - sx(0), height: sy(0) - sy(3), fill: "#ffffff" }));
    scatterSvg.appendChild(el("rect", { x: sx(1.5), y: sy(1.5), width: sx(3) - sx(1.5), height: sy(0) - sy(1.5), fill: "#faf2f0" }));
    scatterSvg.appendChild(el("rect", { x: sx(1.5), y: sy(3), width: sx(3) - sx(1.5), height: sy(1.5) - sy(3), fill: "#f2f6f3" }));

    [0, 1, 1.5, 2, 3].forEach((v) => {
      const x = sx(v), y = sy(v);
      const isMid = v === 1.5;
      if (v > 0 && v < 3) {
        scatterSvg.appendChild(el("line", { x1: sx(0), x2: sx(3), y1: y, y2: y, stroke: isMid ? "#7d838a" : "#e8ebe6", "stroke-dasharray": isMid ? "4 4" : "", "stroke-width": isMid ? 1.1 : 0.8 }));
        scatterSvg.appendChild(el("line", { x1: x, x2: x, y1: sy(3), y2: sy(0), stroke: isMid ? "#7d838a" : "#e8ebe6", "stroke-dasharray": isMid ? "4 4" : "", "stroke-width": isMid ? 1.1 : 0.8 }));
      }
      if (!isMid) {
        scatterSvg.appendChild(el("line", { x1: sx(0) - 5, x2: sx(0), y1: y, y2: y, stroke: "#111111", "stroke-width": 1.2 }));
        scatterSvg.appendChild(el("text", { x: sx(0) - 10, y: y + 4, fill: "#111111", "font-size": 11.5, "font-family": SANS, "text-anchor": "end" }, v.toFixed(0)));
        scatterSvg.appendChild(el("line", { x1: x, x2: x, y1: sy(0), y2: sy(0) + 5, stroke: "#111111", "stroke-width": 1.2 }));
        scatterSvg.appendChild(el("text", { x, y: sy(0) + 19, fill: "#111111", "font-size": 11.5, "font-family": SANS, "text-anchor": "middle" }, v.toFixed(0)));
      }
    });

    scatterSvg.appendChild(el("rect", { x: sx(0), y: sy(3), width: sx(3) - sx(0), height: sy(0) - sy(3), fill: "none", stroke: "#111111", "stroke-width": 1.2 }));
    scatterSvg.appendChild(el("text", { x: (sx(0) + sx(3)) / 2, y: 422, fill: "#111111", "font-size": 11.5, "font-weight": 600, "font-family": SANS, "text-anchor": "middle" }, "How Many Fragile Steps? (0 = Simple action · 3 = Fragile 5+ step chain)"));
    scatterSvg.appendChild(el("text", { x: 18, y: (sy(0) + sy(3)) / 2, fill: "#111111", "font-size": 11.5, "font-weight": 600, "font-family": SANS, "text-anchor": "middle", transform: `rotate(-90 18 ${(sy(0) + sy(3)) / 2})` }, "Explains Why It Works? (0 = Steps only · 3 = Game logic)"));

    // Top boxed legend
    scatterSvg.appendChild(el("rect", { x: 64, y: 10, width: 548, height: 28, fill: "#ffffff", stroke: "#111111", "stroke-width": 0.9 }));
    [
      { idx: 0, label: "YouTube", x: 96 },
      { idx: 2, label: "TikTok", x: 224 },
      { idx: 1, label: "Reddit", x: 350 },
      { idx: 3, label: "X / Twitter", x: 478 },
    ].forEach((sp) => {
      scatterSvg.appendChild(drawScatterMark(sp.idx, sp.x, 24, 4.2, true));
      scatterSvg.appendChild(el("text", { x: sp.x + 10, y: 28, fill: "#111111", "font-size": 11.2, "font-family": SANS }, sp.label));
    });

    const activePts = [];
    D.points.forEach((pt, idx) => {
      if (matchesFilter(pt, flt)) activePts.push([pt, idx]);
      else scatterSvg.appendChild(drawScatterMark(pt[0], sx(pt[3] + jitter(idx, 1)), sy(pt[4] + jitter(idx, 2)), 2.4, false));
    });

    activePts.forEach(([pt, idx]) => {
      const m = drawScatterMark(pt[0], sx(pt[3] + jitter(idx, 1)), sy(pt[4] + jitter(idx, 2)), flt === "all" ? 3.2 : 4.2, true);
      m.classList.add("scatter-dot");
      m.addEventListener("mouseenter", () => showPoint(pt));
      m.addEventListener("click", () => {
        showPoint(pt);
        if (pt[9]) window.open(pt[9], "_blank", "noopener,noreferrer");
      });
      scatterSvg.appendChild(m);
    });

    // Opaque quadrant badges drawn above points so nothing obscures them
    scatterSvg.appendChild(el("rect", { x: sx(3) - 210, y: sy(3) + 6, width: 202, height: 20, rx: 2, fill: "rgba(242,246,243,0.95)", stroke: "#bed0c2", "stroke-width": 0.8 }));
    scatterSvg.appendChild(el("text", { x: sx(3) - 14, y: sy(3) + 19.5, fill: "#325039", "font-size": 10.2, "font-weight": 700, "font-family": SANS, "text-anchor": "end" }, "EXPLAINS WHY IT WORKS (0%)"));

    scatterSvg.appendChild(el("rect", { x: sx(3) - 224, y: sy(1.5) + 6, width: 216, height: 20, rx: 2, fill: "rgba(250,242,240,0.95)", stroke: "#d9beb7", "stroke-width": 0.8 }));
    scatterSvg.appendChild(el("text", { x: sx(3) - 14, y: sy(1.5) + 19.5, fill: "#75423a", "font-size": 10.2, "font-weight": 700, "font-family": SANS, "text-anchor": "end" }, "STEPS ONLY — BREAKS WHEN PATCHED"));

    const highC = activePts.filter(([p]) => p[3] >= 1.5);
    const lowCaus = highC.filter(([p]) => p[4] < 1.0);
    if (highC.length > 0) {
      const pct = Math.round((100 * lowCaus.length) / highC.length);
      quadHeadline.textContent = `${pct}% give steps only`;
      quadSub.textContent = `Showing ${activePts.length.toLocaleString()} posts. Among the ${highC.length} complex glitches here, ${lowCaus.length} offer little or no explanation of why the trick works.`;
    } else {
      const meanC = activePts.reduce((a, [p]) => a + p[4], 0) / Math.max(1, activePts.length);
      quadHeadline.textContent = `${meanC.toFixed(2)} / 3 avg. explanation`;
      quadSub.textContent = `Showing ${activePts.length.toLocaleString()} posts in this slice.`;
    }
  }
  filterBtns.forEach((b) => b.addEventListener("click", () => renderScatter(b.dataset.filter)));
  renderScatter("all");

  // Topic table inside <details>
  const domRows = [
    { label: "Blocked Vehicles (police, tanks, monster trucks)", key: "unregisterable_vehicles" },
    { label: "Money Glitches (duplication & cash)", key: "money_duplication" },
    { label: "God Mode & Wall Breaches", key: "combat_movement_oob" },
    { label: "Car Registration Rules", key: "vehicle_registration_mechanics" },
    { label: "Other Mechanics & Deep Dives", key: "other_game_mechanic" },
  ];
  const techPts = D.points.filter((p) => (p[7] & 1) !== 0);
  const avg = (arr, col) => arr.reduce((s, p) => s + p[col], 0) / Math.max(1, arr.length);

  domainTbody.innerHTML =
    domRows.map((r) => {
      const d = D.domains[r.key];
      return `<tr><td>${r.label}</td><td class="num">${d.n}</td><td class="num">${d.procedural_complexity.toFixed(2)}</td><td class="num">${d.causal_mechanism_depth.toFixed(2)}</td><td class="num">${d.worked_example_quality.toFixed(2)}</td><td class="num">${d.extrinsic_hype_vs_mastery.toFixed(2)}</td></tr>`;
    }).join("") +
    `<tr class="highlight-row"><td>Technical &amp; Speedrun Deep Dives (Benchmark)</td><td class="num">${techPts.length}</td><td class="num">${avg(techPts, 3).toFixed(2)}</td><td class="num">${avg(techPts, 4).toFixed(2)}</td><td class="num">${avg(techPts, 5).toFixed(2)}</td><td class="num">${avg(techPts, 6).toFixed(2)}</td></tr>`;

  // =========================================================================
  // 3. FIGURE 3: POST-PATCH SHIFT (5 CLEAREST SHIFTS, PLAIN ENGLISH)
  // =========================================================================
  const DECAY_ROWS = [
    { key: "patch_or_edge_case_audit", src: "response_types", short: ["Reports", "Patched"], lbl: "Reports it’s patched", quote: "“Patched in 1.003.001 on PS5 — the trailer police truck no longer lets you drive into Pay ’n’ Spray.”", note: "Reports that a trick stopped working nearly double after the December 8 hotfix." },
    { key: "challenges_or_debunks_claim", src: "binary_metrics", short: ["Calls Out", "Video"], lbl: "Calls out broken video", quote: "“Clickbait — Rockstar hotfixed this two days ago and the pinned comment still claims it works.”", note: "Skepticism surges as outdated tutorials stay at the top of search results." },
    { key: "frustrated_stuck", src: "efficacy", short: ["Feels", "Frustrated"], lbl: "Feels frustrated / stuck", quote: "“Spent an hour farming the sheriff spawn in Port Gellhorn and it despawned anyway. Giving up.”", note: "Frustration climbs by roughly half when brittle recipes fail without any explanation to adapt from." },
    { key: "mastery_confident", src: "efficacy", short: ["Says It", "Worked"], lbl: "Says it worked", quote: "“Got the unmarked Bison saved on my second try — parked safely in my La Perle garage!”", note: "Success reports fall noticeably once latecomers try the same steps on the newer patch." },
    { key: "peer_teaching_scaffolding", src: "response_types", short: ["Peers", "Helping"], lbl: "Peers helping each other", quote: "“You have to finish Randy’s Chapter 3 mission for the Keyless Cloner first, then unhook the trailer outside.”", note: "Early helpful commenters move on to newer glitches, so peer help drops just when latecomers need it most." },
  ];

  const decaySvg = document.getElementById("decay-svg");
  const shiftList = document.getElementById("shift-list");
  const decayTbody = document.getElementById("decay-tbody");
  const decayDetail = document.getElementById("decay-detail");

  function renderDecay(activeIdx) {
    decaySvg.innerHTML = "";
    addHatchPattern(decaySvg, "hatch-decay");

    const W = 580, H = 315, ml = 54, mr = 18, mt = 44, mb = 58;
    const plotW = W - ml - mr;
    const plotH = H - mt - mb;
    const yMax = 35;
    const yS = (v) => (H - mb) - (v / yMax) * plotH;

    [0, 10, 20, 30].forEach((v) => {
      const y = yS(v);
      if (v > 0) decaySvg.appendChild(el("line", { x1: ml, x2: W - mr, y1: y, y2: y, stroke: "#c4c8c2", "stroke-dasharray": "2 3", "stroke-width": 1 }));
      decaySvg.appendChild(el("line", { x1: ml - 5, x2: ml, y1: y, y2: y, stroke: "#111111", "stroke-width": 1.2 }));
      decaySvg.appendChild(el("text", { x: ml - 10, y: y + 4, fill: "#111111", "font-size": 11, "font-family": SANS, "text-anchor": "end" }, v + "%"));
    });

    decaySvg.appendChild(el("line", { x1: ml, y1: mt, x2: ml, y2: H - mb, stroke: "#111111", "stroke-width": 1.3 }));
    decaySvg.appendChild(el("line", { x1: ml, y1: H - mb, x2: W - mr, y2: H - mb, stroke: "#111111", "stroke-width": 1.3 }));
    decaySvg.appendChild(el("text", { x: 15, y: mt + plotH / 2, fill: "#111111", "font-size": 11.5, "font-weight": 600, "font-family": SANS, "text-anchor": "middle", transform: `rotate(-90 15 ${mt + plotH / 2})` }, "Share of Comments (%)"));

    // Legend
    decaySvg.appendChild(el("rect", { x: ml + 8, y: 8, width: 396, height: 26, fill: "#ffffff", stroke: "#111111", "stroke-width": 0.9 }));
    decaySvg.appendChild(el("rect", { x: ml + 18, y: 15, width: 16, height: 12, fill: "url(#hatch-decay)", stroke: "#111111", "stroke-width": 1 }));
    decaySvg.appendChild(el("text", { x: ml + 40, y: 25, fill: "#111111", "font-size": 11, "font-weight": 600, "font-family": SANS }, "Early Top Comments"));
    decaySvg.appendChild(el("rect", { x: ml + 196, y: 15, width: 16, height: 12, fill: "#1a1a1a", stroke: "#111111", "stroke-width": 1 }));
    decaySvg.appendChild(el("text", { x: ml + 218, y: 25, fill: "#111111", "font-size": 11, "font-weight": 600, "font-family": SANS }, "Recent Post-Patch Comments"));

    const step = plotW / DECAY_ROWS.length;
    const bw = 28;

    DECAY_ROWS.forEach((item, idx) => {
      const row = D.top_vs_newest[item.src][item.key];
      const cx = ml + step * (idx + 0.5);
      const isAct = idx === activeIdx;

      if (isAct) {
        decaySvg.appendChild(el("rect", { x: cx - step * 0.44, y: mt, width: step * 0.88, height: plotH, fill: "#ebf0f3" }));
      }
      const h1 = (row.top_pct / yMax) * plotH;
      const h2 = (row.newest_pct / yMax) * plotH;

      const grp = el("g", { style: "cursor:pointer" });
      grp.appendChild(el("rect", { x: cx - bw - 2, y: H - mb - h1, width: bw, height: h1, fill: "url(#hatch-decay)", stroke: "#111111", "stroke-width": 1.1 }));
      grp.appendChild(el("rect", { x: cx + 2, y: H - mb - h2, width: bw, height: h2, fill: "#1a1a1a", stroke: "#111111", "stroke-width": 1.1 }));
      grp.appendChild(el("rect", { x: cx - step * 0.45, y: mt, width: step * 0.9, height: plotH + 42, fill: "transparent" }));
      grp.addEventListener("click", () => renderDecay(idx));
      decaySvg.appendChild(grp);

      decaySvg.appendChild(el("text", { x: cx, y: H - mb + 18, fill: "#111111", "font-size": 11.2, "font-weight": isAct ? 700 : 500, "font-family": SANS, "text-anchor": "middle" }, item.short[0]));
      decaySvg.appendChild(el("text", { x: cx, y: H - mb + 32, fill: "#111111", "font-size": 11.2, "font-weight": isAct ? 700 : 500, "font-family": SANS, "text-anchor": "middle" }, item.short[1]));
    });

    // Plain-English clickable shift list
    shiftList.innerHTML = DECAY_ROWS.map((item, idx) => {
      const row = D.top_vs_newest[item.src][item.key];
      const dir = row.diff_pp > 0 ? "Up" : "Down";
      return `
        <button type="button" class="shift-btn" data-idx="${idx}" aria-selected="${idx === activeIdx}">
          <b>${item.lbl}</b>
          <span>${dir} from ${Math.round(row.top_pct)}% to ${Math.round(row.newest_pct)}%</span>
        </button>`;
    }).join("");
    shiftList.querySelectorAll("button").forEach((btn) => {
      btn.addEventListener("click", () => renderDecay(Number(btn.dataset.idx)));
    });

    // Technical table inside <details>
    decayTbody.innerHTML = DECAY_ROWS.map((item) => {
      const row = D.top_vs_newest[item.src][item.key];
      const sign = row.diff_pp > 0 ? "+" : "";
      return `<tr><td>${item.lbl}</td><td class="num">${row.top_pct.toFixed(1)}%</td><td class="num">${row.newest_pct.toFixed(1)}%</td><td class="num">${sign}${row.diff_pp.toFixed(1)} pts</td><td class="num">${fmtP(row.p)}</td></tr>`;
    }).join("");

    const cur = DECAY_ROWS[activeIdx];
    const row = D.top_vs_newest[cur.src][cur.key];
    decayDetail.innerHTML = `
      <h3>${cur.lbl} (${row.top_pct.toFixed(0)}% &rarr; ${row.newest_pct.toFixed(0)}%)</h3>
      <blockquote>${cur.quote}</blockquote>
      <p>${cur.note}</p>
      <p class="footnote">Illustrative composite quote based on patterns across 145 matched YouTube videos (viewer names and verbatim text are omitted for privacy).</p>
    `;
  }
  renderDecay(0);

  // =========================================================================
  // 4A. FIGURE 4A: MAIN COMMENTS VS. REPLIES
  // =========================================================================
  const liftSvg = document.getElementById("lift-svg");
  const liftTbody = document.getElementById("lift-tbody");
  const liftPlats = [
    { k: "tiktok", name: "TikTok" },
    { k: "youtube", name: "YouTube" },
    { k: "reddit", name: "Reddit" },
  ];

  (function renderLift() {
    liftSvg.innerHTML = "";
    addHatchPattern(liftSvg, "hatch-lift");

    const W = 460, H = 270, ml = 54, mr = 18, mt = 42, mb = 44;
    const plotW = W - ml - mr;
    const plotH = H - mt - mb;
    const yMax = 30;
    const yS = (v) => (H - mb) - (v / yMax) * plotH;

    [0, 10, 20, 30].forEach((v) => {
      const y = yS(v);
      if (v > 0) liftSvg.appendChild(el("line", { x1: ml, x2: W - mr, y1: y, y2: y, stroke: "#c4c8c2", "stroke-dasharray": "2 3", "stroke-width": 1 }));
      liftSvg.appendChild(el("line", { x1: ml - 5, x2: ml, y1: y, y2: y, stroke: "#111111", "stroke-width": 1.2 }));
      liftSvg.appendChild(el("text", { x: ml - 10, y: y + 4, fill: "#111111", "font-size": 11, "font-family": SANS, "text-anchor": "end" }, v + "%"));
    });
    liftSvg.appendChild(el("line", { x1: ml, y1: mt, x2: ml, y2: H - mb, stroke: "#111111", "stroke-width": 1.3 }));
    liftSvg.appendChild(el("line", { x1: ml, y1: H - mb, x2: W - mr, y2: H - mb, stroke: "#111111", "stroke-width": 1.3 }));
    liftSvg.appendChild(el("text", { x: 15, y: mt + plotH / 2, fill: "#111111", "font-size": 11.5, "font-weight": 600, "font-family": SANS, "text-anchor": "middle", transform: `rotate(-90 15 ${mt + plotH / 2})` }, "Comments Offering Peer Help (%)"));

    liftSvg.appendChild(el("rect", { x: ml + 8, y: 8, width: 354, height: 24, fill: "#ffffff", stroke: "#111111", "stroke-width": 0.9 }));
    liftSvg.appendChild(el("rect", { x: ml + 16, y: 14, width: 15, height: 11, fill: "url(#hatch-lift)", stroke: "#111111", "stroke-width": 1 }));
    liftSvg.appendChild(el("text", { x: ml + 37, y: 24, fill: "#111111", "font-size": 10.8, "font-weight": 600, "font-family": SANS }, "Main Comments"));
    liftSvg.appendChild(el("rect", { x: ml + 162, y: 14, width: 15, height: 11, fill: "#1a1a1a", stroke: "#111111", "stroke-width": 1 }));
    liftSvg.appendChild(el("text", { x: ml + 183, y: 24, fill: "#111111", "font-size": 10.8, "font-weight": 600, "font-family": SANS }, "Replies to Another Comment"));

    const step = plotW / liftPlats.length;
    const bw = 34;

    liftPlats.forEach(({ k, name }, i) => {
      const r = D.depth_lift[k];
      const cx = ml + step * (i + 0.5);
      const h0 = (r.peer_teaching_d0_pct / yMax) * plotH;
      const h1 = (r.peer_teaching_d1_pct / yMax) * plotH;

      liftSvg.appendChild(el("rect", { x: cx - bw - 3, y: H - mb - h0, width: bw, height: h0, fill: "url(#hatch-lift)", stroke: "#111111", "stroke-width": 1.1 }));
      liftSvg.appendChild(el("rect", { x: cx + 3, y: H - mb - h1, width: bw, height: h1, fill: "#1a1a1a", stroke: "#111111", "stroke-width": 1.1 }));
      if (k === "tiktok") {
        liftSvg.appendChild(el("text", { x: cx, y: H - mb - Math.max(h0, h1) - 8, fill: "#2c4454", "font-size": 11, "font-weight": 700, "font-family": SANS, "text-anchor": "middle" }, "2.5× higher"));
      }
      liftSvg.appendChild(el("text", { x: cx, y: H - mb + 20, fill: "#111111", "font-size": 12, "font-weight": 600, "font-family": SANS, "text-anchor": "middle" }, name));
    });

    liftTbody.innerHTML = liftPlats.map(({ k, name }) => {
      const r = D.depth_lift[k];
      return `
        <tr class="${k === "tiktok" ? "highlight-row" : ""}">
          <td>${name}</td>
          <td class="num">${r.peer_teaching_d0_pct.toFixed(1)}%</td>
          <td class="num">${r.peer_teaching_d1_pct.toFixed(1)}%</td>
          <td class="num">${r.op_reply_d1_pct.toFixed(1)}%</td>
        </tr>`;
    }).join("");
  })();

  // =========================================================================
  // 4B. FIGURE 4B: HOW PLAYERS REPLY TO EACH OTHER
  // =========================================================================
  const dyadSvg = document.getElementById("dyad-svg");
  const dyadCallout = document.getElementById("dyad-callout");
  const dyadChips = document.querySelectorAll("#dyad-chips .chip");
  const CHILD_ORDER = [
    { key: "peer_teaching_scaffolding", lbl: "Peer Help / Tip" },
    { key: "troubleshooting_failure", lbl: "Follow-Up Question" },
    { key: "patch_or_edge_case_audit", lbl: "Patch / Version Check" },
    { key: "replication_success", lbl: "Says It Worked" },
    { key: "causal_theorizing_or_transfer", lbl: "Explains Why / New Idea" },
    { key: "social_appreciation_or_hype", lbl: "Thanks / Casual Chat" },
  ];
  const PARENT_LBL = {
    troubleshooting_failure: "Stuck / Question",
    peer_teaching_scaffolding: "Peer Help",
    patch_or_edge_case_audit: "Patch Check",
    causal_theorizing_or_transfer: "Why / New Idea",
    replication_success: "Says It Worked",
  };

  function renderDyad(pKey) {
    dyadChips.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.parent === pKey)));
    const info = D.dyads.by_parent_type[pKey];
    if (!info) return;
    dyadSvg.innerHTML = "";

    const W = 540, H = 275, ml = 168, mr = 54, mt = 14, mb = 44;
    const plotW = W - ml - mr;
    const plotH = H - mt - mb;
    const xMax = 45;
    const xS = (v) => ml + (Math.min(xMax, v) / xMax) * plotW;

    [0, 15, 30, 45].forEach((v) => {
      const x = xS(v);
      if (v > 0) dyadSvg.appendChild(el("line", { x1: x, x2: x, y1: mt, y2: H - mb, stroke: "#c4c8c2", "stroke-dasharray": "2 3", "stroke-width": 1 }));
      dyadSvg.appendChild(el("line", { x1: x, x2: x, y1: H - mb, y2: H - mb + 5, stroke: "#111111", "stroke-width": 1.2 }));
      dyadSvg.appendChild(el("text", { x, y: H - mb + 19, fill: "#111111", "font-size": 11, "font-family": SANS, "text-anchor": "middle" }, v + "%"));
    });

    dyadSvg.appendChild(el("line", { x1: ml, y1: mt, x2: ml, y2: H - mb, stroke: "#111111", "stroke-width": 1.3 }));
    dyadSvg.appendChild(el("line", { x1: ml, y1: H - mb, x2: W - mr, y2: H - mb, stroke: "#111111", "stroke-width": 1.3 }));
    dyadSvg.appendChild(el("text", { x: ml + plotW / 2, y: H - 6, fill: "#111111", "font-size": 11.5, "font-weight": 600, "font-family": SANS, "text-anchor": "middle" }, `How players reply to “${PARENT_LBL[pKey]}” (%)`));

    const vals = CHILD_ORDER.map((ch) => {
      let pct = (info.child_dist[ch.key] || 0) * 100;
      if (ch.key === "social_appreciation_or_hype") pct += (info.child_dist["off_topic_or_spam"] || 0) * 100;
      return { ...ch, pct };
    });
    const maxPct = Math.max(...vals.map((v) => v.pct));
    const rowH = plotH / vals.length;

    vals.forEach((v, i) => {
      const cy = mt + rowH * (i + 0.5);
      const bh = 21;
      const bw = Math.max(1.5, (Math.min(xMax, v.pct) / xMax) * plotW);
      const isTop = v.pct === maxPct;
      const fill = isTop ? "#1a1a1a" : v.pct >= 15 ? "#7a7f85" : "#d0d3cf";

      dyadSvg.appendChild(el("text", { x: ml - 10, y: cy + 4, fill: "#111111", "font-size": 11.5, "font-weight": isTop ? 700 : 400, "font-family": SANS, "text-anchor": "end" }, v.lbl));
      dyadSvg.appendChild(el("rect", { x: ml, y: cy - bh / 2, width: bw, height: bh, fill, stroke: "#111111", "stroke-width": 1 }));
      dyadSvg.appendChild(el("text", { x: ml + bw + 7, y: cy + 4, fill: "#111111", "font-size": 11, "font-weight": isTop ? 700 : 500, "font-family": SANS }, Math.round(v.pct) + "%"));
    });

    dyadCallout.innerHTML = `Across <strong>${info.n_replies.toLocaleString()}</strong> direct replies to <strong>${PARENT_LBL[pKey]}</strong>, <strong>${Math.round(info.child_corrective_fb_pct)}%</strong> offer a concrete fix or tip, and <strong>${Math.round(info.child_op_reply_pct)}%</strong> come from the video creator or original poster.`;
  }
  dyadChips.forEach((b) => b.addEventListener("click", () => renderDyad(b.dataset.parent)));
  renderDyad("troubleshooting_failure");

  // =========================================================================
  // 5. FIGURE 5: 4-PLATFORM PROFILE + PRINTABLE FIGURES
  // =========================================================================
  const PROFILE_DIMS = [
    ["worked_example_quality", 3, "Step-by-step walkthrough"],
    ["just_in_time_scaffolding", 3, "Error warnings included"],
    ["procedural_complexity", 3, "Fragile multi-step glitch"],
    ["spatial_visual_structuring", 2, "Visual & map pointers"],
    ["extrinsic_hype_vs_mastery", 3, "Clickbait / hype framing"],
    ["undoing_misconceptions", 2, "Corrects common myths"],
    ["contrasting_cases", 1, "Compares what works vs. fails"],
    ["community_norms_epistemic", 2, "Fact-checking & patch notes"],
    ["causal_mechanism_depth", 3, "Explains why it works"],
  ];
  const activePlats = new Set(["youtube", "reddit", "tiktok"]);
  const profileSvg = document.getElementById("profile-svg");
  const profileBtns = document.querySelectorAll("#profile-toggles .chip");

  function drawPlatMarker(p, cx, cy) {
    if (p === "youtube") return el("circle", { cx, cy, r: 5, fill: "#111111" });
    if (p === "reddit") return el("circle", { cx, cy, r: 5, fill: "#ffffff", stroke: "#111111", "stroke-width": 1.8 });
    if (p === "tiktok") return el("polygon", { points: `${cx},${cy - 5.5} ${cx + 5.5},${cy + 4.5} ${cx - 5.5},${cy + 4.5}`, fill: "#666666", stroke: "#111111", "stroke-width": 0.8 });
    return el("rect", { x: cx - 4.5, y: cy - 4.5, width: 9, height: 9, fill: "#ffffff", stroke: "#2c4454", "stroke-width": 1.6 });
  }

  function renderProfile() {
    profileSvg.innerHTML = "";
    const W = 500, H = 350, ml = 186, mr = 20, mt = 14, mb = 48;
    const plotW = W - ml - mr;
    const plotH = H - mt - mb;
    const xS = (pct) => ml + (pct / 100) * plotW;

    [0, 25, 50, 75, 100].forEach((v) => {
      const x = xS(v);
      if (v > 0) profileSvg.appendChild(el("line", { x1: x, x2: x, y1: mt, y2: H - mb, stroke: "#d8dbd5", "stroke-dasharray": "2 3", "stroke-width": 1 }));
      profileSvg.appendChild(el("line", { x1: x, x2: x, y1: H - mb, y2: H - mb + 5, stroke: "#111111", "stroke-width": 1.2 }));
      profileSvg.appendChild(el("text", { x, y: H - mb + 19, fill: "#111111", "font-size": 11, "font-family": SANS, "text-anchor": "middle" }, v + "%"));
    });
    profileSvg.appendChild(el("line", { x1: ml, y1: mt, x2: ml, y2: H - mb, stroke: "#111111", "stroke-width": 1.3 }));
    profileSvg.appendChild(el("line", { x1: ml, y1: H - mb, x2: W - mr, y2: H - mb, stroke: "#111111", "stroke-width": 1.3 }));
    profileSvg.appendChild(el("text", { x: ml + plotW / 2, y: H - 8, fill: "#111111", "font-size": 11.5, "font-weight": 600, "font-family": SANS, "text-anchor": "middle" }, "Platform Average (% of Top Rating)"));

    const rowH = plotH / PROFILE_DIMS.length;
    PROFILE_DIMS.forEach(([dim, scale, label], i) => {
      const cy = mt + rowH * (i + 0.5);
      profileSvg.appendChild(el("line", { x1: ml, x2: W - mr, y1: cy, y2: cy, stroke: "#f0f2ee", "stroke-width": 1 }));
      profileSvg.appendChild(el("text", { x: ml - 10, y: cy + 4, fill: "#111111", "font-size": 11.2, "font-family": SANS, "text-anchor": "end" }, label));

      const pts = [];
      ["youtube", "reddit", "tiktok", "x"].forEach((p) => {
        if (!activePlats.has(p)) return;
        const pct = Math.max(0, Math.min(100, ((D.platforms[dim][p]?.mean || 0) / scale) * 100));
        pts.push({ p, x: xS(pct) });
      });
      if (pts.length >= 2) {
        const xs = pts.map((o) => o.x);
        profileSvg.appendChild(el("line", { x1: Math.min(...xs), x2: Math.max(...xs), y1: cy, y2: cy, stroke: "#9aa0a6", "stroke-width": 1.8 }));
      }
      pts.forEach(({ p, x }) => profileSvg.appendChild(drawPlatMarker(p, x, cy)));
    });
  }
  profileBtns.forEach((b) => {
    b.addEventListener("click", () => {
      const p = b.dataset.plat;
      if (activePlats.has(p) && activePlats.size > 1) activePlats.delete(p);
      else activePlats.add(p);
      profileBtns.forEach((btn) => btn.setAttribute("aria-pressed", String(activePlats.has(btn.dataset.plat))));
      renderProfile();
    });
  });
  renderProfile();

  const PLATES = [
    {
      title: "1. How Teaching Style Differs Across Platforms",
      img: "figures/fig1_platform_styles.png",
      pdf: "figures/fig1_platform_styles.pdf",
      cap: '<strong class="cap-lead">Plate 1.</strong> Average scores across 922 posts converted to a shared 0–100% scale. YouTube leads in walkthroughs and error warnings; TikTok leads in fragile steps and hype; Reddit stays calmest.',
    },
    {
      title: "2. Many Steps, Few Explanations",
      img: "figures/fig2_efficiency_vs_innovation.png",
      pdf: "figures/fig2_efficiency_vs_innovation.pdf",
      cap: '<strong class="cap-lead">Plate 2.</strong> Every study post plotted by how many fragile steps it requires versus how deeply it explains why the trick works, alongside topic averages.',
    },
    {
      title: "3. What Players Talk About in Comments",
      img: "figures/fig3_learner_discourse.png",
      pdf: "figures/fig3_learner_discourse.pdf",
      cap: '<strong class="cap-lead">Plate 3.</strong> Breakdown of all 15,956 coded comments by platform (left) and glitch topic (right). Blocked-vehicle glitches spark the highest share of causal discussion and new-variant ideas.',
    },
    {
      title: "4. How Tutorial Style Connects to Reader Reactions",
      img: "figures/fig4_pedagogy_to_outcomes.png",
      pdf: "figures/fig4_pedagogy_to_outcomes.pdf",
      cap: '<strong class="cap-lead">Plate 4.</strong> How strongly each tutorial habit lines up with reader reactions across 512 posts with at least five comments. Heavy clickbait hype is the strongest predictor of readers calling out a video (+0.33).',
    },
    {
      title: "5. What Changes After a Game Patch",
      img: "figures/fig5_top_vs_newest_patch_decay.png",
      pdf: "figures/fig5_top_vs_newest_patch_decay.pdf",
      cap: '<strong class="cap-lead">Plate 5.</strong> Early upvoted comments versus recent post-patch comments on the same 145 YouTube glitch videos.',
    },
    {
      title: "6. Peer Help in Replies & How Players Respond",
      img: "figures/fig6_depth_symmetry_and_dyads.png",
      pdf: "figures/fig6_depth_symmetry_and_dyads.pdf",
      cap: '<strong class="cap-lead">Plate 6.</strong> Peer help in main comments versus direct replies (left) and how players respond to each opening comment type across 3,427 linked pairs (right).',
    },
  ];
  const figBtns = document.querySelectorAll("#fig-chips .chip");
  const figImg = document.getElementById("fig-img");
  const figTitle = document.getElementById("fig-title");
  const figCap = document.getElementById("fig-cap");
  const figPdf = document.getElementById("fig-pdf");
  const figPng = document.getElementById("fig-png");

  function renderPlate(i) {
    const f = PLATES[i];
    figBtns.forEach((b, j) => b.setAttribute("aria-pressed", String(j === i)));
    figImg.src = f.img;
    figImg.alt = f.title;
    figTitle.textContent = f.title;
    figCap.innerHTML = f.cap;
    figPdf.href = f.pdf;
    figPng.href = f.img;
  }
  figBtns.forEach((b, i) => b.addEventListener("click", () => renderPlate(i)));
  renderPlate(0);

  // =========================================================================
  // 6. RELIABILITY BARS (INSIDE DRAWER), PATCH LOG & COPY BIBTEX
  // =========================================================================
  const REL_LABELS = {
    just_in_time_scaffolding: "Error warnings included",
    glitch_domain: "Glitch topic (5 groups)",
    extrinsic_hype_vs_mastery: "Clickbait / hype framing",
    spatial_visual_structuring: "Visual & map pointers",
    worked_example_quality: "Step-by-step walkthrough",
    adaptive_transfer_prompt: "Suggests variations / transfer",
    self_efficacy_framing: "Encouraging vs. discouraging tone",
    procedural_complexity: "Fragile multi-step glitch",
    undoing_misconceptions: "Corrects common myths",
    analogy_or_prior_knowledge: "Uses analogy / prior game",
    artifact_role: "Type of post (5 roles)",
    causal_mechanism_depth: "Explains why it works",
    contrasting_cases: "Compares what works vs. fails",
    community_norms_epistemic: "Fact-checking & patch notes",
    reports_empirical_test: "Tested it themselves",
    mentions_patch_or_version: "Mentions patch / version",
    challenges_or_debunks_claim: "Calls out broken video",
    shows_transfer_or_innovation: "Tries new variant",
    collaborative_norm_signal: "Constructive peer norm",
    self_efficacy_valence: "Player confidence / frustration",
    learner_response_type: "Main comment category",
    provides_corrective_feedback: "Offers concrete fix / tip",
    shows_self_explanation_or_mechanism: "Explains why in comment",
  };

  const relBars = document.getElementById("rel-bars");
  const relTabs = document.querySelectorAll("#rel-tabs .chip");

  function renderRel(kind) {
    relTabs.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.rel === kind)));
    const entries = Object.entries(D.reliability[kind])
      .filter(([k, v]) => v !== null && k !== "is_informal_learning")
      .sort((a, b) => b[1] - a[1]);

    relBars.innerHTML = entries.map(([k, v]) => {
      const cls = v >= 0.8 ? "" : v >= 0.67 ? "mid" : "low";
      return `
        <div class="rel-row">
          <span class="rel-name" title="${k}">${REL_LABELS[k] || k}</span>
          <div class="rel-track"><div class="rel-fill ${cls}" style="width:${Math.max(3, Math.min(100, v * 100))}%"></div></div>
          <span class="rel-val">${v.toFixed(2)}</span>
        </div>`;
    }).join("");
  }
  relTabs.forEach((b) => b.addEventListener("click", () => renderRel(b.dataset.rel)));
  renderRel("artifacts");

  const patchTbody = document.getElementById("patch-tbody");
  patchTbody.innerHTML = D.patches
    .filter((p) => ["official_launch", "major_patch", "exploit_and_bug_patch", "snapshot"].includes(p.event_type))
    .map((p) => `<tr><td style="white-space:nowrap">${p.date_utc}</td><td style="white-space:nowrap"><code>${p.version_ps5}</code></td><td>${p.summary_notes}</td></tr>`)
    .join("");

  const copyBtn = document.getElementById("copy-cite");
  const bibPre = document.getElementById("bibtex-pre");
  if (copyBtn && bibPre) {
    copyBtn.addEventListener("click", () => {
      navigator.clipboard?.writeText(bibPre.textContent).then(() => {
        copyBtn.textContent = "Copied ✓";
        setTimeout(() => { copyBtn.textContent = "Copy"; }, 1800);
      });
    });
  }
})();
