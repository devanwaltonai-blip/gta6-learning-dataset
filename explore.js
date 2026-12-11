(() => {
  const D = window.GTA6_DATA;
  if (!D) return;

  const SVG_NS = "http://www.w3.org/2000/svg";
  const SANS = 'DM,-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif';

  const PLAT_NAMES = ["YouTube", "Reddit", "TikTok", "X / Twitter"];
  const DOM_NAMES = [
    "Unregisterable Vehicles",
    "Vehicle Reg. Mechanics",
    "Money Duplication",
    "God Mode & OOB",
    "Other / Technical",
  ];
  const ERA_NAMES = ["Pre-Launch", "Launch v1.002", "Patch 1.003.000", "Patch 1.003.001"];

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
    if (p < 1e-12) return "< 10⁻¹²";
    if (p < 1e-6) return "< 10⁻⁶";
    if (p < 0.001) return "< 0.001";
    if (p < 0.01) return "< 0.01";
    return p.toFixed(3);
  }

  function complexityBand(v) {
    if (v >= 2.25) return "Fragile 5+ step chain";
    if (v >= 1.5) return "Multi-step exploit";
    if (v >= 0.75) return "1–2 step quirk / guide";
    return "Simple / single action";
  }

  function causalBand(v) {
    if (v >= 2.0) return "Systems mental model";
    if (v >= 1.0) return "Partial state hint";
    return "Blind recipe (steps only)";
  }

  function workedBand(v) {
    if (v >= 2.0) return "Complete step-by-step";
    if (v >= 1.0) return "Partial walkthrough";
    return "No worked example";
  }

  function hypeBand(v) {
    if (v >= 2.0) return "Heavy clickbait / hype";
    if (v >= 1.0) return "Moderate hype framing";
    return "Matter-of-fact / mastery";
  }

  // =========================================================================
  // 1. FIGURE 1: OPEN-L MONOCHROME PATCH COMPLEXITY RATCHET
  // =========================================================================
  const ERA_META = {
    launch_1_002: {
      short: "Launch v1.002",
      dates: "Nov 19–29",
      title: "Launch Window · v1.002 (Nov 19–29, 2026)",
      note: "Early discovery phase: simpler 1–2 step exploits and registration guides dominate (complexity 1.43/3), with the highest baseline causal explanation (0.46/3). Only 20.6% mention patches.",
    },
    patch_1_003_000: {
      short: "Patch 1.003.000",
      dates: "Nov 30–Dec 7",
      title: "First Major Title Update · v1.003.000 (Nov 30–Dec 7, 2026)",
      note: "Rockstar ships 117 fixes targeting Chapter 3 character-switching and progression bugs. Surviving exploit recipes climb in procedural complexity (1.73/3) while causal explanation drops (0.35/3).",
    },
    patch_1_003_001: {
      short: "Patch 1.003.001",
      dates: "Dec 8–10",
      title: "Exploit Hotfix · v1.003.001 (Dec 8–10, 2026)",
      note: "Rockstar patches a major money exploit, phone-clipping OOB bugs, and Mod Shop traps. Post-patch workarounds hit peak complexity (1.98/3) and 50.9% mention patches, yet causal explanation falls to 0.30/3.",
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

    const ml = 58, mr = 24, mt = 38, mb = 44;
    const W = 540, H = 245;
    const xPos = [122, 286, 450];
    const yScale = (v) => (H - mb) - (v / 3.0) * (H - mt - mb);

    // Subtle highlight column for active era (muted pastel slate tint)
    const activeIdx = eraKeys.indexOf(activeEra);
    if (activeIdx >= 0) {
      ratchetSvg.appendChild(el("rect", {
        x: xPos[activeIdx] - 32,
        y: mt - 4,
        width: 64,
        height: (H - mb) - mt + 4,
        fill: "#ebf0f3",
      }));
    }

    // Open-L Axes ONLY (Zero gridlines per Schwartz & Greeno line-chart rule)
    ratchetSvg.appendChild(el("line", { x1: ml, y1: mt, x2: ml, y2: H - mb, stroke: "#111111", "stroke-width": 1.3 }));
    ratchetSvg.appendChild(el("line", { x1: ml, y1: H - mb, x2: W - mr, y2: H - mb, stroke: "#111111", "stroke-width": 1.3 }));

    // Outward Y ticks (4 clean ticks: 0, 1, 2, 3)
    [0, 1, 2, 3].forEach((v) => {
      const y = yScale(v);
      ratchetSvg.appendChild(el("line", { x1: ml - 5, y1: y, x2: ml, y2: y, stroke: "#111111", "stroke-width": 1.2 }));
      ratchetSvg.appendChild(el("text", {
        x: ml - 10, y: y + 4, fill: "#111111", "font-size": 11.5, "font-family": SANS, "text-anchor": "end",
      }, v.toFixed(0)));
    });
    ratchetSvg.appendChild(el("text", {
      x: 16, y: (mt + H - mb) / 2, fill: "#111111", "font-size": 11.5, "font-weight": 600, "font-family": SANS,
      "text-anchor": "middle", transform: `rotate(-90 16 ${(mt + H - mb) / 2})`,
    }, "Mean Rubric Score (0–3)"));

    // Outward X ticks + labels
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

    const compPts = eraKeys.map((k, i) => [xPos[i], yScale(D.patch_eras[k].mean_procedural_complexity), D.patch_eras[k].mean_procedural_complexity]);
    const causPts = eraKeys.map((k, i) => [xPos[i], yScale(D.patch_eras[k].mean_causal_depth), D.patch_eras[k].mean_causal_depth]);

    // Series 1: Solid Black line (Procedural Complexity)
    ratchetSvg.appendChild(el("polyline", {
      points: compPts.map((p) => `${p[0]},${p[1]}`).join(" "),
      fill: "none", stroke: "#000000", "stroke-width": 2.2,
    }));
    // Series 2: Dotted Black line (Causal Mechanism Depth)
    ratchetSvg.appendChild(el("polyline", {
      points: causPts.map((p) => `${p[0]},${p[1]}`).join(" "),
      fill: "none", stroke: "#111111", "stroke-width": 1.9, "stroke-dasharray": "4 4",
    }));

    // Markers (filled ● vs hollow ○)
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

    // Clean Boxed Legend (top-left inside whitespace)
    ratchetSvg.appendChild(el("rect", { x: 68, y: 10, width: 392, height: 26, fill: "#ffffff", stroke: "#111111", "stroke-width": 0.9 }));
    ratchetSvg.appendChild(el("line", { x1: 78, y1: 23, x2: 104, y2: 23, stroke: "#000000", "stroke-width": 2.2 }));
    ratchetSvg.appendChild(el("circle", { cx: 91, cy: 23, r: 4, fill: "#000000" }));
    ratchetSvg.appendChild(el("text", { x: 112, y: 27, fill: "#111111", "font-size": 11, "font-weight": 600, "font-family": SANS }, "Procedural Complexity (↑)"));

    ratchetSvg.appendChild(el("line", { x1: 264, y1: 23, x2: 290, y2: 23, stroke: "#111111", "stroke-width": 1.9, "stroke-dasharray": "4 3" }));
    ratchetSvg.appendChild(el("circle", { cx: 277, cy: 23, r: 4, fill: "#ffffff", stroke: "#000000", "stroke-width": 1.8 }));
    ratchetSvg.appendChild(el("text", { x: 298, y: 27, fill: "#111111", "font-size": 11, "font-weight": 600, "font-family": SANS }, "Causal Mechanism Depth (↓)"));

    // Paired Precision Table
    ratchetTbody.innerHTML = eraKeys.map((k) => {
      const st = D.patch_eras[k];
      const m = ERA_META[k];
      return `
        <tr class="clickable" data-era="${k}" aria-selected="${k === activeEra}">
          <td>${m.short} (${m.dates})</td>
          <td class="num">${st.n}</td>
          <td class="num">${(st.mean_procedural_complexity + 1e-9).toFixed(2)}</td>
          <td class="num">${(st.mean_causal_depth + 1e-9).toFixed(2)}</td>
          <td class="num">${st.pct_mentions_patch_kw.toFixed(1)}%</td>
        </tr>`;
    }).join("");
    ratchetTbody.querySelectorAll("tr").forEach((tr) => {
      tr.addEventListener("click", () => renderRatchet(tr.dataset.era));
    });

    const info = ERA_META[activeEra];
    const st = D.patch_eras[activeEra];
    eraDetail.innerHTML = `<b>${info.title}:</b> ${info.note} <span style="display:block;margin-top:5px;color:#544738;font-weight:600">n = ${st.n} artifacts &middot; Epistemic Norms ${st.mean_epistemic_norms.toFixed(2)}/2 &middot; Patch keywords ${st.pct_mentions_patch_kw.toFixed(1)}%</span>`;
  }
  eraBtns.forEach((b) => b.addEventListener("click", () => renderRatchet(b.dataset.era)));
  renderRatchet("patch_1_003_001");

  // =========================================================================
  // 2. FIGURE 2: MONOCHROME 922-ARTIFACT SCATTERPLOT + PAIRED DOMAIN TABLE
  // =========================================================================
  const scatterSvg = document.getElementById("scatter-svg");
  const quadCount = document.getElementById("quad-count");
  const quadBlind = document.getElementById("quad-blind");
  const quadBlindLbl = document.getElementById("quad-blind-lbl");
  const pointCard = document.getElementById("point-card");
  const filterBtns = document.querySelectorAll("#scatter-filters .chip");
  const domainTbody = document.getElementById("domain-tbody");

  function jitter(idx, salt) {
    const x = Math.sin(idx * 12.9898 + salt * 78.233) * 43758.5453;
    return (x - Math.floor(x) - 0.5) * 0.08;
  }

  const sx = (v) => 66 + (Math.max(0, Math.min(3, v)) / 3) * 546;
  const sy = (v) => 388 - (Math.max(0, Math.min(3, v)) / 3) * 336;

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
      <h4>${plat} &middot; ${dom}</h4>
      <p class="meta"><strong>${creator}</strong> &middot; ${era}</p>
      <div class="p-stats">
        <div class="p-stat"><small>Procedural Complexity</small><b>${pt[3].toFixed(2)} / 3.0</b><em>${complexityBand(pt[3])}</em></div>
        <div class="p-stat"><small>Causal Mechanism Depth</small><b>${pt[4].toFixed(2)} / 3.0</b><em>${causalBand(pt[4])}</em></div>
        <div class="p-stat"><small>Worked Example Quality</small><b>${pt[5].toFixed(2)} / 3.0</b><em>${workedBand(pt[5])}</em></div>
        <div class="p-stat"><small>Clickbait / Hype Framing</small><b>${pt[6].toFixed(2)} / 3.0</b><em>${hypeBand(pt[6])}</em></div>
      </div>
      ${url ? `<a class="src-link" href="${url}" target="_blank" rel="noopener noreferrer">Open original public ${plat} artifact ↗</a>` : ""}
    `;
  }

  function drawScatterMark(platIdx, cx, cy, r, active) {
    const op = active ? 0.85 : 0.16;
    if (platIdx === 0) {
      // YouTube: filled black circle ●
      return el("circle", { cx, cy, r, fill: active ? "#111111" : "#999999", opacity: op });
    }
    if (platIdx === 2) {
      // TikTok: filled charcoal diamond ◆
      const d = r * 1.18;
      return el("polygon", {
        points: `${cx},${cy - d} ${cx + d},${cy} ${cx},${cy + d} ${cx - d},${cy}`,
        fill: active ? "#555555" : "#aaaaaa",
        opacity: op,
      });
    }
    if (platIdx === 1) {
      // Reddit: hollow white circle ○
      return el("circle", {
        cx, cy, r: r * 1.04,
        fill: active ? "#ffffff" : "none",
        stroke: active ? "#111111" : "#999999",
        "stroke-width": active ? 1.3 : 0.9,
        opacity: active ? 0.92 : 0.2,
      });
    }
    // X: hollow triangle △
    const h = r * 1.25;
    return el("polygon", {
      points: `${cx},${cy - h} ${cx + h},${cy + h * 0.85} ${cx - h},${cy + h * 0.85}`,
      fill: active ? "#ffffff" : "none",
      stroke: active ? "#2c4454" : "#999999",
      "stroke-width": active ? 1.3 : 0.9,
      opacity: active ? 0.92 : 0.2,
    });
  }

  function renderScatter(flt) {
    filterBtns.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.filter === flt)));
    scatterSvg.innerHTML = "";

    // Restrained pastel zone washes inside white plot frame
    scatterSvg.appendChild(el("rect", { x: sx(0), y: sy(3), width: sx(3) - sx(0), height: sy(0) - sy(3), fill: "#ffffff" }));
    scatterSvg.appendChild(el("rect", { x: sx(1.5), y: sy(1.5), width: sx(3) - sx(1.5), height: sy(0) - sy(1.5), fill: "#faf2f0" }));
    scatterSvg.appendChild(el("rect", { x: sx(1.5), y: sy(3), width: sx(3) - sx(1.5), height: sy(1.5) - sy(3), fill: "#f2f6f3" }));

    // Thin light-gray gridlines & 1.5 dotted midpoint lines
    [0, 1, 1.5, 2, 3].forEach((v) => {
      const x = sx(v), y = sy(v);
      const isMid = v === 1.5;
      if (v > 0 && v < 3) {
        scatterSvg.appendChild(el("line", {
          x1: sx(0), x2: sx(3), y1: y, y2: y,
          stroke: isMid ? "#7d838a" : "#e8ebe6",
          "stroke-dasharray": isMid ? "4 4" : "",
          "stroke-width": isMid ? 1.1 : 0.8,
        }));
        scatterSvg.appendChild(el("line", {
          x1: x, x2: x, y1: sy(3), y2: sy(0),
          stroke: isMid ? "#7d838a" : "#e8ebe6",
          "stroke-dasharray": isMid ? "4 4" : "",
          "stroke-width": isMid ? 1.1 : 0.8,
        }));
      }
      if (!isMid) {
        scatterSvg.appendChild(el("line", { x1: sx(0) - 5, x2: sx(0), y1: y, y2: y, stroke: "#111111", "stroke-width": 1.2 }));
        scatterSvg.appendChild(el("text", { x: sx(0) - 10, y: y + 4, fill: "#111111", "font-size": 11.5, "font-family": SANS, "text-anchor": "end" }, v.toFixed(0)));
        scatterSvg.appendChild(el("line", { x1: x, x2: x, y1: sy(0), y2: sy(0) + 5, stroke: "#111111", "stroke-width": 1.2 }));
        scatterSvg.appendChild(el("text", { x, y: sy(0) + 19, fill: "#111111", "font-size": 11.5, "font-family": SANS, "text-anchor": "middle" }, v.toFixed(0)));
      }
    });

    // Complete 1:1 plot border (standard scatter frame)
    scatterSvg.appendChild(el("rect", {
      x: sx(0), y: sy(3), width: sx(3) - sx(0), height: sy(0) - sy(3),
      fill: "none", stroke: "#111111", "stroke-width": 1.2,
    }));

    // Axis titles with explicit scale anchors
    scatterSvg.appendChild(el("text", {
      x: (sx(0) + sx(3)) / 2, y: 424, fill: "#111111", "font-size": 11.5, "font-weight": 600, "font-family": SANS, "text-anchor": "middle",
    }, "Procedural Complexity (0 = single action · 3 = fragile 5+ step chain)"));
    scatterSvg.appendChild(el("text", {
      x: 18, y: (sy(0) + sy(3)) / 2, fill: "#111111", "font-size": 11.5, "font-weight": 600, "font-family": SANS,
      "text-anchor": "middle", transform: `rotate(-90 18 ${(sy(0) + sy(3)) / 2})`,
    }, "Causal Mechanism Depth (0 = blind recipe · 3 = systems model)"));

    // Top boxed legend for platform shapes
    scatterSvg.appendChild(el("rect", { x: 66, y: 10, width: 546, height: 28, fill: "#ffffff", stroke: "#111111", "stroke-width": 0.9 }));
    const legSpecs = [
      { idx: 0, label: "YouTube (video)", x: 88 },
      { idx: 2, label: "TikTok (short clip)", x: 222 },
      { idx: 1, label: "Reddit (text thread)", x: 364 },
      { idx: 3, label: "X / Twitter", x: 512 },
    ];
    legSpecs.forEach((sp) => {
      scatterSvg.appendChild(drawScatterMark(sp.idx, sp.x, 24, 4.2, true));
      scatterSvg.appendChild(el("text", { x: sp.x + 10, y: 28, fill: "#111111", "font-size": 11, "font-family": SANS }, sp.label));
    });

    // Plot dimmed background points first, then active points
    const activePts = [];
    D.points.forEach((pt, idx) => {
      const hit = matchesFilter(pt, flt);
      if (hit) activePts.push([pt, idx]);
      else {
        scatterSvg.appendChild(drawScatterMark(pt[0], sx(pt[3] + jitter(idx, 1)), sy(pt[4] + jitter(idx, 2)), 2.5, false));
      }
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

    // Draw crisp quadrant badges on top of points so marks never obscure labels
    scatterSvg.appendChild(el("rect", {
      x: sx(3) - 242, y: sy(3) + 6, width: 234, height: 18, rx: 2,
      fill: "rgba(242,246,243,0.92)", stroke: "#bed0c2", "stroke-width": 0.8,
    }));
    scatterSvg.appendChild(el("text", {
      x: sx(3) - 14, y: sy(3) + 18.5, fill: "#325039", "font-size": 10, "font-weight": 700, "font-family": SANS, "text-anchor": "end",
    }, "ADAPTIVE EXPERTISE ZONE (0.0% of glitches)"));

    scatterSvg.appendChild(el("rect", {
      x: sx(3) - 186, y: sy(1.5) + 6, width: 178, height: 18, rx: 2,
      fill: "rgba(250,242,240,0.94)", stroke: "#d7bab3", "stroke-width": 0.8,
    }));
    scatterSvg.appendChild(el("text", {
      x: sx(3) - 14, y: sy(1.5) + 18.5, fill: "#75423a", "font-size": 10, "font-weight": 700, "font-family": SANS, "text-anchor": "end",
    }, "BLIND “SYMBOL PUSHING” ZONE"));

    // Update live slice stats
    const highC = activePts.filter(([p]) => p[3] >= 1.5);
    const lowCaus = highC.filter(([p]) => p[4] < 1.0);
    quadCount.textContent = activePts.length.toLocaleString();
    if (highC.length > 0) {
      quadBlind.textContent = ((100 * lowCaus.length) / highC.length).toFixed(1) + "%";
      quadBlindLbl.textContent = `of ${highC.length} high-complexity items (≥1.5) in this slice score <1.0 causal`;
    } else {
      const meanC = activePts.reduce((a, [p]) => a + p[4], 0) / Math.max(1, activePts.length);
      quadBlind.textContent = meanC.toFixed(2);
      quadBlindLbl.textContent = "mean causal mechanism depth (0–3) in this slice";
    }
  }
  filterBtns.forEach((b) => b.addEventListener("click", () => renderScatter(b.dataset.filter)));
  renderScatter("all");

  // Populate Paired Domain Precision Table (Table 1)
  const domRows = [
    { label: "Unregisterable Vehicles (Primary Focus)", flt: "dom:0", key: "unregisterable_vehicles" },
    { label: "Money Duplication Glitches", flt: "dom:2", key: "money_duplication" },
    { label: "God Mode & Out-of-Bounds (OOB)", flt: "dom:3", key: "combat_movement_oob" },
    { label: "Vehicle Registration Mechanics", flt: "dom:1", key: "vehicle_registration_mechanics" },
    { label: "Other Game Mechanics / Technical", flt: "dom:4", key: "other_game_mechanic" },
  ];
  const techPts = D.points.filter((p) => (p[7] & 1) !== 0);
  const avg = (arr, col) => arr.reduce((s, p) => s + p[col], 0) / Math.max(1, arr.length);

  domainTbody.innerHTML =
    domRows.map((r) => {
      const d = D.domains[r.key];
      return `
        <tr class="clickable" data-flt="${r.flt}">
          <td>${r.label}</td>
          <td class="num">${d.n}</td>
          <td class="num">${d.procedural_complexity.toFixed(2)}</td>
          <td class="num">${d.causal_mechanism_depth.toFixed(2)}</td>
          <td class="num">${d.worked_example_quality.toFixed(2)}</td>
          <td class="num">${d.extrinsic_hype_vs_mastery.toFixed(2)}</td>
        </tr>`;
    }).join("") +
    `<tr class="clickable highlight-row" data-flt="flag:tech">
       <td>Technical / Speedrun Benchmark (Stress Test)</td>
       <td class="num">${techPts.length}</td>
       <td class="num">${avg(techPts, 3).toFixed(2)}</td>
       <td class="num">${avg(techPts, 4).toFixed(2)}</td>
       <td class="num">${avg(techPts, 5).toFixed(2)}</td>
       <td class="num">${avg(techPts, 6).toFixed(2)}</td>
     </tr>`;
  domainTbody.querySelectorAll("tr").forEach((tr) => {
    tr.addEventListener("click", () => renderScatter(tr.dataset.flt));
  });

  // =========================================================================
  // 3. FIGURE 3: MONOCHROME HATCHED VS SOLID POST-PATCH DECAY CHART + TABLE
  // =========================================================================
  const DECAY_ROWS = [
    { key: "patch_or_edge_case_audit", src: "response_types", short: ["Patch /", "Edge Audit"], lbl: "Patch / Edge-Case Audit", abcs: "ABCs Ch. C & U", quote: "“Patched in 1.003.001 on PS5 — the trailer police truck no longer lets you drive into Pay ’n’ Spray.”", note: "Patch auditing nearly doubles (+12.3 pp) as latecomers discover exploits broken by Title Update 1.003.001." },
    { key: "challenges_or_debunks_claim", src: "binary_metrics", short: ["Debunks", "Claim"], lbl: "Challenges / Debunks Claim", abcs: "ABCs Ch. U (Undoing)", quote: "“Clickbait — Rockstar hotfixed this two days ago and the pinned comment still claims it works.”", note: "Skepticism and claim debunking surge by +8.6 pp in newest comments as outdated tutorials remain top-ranked." },
    { key: "frustrated_stuck", src: "efficacy", short: ["Frustrated", "/ Stuck"], lbl: "Frustrated / Stuck Efficacy", abcs: "ABCs Ch. Y (Yes I Can)", quote: "“Spent an hour farming the sheriff spawn in Port Gellhorn and it despawned anyway. Giving up.”", note: "Learner frustration rises nearly 50% relative (10.7% → 15.9%) when brittle recipes fail without causal mental models." },
    { key: "mastery_confident", src: "efficacy", short: ["Mastery", "Efficacy"], lbl: "Mastery / Confident Efficacy", abcs: "ABCs Ch. Y (Yes I Can)", quote: "“Got the unmarked Bison registered on my second attempt — stored safely in my La Perle garage!”", note: "Expressed mastery drops sharply (−5.5 pp) between the early upvoted wave and post-patch arrivals." },
    { key: "peer_teaching_scaffolding", src: "response_types", short: ["Peer", "Teaching"], lbl: "Peer Teaching / Scaffolding", abcs: "ABCs Ch. T & L", quote: "“You have to finish Randy’s Chapter 3 mission for the Keyless Cloner first, then unhook the trailer outside.”", note: "Early helpful peers move on to newer glitches, causing peer-scaffolding rates to fall by −7.9 pp right when novices need help most." },
    { key: "reports_empirical_test", src: "binary_metrics", short: ["Empirical", "Test"], lbl: "Firsthand Empirical Test", abcs: "ABCs Ch. H & F", quote: "“Tested on Xbox Series X v1.0.3.1 — still works for monster trucks if you reload near the boundary.”", note: "Roughly a third of commenters in both waves run hands-on verification tests in their own playthroughs." },
  ];

  const decaySvg = document.getElementById("decay-svg");
  const decayTbody = document.getElementById("decay-tbody");
  const decayDetail = document.getElementById("decay-detail");

  function renderDecay(activeIdx) {
    decaySvg.innerHTML = "";
    addHatchPattern(decaySvg, "hatch-decay");

    const W = 600, H = 320, ml = 56, mr = 18, mt = 44, mb = 58;
    const plotW = W - ml - mr;
    const plotH = H - mt - mb;
    const yMax = 40;
    const yS = (v) => (H - mb) - (v / yMax) * plotH;

    // Horizontal dotted gridlines ONLY (0, 10, 20, 30, 40%)
    [0, 10, 20, 30, 40].forEach((v) => {
      const y = yS(v);
      if (v > 0) {
        decaySvg.appendChild(el("line", { x1: ml, x2: W - mr, y1: y, y2: y, stroke: "#c4c8c2", "stroke-dasharray": "2 3", "stroke-width": 1 }));
      }
      decaySvg.appendChild(el("line", { x1: ml - 5, x2: ml, y1: y, y2: y, stroke: "#111111", "stroke-width": 1.2 }));
      decaySvg.appendChild(el("text", { x: ml - 10, y: y + 4, fill: "#111111", "font-size": 11, "font-family": SANS, "text-anchor": "end" }, v + "%"));
    });

    // Open-L spines
    decaySvg.appendChild(el("line", { x1: ml, y1: mt, x2: ml, y2: H - mb, stroke: "#111111", "stroke-width": 1.3 }));
    decaySvg.appendChild(el("line", { x1: ml, y1: H - mb, x2: W - mr, y2: H - mb, stroke: "#111111", "stroke-width": 1.3 }));
    decaySvg.appendChild(el("text", {
      x: 15, y: mt + plotH / 2, fill: "#111111", "font-size": 11.5, "font-weight": 600, "font-family": SANS,
      "text-anchor": "middle", transform: `rotate(-90 15 ${mt + plotH / 2})`,
    }, "Share of Top-Level Comments (%)"));

    // Boxed Legend (Hatched vs Solid Black)
    decaySvg.appendChild(el("rect", { x: ml + 8, y: 8, width: 416, height: 26, fill: "#ffffff", stroke: "#111111", "stroke-width": 0.9 }));
    decaySvg.appendChild(el("rect", { x: ml + 18, y: 15, width: 16, height: 12, fill: "url(#hatch-decay)", stroke: "#111111", "stroke-width": 1 }));
    decaySvg.appendChild(el("text", { x: ml + 40, y: 25, fill: "#111111", "font-size": 11, "font-weight": 600, "font-family": SANS }, "Top / Early Comments (n = 4,402)"));
    decaySvg.appendChild(el("rect", { x: ml + 232, y: 15, width: 16, height: 12, fill: "#1a1a1a", stroke: "#111111", "stroke-width": 1 }));
    decaySvg.appendChild(el("text", { x: ml + 254, y: 25, fill: "#111111", "font-size": 11, "font-weight": 600, "font-family": SANS }, "Newest / Post-Patch (n = 1,582)"));

    const step = plotW / DECAY_ROWS.length;
    const bw = 24;

    DECAY_ROWS.forEach((item, idx) => {
      const row = D.top_vs_newest[item.src][item.key];
      const cx = ml + step * (idx + 0.5);
      const isAct = idx === activeIdx;

      if (isAct) {
        decaySvg.appendChild(el("rect", {
          x: cx - step * 0.44, y: mt, width: step * 0.88, height: plotH, fill: "#ebf0f3",
        }));
      }

      const h1 = (row.top_pct / yMax) * plotH;
      const h2 = (row.newest_pct / yMax) * plotH;

      const grp = el("g", { style: "cursor:pointer" });
      grp.appendChild(el("rect", { x: cx - bw - 2, y: H - mb - h1, width: bw, height: h1, fill: "url(#hatch-decay)", stroke: "#111111", "stroke-width": 1.1 }));
      grp.appendChild(el("rect", { x: cx + 2, y: H - mb - h2, width: bw, height: h2, fill: "#1a1a1a", stroke: "#111111", "stroke-width": 1.1 }));
      // Invisible click target covering group
      grp.appendChild(el("rect", { x: cx - step * 0.45, y: mt, width: step * 0.9, height: plotH + 42, fill: "transparent" }));
      grp.addEventListener("click", () => renderDecay(idx));
      decaySvg.appendChild(grp);

      // Clean 2-line X labels (ZERO numbers stamped on bars!)
      decaySvg.appendChild(el("text", {
        x: cx, y: H - mb + 17, fill: "#111111", "font-size": 11, "font-weight": isAct ? 700 : 500, "font-family": SANS, "text-anchor": "middle",
      }, item.short[0]));
      decaySvg.appendChild(el("text", {
        x: cx, y: H - mb + 31, fill: "#111111", "font-size": 11, "font-weight": isAct ? 700 : 500, "font-family": SANS, "text-anchor": "middle",
      }, item.short[1]));
    });

    // Paired Precision Table
    decayTbody.innerHTML = DECAY_ROWS.map((item, idx) => {
      const row = D.top_vs_newest[item.src][item.key];
      const sign = row.diff_pp > 0 ? "+" : "";
      return `
        <tr class="clickable" data-idx="${idx}" aria-selected="${idx === activeIdx}">
          <td>${item.lbl}</td>
          <td class="num">${row.top_pct.toFixed(1)}%</td>
          <td class="num">${row.newest_pct.toFixed(1)}%</td>
          <td class="num">${sign}${row.diff_pp.toFixed(1)}</td>
          <td class="num">${fmtP(row.p)}</td>
        </tr>`;
    }).join("");
    decayTbody.querySelectorAll("tr").forEach((tr) => {
      tr.addEventListener("click", () => renderDecay(Number(tr.dataset.idx)));
    });

    // Active quote callout
    const cur = DECAY_ROWS[activeIdx];
    const row = D.top_vs_newest[cur.src][cur.key];
    const sign = row.diff_pp > 0 ? "+" : "";
    decayDetail.innerHTML = `
      <span class="tag">${cur.abcs} &middot; Shift ${sign}${row.diff_pp.toFixed(1)} pp (p ${fmtP(row.p)})</span>
      <h3>${cur.lbl}</h3>
      <blockquote>${cur.quote}</blockquote>
      <p>${cur.note}</p>
      <p class="footnote">Matched sample: ${D.top_vs_newest.n_dual_stream_videos} dual-stream YouTube videos (${D.top_vs_newest.n_top_comments.toLocaleString()} Top vs. ${D.top_vs_newest.n_newest_comments.toLocaleString()} Newest comments). Quotes are anonymized illustrative composites.</p>
    `;
  }
  renderDecay(0);

  // =========================================================================
  // 4A. FIGURE 4A: DEPTH-0 VS DEPTH>=1 PEER-TEACHING LIFT (MONOCHROME BARS)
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
      if (v > 0) {
        liftSvg.appendChild(el("line", { x1: ml, x2: W - mr, y1: y, y2: y, stroke: "#c4c8c2", "stroke-dasharray": "2 3", "stroke-width": 1 }));
      }
      liftSvg.appendChild(el("line", { x1: ml - 5, x2: ml, y1: y, y2: y, stroke: "#111111", "stroke-width": 1.2 }));
      liftSvg.appendChild(el("text", { x: ml - 10, y: y + 4, fill: "#111111", "font-size": 11, "font-family": SANS, "text-anchor": "end" }, v + "%"));
    });
    liftSvg.appendChild(el("line", { x1: ml, y1: mt, x2: ml, y2: H - mb, stroke: "#111111", "stroke-width": 1.3 }));
    liftSvg.appendChild(el("line", { x1: ml, y1: H - mb, x2: W - mr, y2: H - mb, stroke: "#111111", "stroke-width": 1.3 }));
    liftSvg.appendChild(el("text", {
      x: 15, y: mt + plotH / 2, fill: "#111111", "font-size": 11.5, "font-weight": 600, "font-family": SANS,
      "text-anchor": "middle", transform: `rotate(-90 15 ${mt + plotH / 2})`,
    }, "Peer Teaching Rate (%)"));

    // Legend
    liftSvg.appendChild(el("rect", { x: ml + 8, y: 8, width: 356, height: 24, fill: "#ffffff", stroke: "#111111", "stroke-width": 0.9 }));
    liftSvg.appendChild(el("rect", { x: ml + 16, y: 14, width: 15, height: 11, fill: "url(#hatch-lift)", stroke: "#111111", "stroke-width": 1 }));
    liftSvg.appendChild(el("text", { x: ml + 37, y: 24, fill: "#111111", "font-size": 10.8, "font-weight": 600, "font-family": SANS }, "Depth 0 (top-level)"));
    liftSvg.appendChild(el("rect", { x: ml + 178, y: 14, width: 15, height: 11, fill: "#1a1a1a", stroke: "#111111", "stroke-width": 1 }));
    liftSvg.appendChild(el("text", { x: ml + 199, y: 24, fill: "#111111", "font-size": 10.8, "font-weight": 600, "font-family": SANS }, "Depth ≥ 1 (nested replies)"));

    const step = plotW / liftPlats.length;
    const bw = 34;

    liftPlats.forEach(({ k, name }, i) => {
      const r = D.depth_lift[k];
      const cx = ml + step * (i + 0.5);
      const h0 = (r.peer_teaching_d0_pct / yMax) * plotH;
      const h1 = (r.peer_teaching_d1_pct / yMax) * plotH;

      liftSvg.appendChild(el("rect", { x: cx - bw - 3, y: H - mb - h0, width: bw, height: h0, fill: "url(#hatch-lift)", stroke: "#111111", "stroke-width": 1.1 }));
      liftSvg.appendChild(el("rect", { x: cx + 3, y: H - mb - h1, width: bw, height: h1, fill: "#1a1a1a", stroke: "#111111", "stroke-width": 1.1 }));
      liftSvg.appendChild(el("text", { x: cx, y: H - mb + 20, fill: "#111111", "font-size": 12, "font-weight": 600, "font-family": SANS, "text-anchor": "middle" }, name));
    });

    liftTbody.innerHTML = liftPlats.map(({ k, name }) => {
      const r = D.depth_lift[k];
      const isHi = k === "tiktok";
      return `
        <tr class="${isHi ? "highlight-row" : ""}">
          <td>${name} <span style="color:#5c6268;font-weight:400">(n=${(r.n_depth0 + r.n_depth1plus).toLocaleString()})</span></td>
          <td class="num">${r.peer_teaching_d0_pct.toFixed(1)}%</td>
          <td class="num">${r.peer_teaching_d1_pct.toFixed(1)}%</td>
          <td class="num">${r.op_reply_d1_pct.toFixed(1)}%</td>
          <td class="num">${fmtP(r.peer_teaching_p)}</td>
        </tr>`;
    }).join("");
  })();

  // =========================================================================
  // 4B. FIGURE 4B: PARENT -> DIRECT REPLY HORIZONTAL MONOCHROME BAR CHART
  // =========================================================================
  const dyadSvg = document.getElementById("dyad-svg");
  const dyadCallout = document.getElementById("dyad-callout");
  const dyadChips = document.querySelectorAll("#dyad-chips .chip");
  const CHILD_ORDER = [
    { key: "peer_teaching_scaffolding", lbl: "Peer Teaching / Scaffolding" },
    { key: "troubleshooting_failure", lbl: "Follow-up Question / Stuck" },
    { key: "patch_or_edge_case_audit", lbl: "Patch / Edge-Case Audit" },
    { key: "replication_success", lbl: "Success Confirmation" },
    { key: "causal_theorizing_or_transfer", lbl: "Causal / Transfer Idea" },
    { key: "social_appreciation_or_hype", lbl: "Thanks / Social / Other" },
  ];
  const PARENT_LBL = {
    troubleshooting_failure: "Stuck / Question",
    peer_teaching_scaffolding: "Peer Teaching",
    patch_or_edge_case_audit: "Patch Audit",
    causal_theorizing_or_transfer: "Causal / Transfer",
    replication_success: "Success Report",
  };

  function renderDyad(pKey) {
    dyadChips.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.parent === pKey)));
    const info = D.dyads.by_parent_type[pKey];
    if (!info) return;
    dyadSvg.innerHTML = "";

    const W = 540, H = 275, ml = 188, mr = 54, mt = 14, mb = 44;
    const plotW = W - ml - mr;
    const plotH = H - mt - mb;
    const xMax = 45;
    const xS = (v) => ml + (Math.min(xMax, v) / xMax) * plotW;

    // Vertical dotted gridlines (0, 15, 30, 45%)
    [0, 15, 30, 45].forEach((v) => {
      const x = xS(v);
      if (v > 0) {
        dyadSvg.appendChild(el("line", { x1: x, x2: x, y1: mt, y2: H - mb, stroke: "#c4c8c2", "stroke-dasharray": "2 3", "stroke-width": 1 }));
      }
      dyadSvg.appendChild(el("line", { x1: x, x2: x, y1: H - mb, y2: H - mb + 5, stroke: "#111111", "stroke-width": 1.2 }));
      dyadSvg.appendChild(el("text", { x, y: H - mb + 19, fill: "#111111", "font-size": 11, "font-family": SANS, "text-anchor": "middle" }, v + "%"));
    });

    // Open-L spines
    dyadSvg.appendChild(el("line", { x1: ml, y1: mt, x2: ml, y2: H - mb, stroke: "#111111", "stroke-width": 1.3 }));
    dyadSvg.appendChild(el("line", { x1: ml, y1: H - mb, x2: W - mr, y2: H - mb, stroke: "#111111", "stroke-width": 1.3 }));
    dyadSvg.appendChild(el("text", {
      x: ml + plotW / 2, y: H - 6, fill: "#111111", "font-size": 11.5, "font-weight": 600, "font-family": SANS, "text-anchor": "middle",
    }, `Share of Direct Replies to “${PARENT_LBL[pKey]}” (%)`));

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

      dyadSvg.appendChild(el("text", {
        x: ml - 10, y: cy + 4, fill: "#111111", "font-size": 11.5, "font-weight": isTop ? 700 : 400, "font-family": SANS, "text-anchor": "end",
      }, v.lbl));
      dyadSvg.appendChild(el("rect", {
        x: ml, y: cy - bh / 2, width: bw, height: bh, fill, stroke: "#111111", "stroke-width": 1,
      }));
      dyadSvg.appendChild(el("text", {
        x: ml + bw + 7, y: cy + 4, fill: "#111111", "font-size": 11, "font-weight": isTop ? 700 : 500, "font-family": SANS,
      }, v.pct.toFixed(1) + "%"));
    });

    dyadCallout.innerHTML = `Across <strong>${info.n_replies.toLocaleString()}</strong> direct replies to <strong>${PARENT_LBL[pKey]}</strong>: <strong>${info.child_corrective_fb_pct.toFixed(1)}%</strong> deliver actionable corrective feedback, and <strong>${info.child_op_reply_pct.toFixed(1)}%</strong> come from the original poster / video creator.`;
  }
  dyadChips.forEach((b) => b.addEventListener("click", () => renderDyad(b.dataset.parent)));
  renderDyad("troubleshooting_failure");

  // =========================================================================
  // 5. FIGURE 5: MONOCHROME 4-PLATFORM ABCS DOT PROFILE + 6 PLATES GALLERY
  // =========================================================================
  const PROFILE_DIMS = [
    ["worked_example_quality", 3, "Worked Example (0–3)"],
    ["just_in_time_scaffolding", 3, "JIT Scaffolding (0–3)"],
    ["procedural_complexity", 3, "Complexity (0–3)"],
    ["spatial_visual_structuring", 2, "Visual Structuring (0–2)"],
    ["extrinsic_hype_vs_mastery", 3, "Clickbait Hype (0–3)"],
    ["undoing_misconceptions", 2, "Undoing Misc. (0–2)"],
    ["contrasting_cases", 1, "Contrasting Cases (0–1)"],
    ["community_norms_epistemic", 2, "Epistemic Norms (0–2)"],
    ["causal_mechanism_depth", 3, "Causal Depth (0–3)"],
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
    const W = 500, H = 350, ml = 162, mr = 22, mt = 14, mb = 48;
    const plotW = W - ml - mr;
    const plotH = H - mt - mb;
    const xS = (pct) => ml + (pct / 100) * plotW;

    [0, 25, 50, 75, 100].forEach((v) => {
      const x = xS(v);
      if (v > 0) {
        profileSvg.appendChild(el("line", { x1: x, x2: x, y1: mt, y2: H - mb, stroke: "#d8dbd5", "stroke-dasharray": "2 3", "stroke-width": 1 }));
      }
      profileSvg.appendChild(el("line", { x1: x, x2: x, y1: H - mb, y2: H - mb + 5, stroke: "#111111", "stroke-width": 1.2 }));
      profileSvg.appendChild(el("text", { x, y: H - mb + 19, fill: "#111111", "font-size": 11, "font-family": SANS, "text-anchor": "middle" }, v + "%"));
    });
    profileSvg.appendChild(el("line", { x1: ml, y1: mt, x2: ml, y2: H - mb, stroke: "#111111", "stroke-width": 1.3 }));
    profileSvg.appendChild(el("line", { x1: ml, y1: H - mb, x2: W - mr, y2: H - mb, stroke: "#111111", "stroke-width": 1.3 }));
    profileSvg.appendChild(el("text", {
      x: ml + plotW / 2, y: H - 8, fill: "#111111", "font-size": 11.5, "font-weight": 600, "font-family": SANS, "text-anchor": "middle",
    }, "Platform Mean (% of Rubric Maximum)"));

    const rowH = plotH / PROFILE_DIMS.length;
    PROFILE_DIMS.forEach(([dim, scale, label], i) => {
      const cy = mt + rowH * (i + 0.5);
      // Subtle guide line across row
      profileSvg.appendChild(el("line", { x1: ml, x2: W - mr, y1: cy, y2: cy, stroke: "#f0f2ee", "stroke-width": 1 }));
      profileSvg.appendChild(el("text", {
        x: ml - 10, y: cy + 4, fill: "#111111", "font-size": 11, "font-family": SANS, "text-anchor": "end",
      }, label));

      const pts = [];
      ["youtube", "reddit", "tiktok", "x"].forEach((p) => {
        if (!activePlats.has(p)) return;
        const pct = Math.max(0, Math.min(100, ((D.platforms[dim][p]?.mean || 0) / scale) * 100));
        pts.push({ p, x: xS(pct), pct });
      });

      if (pts.length >= 2) {
        const xs = pts.map((o) => o.x);
        profileSvg.appendChild(el("line", {
          x1: Math.min(...xs), x2: Math.max(...xs), y1: cy, y2: cy, stroke: "#9aa0a6", "stroke-width": 1.8,
        }));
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

  // Publication Plates Gallery (All 6 newly regenerated Schwartz & Greeno monochrome figures)
  const PLATES = [
    {
      title: "Plate 1 · Four-Platform ABCs Learning Mechanics (N = 922)",
      img: "figures/fig1_platform_abcs.png",
      pdf: "figures/fig1_platform_abcs.pdf",
      cap: '<strong class="cap-lead">Plate 1.</strong> <em>Platform media affordances shape nine informal-learning mechanics.</em> Grouped monochrome bars with upper +1 SEM error bars showing mean scores normalized to 0–100% of each rubric’s scale maximum across YouTube (n = 431), TikTok (n = 243), Reddit (n = 196), and X/Twitter (n = 52). All nine cross-platform Kruskal–Wallis tests are significant (p < 0.001).',
    },
    {
      title: "Plate 2 · Efficiency vs. Innovation Gap (N = 922)",
      img: "figures/fig2_efficiency_vs_innovation.png",
      pdf: "figures/fig2_efficiency_vs_innovation.pdf",
      cap: '<strong class="cap-lead">Plate 2.</strong> <em>High procedural complexity coincides with near-zero causal explanation.</em> Scatterplot of Procedural Complexity (0–3) versus Causal Mechanism Depth (0–3) across 922 in-study artifacts. Of 529 high-complexity tutorials (≥1.5), 94.0% score below 1.0 on causal depth and 0.0% reach ≥2.0, while technical benchmark items (n = 110) more than double causal depth (p = 3.9 × 10⁻⁸).',
    },
    {
      title: "Plate 3 · Community Learner Discourse by Platform & Domain (N = 15,956)",
      img: "figures/fig3_learner_discourse.png",
      pdf: "figures/fig3_learner_discourse.pdf",
      cap: '<strong class="cap-lead">Plate 3.</strong> <em>Unregisterable-vehicle glitches spark the highest causal theorizing and transfer ideation.</em> Share of coded community comments (%) categorized by dominant learner move across platforms (Panel A) and glitch domains (Panel B). Units are percentage of coded comments within each stratum.',
    },
    {
      title: "Plate 4 · Artifact Pedagogy Predicting Community Responses",
      img: "figures/fig4_pedagogy_to_outcomes.png",
      pdf: "figures/fig4_pedagogy_to_outcomes.pdf",
      cap: '<strong class="cap-lead">Plate 4.</strong> <em>How artifact instruction correlates with downstream learner discourse.</em> Spearman rank correlations (ρ, −1 to +1) linking artifact ABCs rubric scores to artifact-level comment shares across 618 artifacts with coded discourse. Extrinsic clickbait hype strongly predicts Claim Debunking (ρ = +0.36***), while Contrasting Cases and Undoing Misconceptions align with lower stuck/troubleshooting rates.',
    },
    {
      title: "Plate 5 · Post-Patch Temporal Decay on YouTube (145 Matched Videos)",
      img: "figures/fig5_top_vs_newest_patch_decay.png",
      pdf: "figures/fig5_top_vs_newest_patch_decay.pdf",
      cap: '<strong class="cap-lead">Plate 5.</strong> <em>Patch 1.003.001 triggers simultaneous recipe failure and peer-support attrition.</em> Paired comparison of Top/early comments (hatched, n = 4,402) versus Newest/post-patch comments (solid black, n = 1,582) on the same 145 YouTube videos, in percentage of depth-0 comments (%). Patch audits jump +12.3 pp (p < 10⁻²⁸) while peer teaching falls −7.9 pp (p < 10⁻¹²).',
    },
    {
      title: "Plate 6 · Reply-Depth Symmetry & 3,427 Peer-Tutoring Dyads",
      img: "figures/fig6_depth_symmetry_and_dyads.png",
      pdf: "figures/fig6_depth_symmetry_and_dyads.pdf",
      cap: '<strong class="cap-lead">Plate 6.</strong> <em>Nested reply threads reveal hidden peer tutoring and structured parent → reply transitions.</em> Panel A compares Depth-0 versus Depth≥1 peer-teaching rates (%) across TikTok, YouTube, and Reddit; Panel B shows conditional reply transition probabilities (%) across 3,427 linked parent → child dyads.',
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
  // 6. RELIABILITY BARS (HUMAN-READABLE LABELS), PATCH LOG & COPY BIBTEX
  // =========================================================================
  const REL_LABELS = {
    // Artifacts
    just_in_time_scaffolding: "JIT Scaffolding (0–3)",
    glitch_domain: "Glitch Domain (5-class)",
    extrinsic_hype_vs_mastery: "Clickbait / Hype Framing (0–3)",
    spatial_visual_structuring: "Visual Structuring (0–2)",
    worked_example_quality: "Worked Example Quality (0–3)",
    adaptive_transfer_prompt: "Adaptive Transfer Prompt (0–2)",
    self_efficacy_framing: "Self-Efficacy Framing (0–2)",
    procedural_complexity: "Procedural Complexity (0–3)",
    undoing_misconceptions: "Undoing Misconceptions (0–2)",
    analogy_or_prior_knowledge: "Analogy / Prior Knowledge (0–2)",
    artifact_role: "Artifact Role (categorical)",
    causal_mechanism_depth: "Causal Mechanism Depth (0–3)",
    contrasting_cases: "Contrasting Cases (0–1)",
    community_norms_epistemic: "Epistemic Norms (0–2)",
    // Comments
    reports_empirical_test: "Reports Empirical Test (0–1)",
    mentions_patch_or_version: "Mentions Patch / Version (0–1)",
    challenges_or_debunks_claim: "Challenges / Debunks Claim (0–1)",
    shows_transfer_or_innovation: "Transfer / Innovation Variant (0–1)",
    collaborative_norm_signal: "Collaborative Norm Signal (0–1)",
    self_efficacy_valence: "Self-Efficacy Valence (4-class)",
    learner_response_type: "Learner Response Type (7-class)",
    provides_corrective_feedback: "Corrective Feedback (0–2)",
    shows_self_explanation_or_mechanism: "Causal / Self-Explanation (0–1)",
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
      const lbl = REL_LABELS[k] || k;
      return `
        <div class="rel-row">
          <span class="rel-name" title="${k}">${lbl}</span>
          <div class="rel-track">
            <div class="rel-fill ${cls}" style="width:${Math.max(3, Math.min(100, v * 100))}%"></div>
            <span class="rel-tick" style="left:67%" title="Acceptable threshold (α = 0.67)"></span>
            <span class="rel-tick strong" style="left:80%" title="Strong threshold (α = 0.80)"></span>
          </div>
          <span class="rel-val">${v.toFixed(3)}</span>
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
        setTimeout(() => { copyBtn.textContent = "Copy BibTeX"; }, 1800);
      });
    });
  }
})();
