(() => {
  const D = window.GTA6_DATA;
  if (!D) return;

  // --- 1. HERO DUAL-STREAM BUBBLE CHART (Top vs. Newest Post-Patch Decay) ---
  const METRICS = {
    patch_or_edge_case_audit: {
      source: "response_types",
      ex: "Illustrative: “Patched in 1.003.001 on PS5 — trailer police truck won't let me enter Pay 'n' Spray anymore.”",
      warnOnUp: true,
    },
    challenges_or_debunks_claim: {
      source: "binary_metrics",
      ex: "Illustrative: “Doesn't work anymore after yesterday's update, or you forgot to mention Randy's Keyless Cloner.”",
      warnOnUp: true,
    },
    peer_teaching_scaffolding: {
      source: "response_types",
      ex: "Illustrative: “You have to park half on the garage line before switching to Lucia, otherwise it despawns.”",
      warnOnUp: false,
    },
    frustrated_stuck: {
      source: "efficacy",
      ex: "Illustrative: “Tried 8 times in Port Gellhorn and lost the unmarked truck when I reloaded. Giving up.”",
      warnOnUp: true,
    },
    mastery_confident: {
      source: "efficacy",
      ex: "Illustrative: “Got the Sheriff Bravado registered on my second try! Saved in my safehouse.”",
      warnOnUp: false,
    },
    reports_empirical_test: {
      source: "binary_metrics",
      ex: "Illustrative: “Tested on Xbox Series X v1.0.3.1 — still lets you keep the street-race car if you unhook first.”",
      warnOnUp: false,
    },
  };

  const grids = document.querySelectorAll("#explore .grid");
  grids.forEach((g) => {
    for (let i = 0; i < 100; i++) g.appendChild(document.createElement("i"));
  });

  const sel = document.getElementById("reaction");
  const exEl = document.getElementById("example");
  const groups = document.querySelectorAll("#explore .group");
  const deltaEl = document.getElementById("delta-pill");
  const allEl = document.getElementById("all-platforms");

  function formatP(p) {
    if (p < 1e-10) return "p < 10⁻¹⁰";
    if (p < 0.001) return "p < 0.001";
    if (p < 0.01) return "p < 0.01";
    if (p < 0.05) return "p < 0.05";
    return "p = " + p.toFixed(2);
  }

  function renderHero(key) {
    const meta = METRICS[key];
    const row = D.top_vs_newest[meta.source][key];
    const topPct = row.top_pct;
    const newPct = row.newest_pct;
    const diff = row.diff_pp;

    exEl.textContent = meta.ex;
    const vals = [
      { pct: topPct, n: D.top_vs_newest.n_top_comments, lbl: "top comments" },
      { pct: newPct, n: D.top_vs_newest.n_newest_comments, lbl: "newest comments" },
    ];
    groups.forEach((grp, idx) => {
      const v = vals[idx];
      const count = Math.round(v.pct);
      grp.querySelector(".rate").textContent = v.pct.toFixed(1) + "%";
      grp.querySelector(".base").textContent = `${v.n.toLocaleString()} ${v.lbl}`;
      grp.querySelectorAll(".grid i").forEach((b, i) => b.classList.toggle("on", i < count));
    });

    const sign = diff > 0 ? "+" : "";
    deltaEl.textContent = `${sign}${diff.toFixed(1)} percentage points after patches (${formatP(row.p)})`;
    deltaEl.className = "delta-pill" + ((diff > 0 && meta.warnOnUp) || (diff < 0 && !meta.warnOnUp) ? " warn" : "");

    // Expandable platform comparison for response_types
    const platNames = { reddit: "Reddit", youtube: "YouTube", tiktok: "TikTok", x: "X / Twitter" };
    const platOrder = ["reddit", "youtube", "tiktok", "x"];
    let html = "";
    if (meta.source === "response_types") {
      platOrder.forEach((p, idx) => {
        const dist = D.comments_by_platform[p];
        if (!dist) return;
        const pct = (dist[key] || 0) * 100;
        const n = D.counts.comments_by_platform[p] || 0;
        html += `<div class="row ${idx === 0 ? "accent" : ""}"><b>${platNames[p]}</b><span>${pct.toFixed(1)}%</span><div class="track"><div style="width:${Math.min(100, pct * 2.5)}%"></div></div><small>${n.toLocaleString()} coded comments</small></div>`;
      });
    } else {
      const dl = D.depth_lift;
      ["reddit", "youtube", "tiktok"].forEach((p) => {
        const x = dl[p];
        html += `<div class="row accent"><b>${platNames[p]} — Depth 0 → Nested Reply</b><span>${x.peer_teaching_d0_pct.toFixed(1)}% → ${x.peer_teaching_d1_pct.toFixed(1)}% peer teaching</span><div class="track"><div style="width:${Math.min(100, x.peer_teaching_d1_pct * 3)}%"></div></div><small>OP replies inside nested threads: ${x.op_reply_d1_pct.toFixed(1)}%</small></div>`;
      });
    }
    allEl.innerHTML = html;
  }

  sel.addEventListener("change", () => renderHero(sel.value));
  renderHero(sel.value);

  // --- 2. PATCH COMPLEXITY RATCHET & DOMAIN EXPLORER ---
  const RATCHET_MODES = {
    eras: {
      title: "Across Rockstar Patch Eras (Nov 19 – Dec 10, 2026)",
      note: "As Rockstar patched simple exploits in Title Updates 1.003.000 (Nov 30) and 1.003.001 (Dec 8), surviving workarounds climbed monotonically in procedural complexity (1.43 → 1.98) while causal explanation fell (0.46 → 0.30).",
      rows: [
        { lbl: "Launch Era · v1.002 (Nov 19–29)", sub: `n=${D.patch_eras.launch_1_002.n} · ${D.patch_eras.launch_1_002.pct_mentions_patch_kw}% mention patches`, comp: D.patch_eras.launch_1_002.mean_procedural_complexity, causal: D.patch_eras.launch_1_002.mean_causal_depth },
        { lbl: "Title Update 1.003.000 (Nov 30–Dec 7)", sub: `n=${D.patch_eras.patch_1_003_000.n} · ${D.patch_eras.patch_1_003_000.pct_mentions_patch_kw}% mention patches`, comp: D.patch_eras.patch_1_003_000.mean_procedural_complexity, causal: D.patch_eras.patch_1_003_000.mean_causal_depth },
        { lbl: "Title Update 1.003.001 (Dec 8–10)", sub: `n=${D.patch_eras.patch_1_003_001.n} · ${D.patch_eras.patch_1_003_001.pct_mentions_patch_kw}% mention patches`, comp: D.patch_eras.patch_1_003_001.mean_procedural_complexity, causal: D.patch_eras.patch_1_003_001.mean_causal_depth },
      ],
    },
    domains: {
      title: "Across Five GTA 6 Task & Glitch Domains",
      note: "Unregisterable-vehicle glitches (police cars, Rhino tanks, monster trucks, locked race cars) and money duplication demand >2.0/3 procedural complexity, yet average just 0.34/3 on causal mechanism depth.",
      rows: [
        { lbl: "Unregisterable Vehicles (police cars, tanks, locked race cars)", sub: `n=${D.domains.unregisterable_vehicles.n} artifacts · Worked Example ${D.domains.unregisterable_vehicles.worked_example_quality.toFixed(2)}/3`, comp: D.domains.unregisterable_vehicles.procedural_complexity, causal: D.domains.unregisterable_vehicles.causal_mechanism_depth },
        { lbl: "Money & Bag Duplication", sub: `n=${D.domains.money_duplication.n} artifacts · Extrinsic Hype ${D.domains.money_duplication.extrinsic_hype_vs_mastery.toFixed(2)}/3`, comp: D.domains.money_duplication.procedural_complexity, causal: D.domains.money_duplication.causal_mechanism_depth },
        { lbl: "God Mode, Wall Breaches & OOB", sub: `n=${D.domains.combat_movement_oob.n} artifacts · Worked Example ${D.domains.combat_movement_oob.worked_example_quality.toFixed(2)}/3`, comp: D.domains.combat_movement_oob.procedural_complexity, causal: D.domains.combat_movement_oob.causal_mechanism_depth },
        { lbl: "Vehicle Registration Mechanics (Pay 'n' Spray, Keyless Cloner)", sub: `n=${D.domains.vehicle_registration_mechanics.n} artifacts · Undoing Misconceptions ${D.domains.vehicle_registration_mechanics.undoing_misconceptions.toFixed(2)}/2`, comp: D.domains.vehicle_registration_mechanics.procedural_complexity, causal: D.domains.vehicle_registration_mechanics.causal_mechanism_depth },
        { lbl: "Other Mechanics & Technical Breakdowns", sub: `n=${D.domains.other_game_mechanic.n} artifacts · includes speedrun & engine explainers`, comp: D.domains.other_game_mechanic.procedural_complexity, causal: D.domains.other_game_mechanic.causal_mechanism_depth },
      ],
    },
    benchmark: {
      title: "Technical Benchmark Stress Test & r/gtaglitches Community",
      note: "Explicitly sampling speedrun/engine explainers (n=110) more than doubles causal mechanism depth (0.73 vs. 0.34, p < 10⁻⁷), proving deep explainers exist—yet remain almost totally absent from high-complexity glitch tutorials (94.0% < 1.0/3).",
      rows: [
        { lbl: "Technical / Speedrun Benchmark Stratum", sub: `n=${D.efficiency_gap.technical_benchmark_stress_test.n_technical_benchmark} · ${D.efficiency_gap.technical_benchmark_stress_test.pct_technical_ge2_causal}% reach ≥2.0 deep causal`, comp: 1.45, causal: D.efficiency_gap.technical_benchmark_stress_test.technical_mean_causal_depth },
        { lbl: "Mainstream Glitch & How-To Corpus", sub: `n=${D.counts.artifacts_in_study - D.efficiency_gap.technical_benchmark_stress_test.n_technical_benchmark} · 0.0% of high-complexity tutorials reach ≥2.0`, comp: 1.72, causal: D.efficiency_gap.technical_benchmark_stress_test.mainstream_mean_causal_depth },
        { lbl: "r/gtaglitches Community of Practice", sub: `n=${D.gtaglitches.n_gtaglitches} · Worked Example ${D.gtaglitches.dimensions.worked_example_quality.gtaglitches_mean.toFixed(2)}/3 · Epistemic Norms ${D.gtaglitches.dimensions.community_norms_epistemic.gtaglitches_mean.toFixed(2)}/2`, comp: D.gtaglitches.dimensions.procedural_complexity.gtaglitches_mean, causal: D.gtaglitches.dimensions.causal_mechanism_depth.gtaglitches_mean },
      ],
    },
  };

  const ratchetBtns = document.querySelectorAll("#ratchet .picker button");
  const ratchetBox = document.getElementById("ratchet-bars");
  const ratchetTitle = document.getElementById("ratchet-title");
  const ratchetNote = document.getElementById("ratchet-note");

  function renderRatchet(mode) {
    ratchetBtns.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.mode === mode)));
    const cfg = RATCHET_MODES[mode];
    ratchetTitle.textContent = cfg.title;
    ratchetNote.textContent = cfg.note;
    ratchetBox.innerHTML = cfg.rows
      .map(
        (r) => `
      <div class="row purple">
        <b>${r.lbl}</b>
        <span>Complexity ${r.comp.toFixed(2)} · Causal ${r.causal.toFixed(2)} <small style="display:inline">(0–3)</small></span>
        <div class="track"><div style="width:${(r.comp / 3) * 100}%;background:#4c72b0"></div></div>
        <div class="track" style="margin-top:3px"><div style="width:${(r.causal / 3) * 100}%;background:#c44e52"></div></div>
        <small>${r.sub}</small>
      </div>`
      )
      .join("");
  }
  ratchetBtns.forEach((b) => b.addEventListener("click", () => renderRatchet(b.dataset.mode)));
  renderRatchet("eras");

  // --- 3. MULTI-TURN PEER-TUTORING DYADS (3,427 Edges) ---
  const DYAD_LABELS = {
    peer_teaching_scaffolding: { lbl: "Peer Teaching / Scaffolding", cls: "accent" },
    troubleshooting_failure: { lbl: "Troubleshooting / Follow-up Question", cls: "warn" },
    patch_or_edge_case_audit: { lbl: "Patch / Edge-Case Audit", cls: "crimson" },
    replication_success: { lbl: "Replication Success Confirmation", cls: "accent" },
    causal_theorizing_or_transfer: { lbl: "Causal Explanation / Transfer Idea", cls: "purple" },
    social_appreciation_or_hype: { lbl: "Thanks / Social Appreciation", cls: "" },
  };
  const dyadBtns = document.querySelectorAll("#dyads .picker button");
  const dyadBars = document.getElementById("dyad-bars");
  const dyadSummary = document.getElementById("dyad-summary");

  function renderDyad(parentType) {
    dyadBtns.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.parent === parentType)));
    const info = D.dyads.by_parent_type[parentType];
    if (!info) return;
    dyadSummary.innerHTML = `Across <strong>${info.n_replies.toLocaleString()} direct replies</strong> to this move (Reddit, YouTube & TikTok combined): <strong>${info.child_corrective_fb_pct.toFixed(1)}%</strong> deliver actionable corrective feedback, and <strong>${info.child_op_reply_pct.toFixed(1)}%</strong> come directly from the original poster or creator.`;
    const order = [
      "peer_teaching_scaffolding",
      "troubleshooting_failure",
      "patch_or_edge_case_audit",
      "replication_success",
      "causal_theorizing_or_transfer",
      "social_appreciation_or_hype",
    ];
    dyadBars.innerHTML = order
      .map((k) => {
        const pct = (info.child_dist[k] || 0) * 100;
        const m = DYAD_LABELS[k];
        return `<div class="row ${m.cls}"><b>${m.lbl}</b><span>${pct.toFixed(1)}%</span><div class="track"><div style="width:${Math.min(100, pct * 2.2)}%"></div></div></div>`;
      })
      .join("");
  }
  dyadBtns.forEach((b) => b.addEventListener("click", () => renderDyad(b.dataset.parent)));
  renderDyad("troubleshooting_failure");

  // --- 4. PUBLICATION FIGURES GALLERY ---
  const FIGS = [
    {
      id: "fig1",
      title: "Cross-Platform ABCs Learning Mechanics (4 Platforms, N = 922)",
      img: "figures/fig1_platform_abcs.png",
      pdf: "figures/fig1_platform_abcs.pdf",
      cap: "Normalized means (± SEM) across nine core learning mechanics from Schwartz, Tsang, & Blair (2016). All cross-platform Kruskal–Wallis tests are significant (p < 0.001): YouTube leads in worked examples, JIT scaffolding, and contrasting cases; TikTok combines peak procedural complexity with peak clickbait hype; Reddit maintains the lowest hype.",
    },
    {
      id: "fig2",
      title: "The Efficiency vs. Innovation Gap (ABCs Ch. K & W)",
      img: "figures/fig2_efficiency_vs_innovation.png",
      pdf: "figures/fig2_efficiency_vs_innovation.pdf",
      cap: "Procedural complexity vs. causal mechanism depth across all 922 in-study artifacts. Although 57.4% tackle high-complexity multi-step exploits (≥1.5/3), 94.0% of those score below 1.0/3 on causal explanation—leaving learners with brittle blind recipes.",
    },
    {
      id: "fig5",
      title: "Temporal Post-Patch Decay on YouTube (145 Matched Dual-Stream Videos)",
      img: "figures/fig5_top_vs_newest_patch_decay.png",
      pdf: "figures/fig5_top_vs_newest_patch_decay.pdf",
      cap: "Top (early/upvoted, n=4,402) vs. Newest (later/post-patch, n=1,582) top-level comments on the same 145 YouTube tutorials. After Rockstar's patches, patch auditing nearly doubles (13.7% → 25.9%, p < 10⁻²⁸) and frustration climbs while peer teaching drops (19.0% → 11.1%).",
    },
    {
      id: "fig6",
      title: "Reply-Depth Symmetry & Multi-Turn Peer-Tutoring Dyads (3,427 Edges)",
      img: "figures/fig6_depth_symmetry_and_dyads.png",
      pdf: "figures/fig6_depth_symmetry_and_dyads.pdf",
      cap: "Panel A compares depth-0 vs. nested replies across Reddit, YouTube, and TikTok, uncovering a 2.5× peer-teaching surge inside nested TikTok replies (6.2% → 15.4%, p < 10⁻²⁰). Panel B maps direct reply moves across 3,427 linked parent → child dyads.",
    },
    {
      id: "fig3",
      title: "Community Learner Discourse by Platform & Glitch Domain (N = 15,956)",
      img: "figures/fig3_learner_discourse.png",
      pdf: "figures/fig3_learner_discourse.pdf",
      cap: "Share of seven community learning moves across YouTube, TikTok, Reddit, and X/Twitter (Panel A) and across five GTA 6 task domains (Panel B). Unregisterable-vehicle glitches spark the highest causal theorizing and transfer ideation.",
    },
    {
      id: "fig4",
      title: "Artifact Pedagogy Predicting Community Learner Responses",
      img: "figures/fig4_pedagogy_to_outcomes.png",
      pdf: "figures/fig4_pedagogy_to_outcomes.pdf",
      cap: "Artifact-level Spearman correlations across tutorials with ≥5 coded comments. Contrasting Cases and Undoing Misconceptions reduce learner troubleshooting/stuck rates while increasing peer teaching; Extrinsic Clickbait Hype triggers strong Claim Debunking (ρ = +0.36***).",
    },
  ];
  const figBtns = document.querySelectorAll("#figures .picker button");
  const figImg = document.getElementById("fig-img");
  const figTitle = document.getElementById("fig-title");
  const figCap = document.getElementById("fig-cap");
  const figPdf = document.getElementById("fig-pdf");

  function renderFig(idx) {
    const f = FIGS[idx];
    figBtns.forEach((b, i) => b.setAttribute("aria-pressed", String(i === idx)));
    figImg.src = f.img;
    figImg.alt = f.title;
    figTitle.textContent = f.title;
    figCap.textContent = f.cap;
    figPdf.href = f.pdf;
  }
  figBtns.forEach((b, i) => b.addEventListener("click", () => renderFig(i)));
  renderFig(0);
})();
