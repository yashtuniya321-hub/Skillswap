(function () {
  const REDUCED_MOTION = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function resolveTheme(offer) {
    const text = `${offer.title || ""} ${offer.description || ""}`.toLowerCase();
    if (text.includes("python")) return "python";
    if (text.includes("figma") || text.includes("ui/ux") || text.includes("wireframe")) return "figma";
    if (text.includes("speak") || text.includes("confidence") || text.includes("communication") || text.includes("pitch"))
      return "communication";
    if (text.includes("java") && !text.includes("javascript")) return "java";
    if (text.includes("sql") || text.includes("database")) return "sql";
    if (text.includes("react")) return "react";
    if (text.includes("typography") || text.includes("graphic") || text.includes("layout")) return "typography";
    if (text.includes("interview") || text.includes("system")) return "interview";
    if (text.includes("git")) return "git";
    if (text.includes("prompt") || text.includes("ai") || text.includes("neural") || text.includes("intelligence"))
      return "ai";
    if (text.includes("writing") || text.includes("thesis") || text.includes("academic")) return "writing";
    if (text.includes("algebra") || text.includes("math") || text.includes("calculus")) return "math";
    if (text.includes("css") || text.includes("html") || text.includes("web") || text.includes("grid") || text.includes("javascript"))
      return "web";
    if (text.includes("photo") || text.includes("camera") || text.includes("lens")) return "photography";
    if (text.includes("excel") || text.includes("spreadsheet")) return "excel";
    if (text.includes("data") || text.includes("analytics") || text.includes("pandas")) return "data";

    switch (offer.category) {
      case "Coding":
        return "python";
      case "Design":
        return "figma";
      case "Communication":
        return "communication";
      case "Data & AI":
        return "data";
      default:
        return "math";
    }
  }

  const SCENES = {
    /* Ref 1: Dark isometric circuit board + glowing Python core + angled glassmorphic code & neural windows */
    python: `
      <div class="thumb-bg thumb-bg--obsidian">
        <div class="iso-circuit-floor"></div>
      </div>
      <div class="thumb-mid">
        <div class="iso-panel iso-panel--left anim-float-gentle">
          <div class="iso-win-bar"><span></span><span></span><span></span></div>
          <div class="iso-code-line anim-type-line1"><i style="color:#C084FC">def</i> <i style="color:#60A5FA">train</i>():</div>
          <div class="iso-code-line anim-type-line2"><i style="color:#34D399">return</i> <i style="color:#FBBF24">"Ready"</i></div>
        </div>
        <div class="iso-panel iso-panel--right anim-float-gentle-alt">
          <div class="iso-win-bar"><span></span><span></span><span></span></div>
          <div class="iso-terminal-text anim-terminal-out">&gt; py studio.py<br/><span style="color:#34D399">✓ 100% pass</span></div>
        </div>
        <svg class="iso-traces" viewBox="0 0 360 180" aria-hidden="true">
          <path class="anim-data-flow" d="M90 112 L150 94 L180 94" stroke="#38BDF8" stroke-width="1.6" fill="none" stroke-dasharray="4 4"/>
          <path class="anim-data-flow" d="M270 112 L210 94 L180 94" stroke="#FBBF24" stroke-width="1.6" fill="none" stroke-dasharray="4 4"/>
        </svg>
      </div>
      <div class="thumb-fg">
        <div class="core-emblem core-emblem--python anim-float-gentle">
          <svg width="42" height="42" viewBox="0 0 68 68" aria-hidden="true">
            <path d="M34 14c-10 0-9.4 4.3-9.4 4.3v4.5h9.6v1.4H20.8S14 23.4 14 33.4s5.9 9.7 5.9 9.7h3.5v-4.7s-.2-5.9 5.8-5.9h9.5s5.6.1 5.6-5.4v-9.1s.8-4-10.3-4zm-5.2 2.4c1 0 1.8.8 1.8 1.8s-.8 1.8-1.8 1.8-1.8-.8-1.8-1.8.8-1.8 1.8-1.8z" fill="#38BDF8"/>
            <path d="M34.2 54c10 0 9.4-4.3 9.4-4.3v-4.5H34v-1.4h13.4s6.8.8 6.8-9.2-5.9-9.7-5.9-9.7h-3.5v4.7s.2 5.9-5.8 5.9h-9.5s-5.6-.1-5.6 5.4v9.1s-.8 4 10.3 4zm5.2-2.4c-1 0-1.8-.8-1.8-1.8s.8-1.8 1.8-1.8 1.8.8 1.8 1.8-.8 1.8-1.8 1.8z" fill="#FACC15"/>
          </svg>
        </div>
      </div>`,

    /* Ref 4: Deep royal violet gradient + tilted glassmorphic phone + floating layered UI cards + 3D spheres */
    figma: `
      <div class="thumb-bg thumb-bg--violet">
        <div class="orb-3d orb-3d--sphere anim-float-gentle"></div>
        <div class="orb-3d orb-3d--prism anim-float-gentle-alt"></div>
      </div>
      <div class="thumb-mid">
        <div class="phone-tilt">
          <div class="phone-screen-header"></div>
          <div class="phone-card-wire anim-build-1"></div>
          <div class="phone-card-wire anim-build-2" style="width:70%;"></div>
        </div>
      </div>
      <div class="thumb-fg">
        <div class="ui-pop-card ui-pop-card--top anim-float-gentle">
          <span class="ui-dot" style="background:#F24E1E"></span>
          <span class="ui-dot" style="background:#A259FF"></span>
          <span class="ui-dot" style="background:#0ACF83"></span>
          <span style="font-size:9px;font-weight:700;color:#1E1B4B;">Figma UI</span>
        </div>
        <div class="ui-pop-card ui-pop-card--bottom anim-float-gentle-alt">
          <div style="width:18px;height:18px;border-radius:6px;background:linear-gradient(135deg,#6366F1,#EC4899);"></div>
          <div>
            <div style="width:46px;height:5px;border-radius:3px;background:#1E1B4B;margin-bottom:3px;"></div>
            <div style="width:30px;height:4px;border-radius:2px;background:#94A3B8;"></div>
          </div>
        </div>
      </div>`,

    /* Ref 2: Soft pearl-lavender studio + isometric angled browser frame + assembling UI cards & 3D cubes */
    web: `
      <div class="thumb-bg thumb-bg--pearl">
        <div class="cube-3d cube-3d--a anim-float-gentle"></div>
        <div class="cube-3d cube-3d--b anim-float-gentle-alt"></div>
      </div>
      <div class="thumb-mid">
        <div class="iso-browser">
          <div class="iso-browser-bar"><span>HTML</span><span>CSS</span><span>JS</span></div>
          <div class="iso-browser-grid">
            <div class="iso-b-hero anim-build-1"></div>
            <div class="iso-b-col anim-build-2"></div>
            <div class="iso-b-col anim-build-3" style="background:#6366F1;"></div>
          </div>
        </div>
      </div>
      <div class="thumb-fg">
        <div class="ui-pop-card ui-pop-card--web anim-float-gentle">
          <span style="font-size:9px;font-weight:800;color:#2563EB;">&lt;Grid /&gt;</span>
        </div>
      </div>`,

    /* Ref 3: Crisp white-ice studio + isometric 3D analytics dashboard + growing 3D bars + donut ring */
    data: `
      <div class="thumb-bg thumb-bg--ice"></div>
      <div class="thumb-mid">
        <div class="iso-dash">
          <div class="iso-dash-bars">
            <span class="anim-bar-1" style="height:42%;background:linear-gradient(180deg,#60A5FA,#2563EB);"></span>
            <span class="anim-bar-2" style="height:66%;background:linear-gradient(180deg,#38BDF8,#0284C7);"></span>
            <span class="anim-bar-3" style="height:88%;background:linear-gradient(180deg,#818CF8,#4F46E5);"></span>
            <span class="anim-bar-4" style="height:58%;background:linear-gradient(180deg,#34D399,#059669);"></span>
            <span class="anim-bar-5" style="height:78%;background:linear-gradient(180deg,#38BDF8,#2563EB);"></span>
          </div>
        </div>
      </div>
      <div class="thumb-fg">
        <div class="donut-card anim-float-gentle">
          <svg width="44" height="44" viewBox="0 0 44 44" aria-hidden="true">
            <circle cx="22" cy="22" r="16" fill="none" stroke="#E2E8F0" stroke-width="5"/>
            <circle class="anim-line-draw" cx="22" cy="22" r="16" fill="none" stroke="#2563EB" stroke-width="5" stroke-dasharray="76 100" stroke-linecap="round"/>
          </svg>
          <span style="font-size:9px;font-weight:800;color:#0F172A;">96%</span>
        </div>
      </div>`,

    /* Ref 1 variant: Java Programming Engine */
    java: `
      <div class="thumb-bg thumb-bg--obsidian-blue">
        <div class="iso-circuit-floor"></div>
      </div>
      <div class="thumb-mid">
        <div class="iso-panel iso-panel--left anim-float-gentle">
          <div class="iso-win-bar"><span></span><span></span><span></span></div>
          <div class="iso-code-line"><i style="color:#F97316">class</i> <i style="color:#FACC15">Engine</i></div>
          <div class="iso-code-line anim-type-line2"><i style="color:#38BDF8">void</i> run() {}</div>
        </div>
        <div class="iso-panel iso-panel--right anim-float-gentle-alt">
          <div class="iso-win-bar"><span></span><span></span><span></span></div>
          <div class="iso-terminal-text" style="color:#93C5FD;">Compiled<br/><span style="color:#34D399">JVM Ready</span></div>
        </div>
      </div>
      <div class="thumb-fg">
        <div class="core-emblem core-emblem--java anim-float-gentle">
          <svg width="38" height="38" viewBox="0 0 48 48" aria-hidden="true">
            <path d="M12 24h20v8a8 8 0 0 1-8 8h-4a8 8 0 0 1-8-8v-8z" fill="#F97316"/>
            <path d="M32 26h4a3 3 0 0 1 0 6h-4" fill="none" stroke="#F97316" stroke-width="2.5"/>
            <path class="anim-steam" d="M19 18c-2-4 3-6 1-11" fill="none" stroke="#93C5FD" stroke-width="2.2" stroke-linecap="round"/>
            <path class="anim-steam2" d="M26 18c-2-4 3-6 1-11" fill="none" stroke="#93C5FD" stroke-width="2.2" stroke-linecap="round"/>
          </svg>
        </div>
      </div>`,

    /* Ref 3 variant: SQL Interactive Database */
    sql: `
      <div class="thumb-bg thumb-bg--ice-emerald"></div>
      <div class="thumb-mid">
        <div class="iso-dash" style="border-color:#A7F3D0;">
          <div style="font-family:monospace;font-size:8.5px;color:#059669;font-weight:700;margin-bottom:6px;">SELECT * FROM skills;</div>
          <div class="sql-row anim-sql-row1"><span>01</span><span>Python</span><span style="color:#059669;">INDEX</span></div>
          <div class="sql-row anim-sql-row2"><span>02</span><span>SQL</span><span style="color:#2563EB;">JOIN</span></div>
          <div class="sql-row anim-sql-row3"><span>03</span><span>Data</span><span style="color:#7C3AED;">SYNC</span></div>
        </div>
      </div>
      <div class="thumb-fg">
        <div class="donut-card anim-float-gentle" style="padding:8px 10px;">
          <svg width="32" height="32" viewBox="0 0 40 40" aria-hidden="true">
            <ellipse cx="20" cy="10" rx="14" ry="5" fill="#10B981"/>
            <path d="M6 10v10c0 2.8 6.3 5 14 5s14-2.2 14-5V10" fill="#059669"/>
            <path d="M6 20v10c0 2.8 6.3 5 14 5s14-2.2 14-5V20" fill="#047857"/>
          </svg>
        </div>
      </div>`,

    /* Ref 1 variant: AI Neural Network */
    ai: `
      <div class="thumb-bg thumb-bg--obsidian-purple">
        <div class="iso-circuit-floor"></div>
      </div>
      <div class="thumb-mid">
        <svg viewBox="0 0 360 180" style="width:100%;height:100%;" aria-hidden="true">
          <g stroke="#A78BFA" stroke-width="1.5" opacity="0.6">
            <line x1="76" y1="54" x2="176" y2="42"/><line x1="76" y1="54" x2="176" y2="90"/><line x1="76" y1="54" x2="176" y2="138"/>
            <line x1="76" y1="126" x2="176" y2="42"/><line x1="76" y1="126" x2="176" y2="90"/><line x1="76" y1="126" x2="176" y2="138"/>
            <line x1="176" y1="42" x2="274" y2="90"/><line x1="176" y1="90" x2="274" y2="90"/><line x1="176" y1="138" x2="274" y2="90"/>
          </g>
          <circle class="anim-pulse-node" cx="76" cy="54" r="9" fill="#38BDF8"/>
          <circle class="anim-pulse-node2" cx="76" cy="126" r="9" fill="#38BDF8"/>
          <circle class="anim-pulse-node2" cx="176" cy="42" r="9" fill="#C084FC"/>
          <circle class="anim-pulse-node" cx="176" cy="90" r="10" fill="#C084FC"/>
          <circle class="anim-pulse-node2" cx="176" cy="138" r="9" fill="#C084FC"/>
          <circle class="anim-pulse-node" cx="274" cy="90" r="14" fill="#FBBF24"/>
        </svg>
      </div>
      <div class="thumb-fg">
        <div class="ui-pop-card ui-pop-card--bottom anim-float-gentle" style="right:16px;bottom:14px;">
          <span style="font-size:9px;font-weight:800;color:#7C3AED;">AI · 98.4%</span>
        </div>
      </div>`,

    /* Ref 4 variant: Typography & Graphic Design */
    typography: `
      <div class="thumb-bg thumb-bg--pearl">
        <div class="cube-3d cube-3d--a anim-float-gentle" style="background:#F59E0B;"></div>
      </div>
      <div class="thumb-mid">
        <div class="iso-browser" style="background:#FFFFFF;padding:14px;">
          <div style="font-family:Georgia,serif;font-size:38px;font-weight:800;color:#0F172A;line-height:1;">Aa</div>
          <div style="font-size:8.5px;font-weight:700;color:#64748B;margin-top:6px;">TYPOGRAPHY &amp; GRID</div>
        </div>
      </div>
      <div class="thumb-fg">
        <div class="ui-pop-card ui-pop-card--top anim-float-gentle-alt" style="right:18px;top:24px;">
          <span class="ui-dot" style="background:#0F172A"></span>
          <span class="ui-dot" style="background:#2563EB"></span>
          <span class="ui-dot" style="background:#F59E0B"></span>
        </div>
      </div>`,

    /* Ref 5: Exploded 3D Camera Lens & Optical Rings */
    photography: `
      <div class="thumb-bg thumb-bg--studio-lens"></div>
      <div class="thumb-mid">
        <div class="lens-stack">
          <div class="lens-ring lens-ring--1"></div>
          <div class="lens-ring lens-ring--2 anim-spin-slow"></div>
          <div class="lens-ring lens-ring--3"></div>
        </div>
      </div>
      <div class="thumb-fg">
        <div class="ui-pop-card ui-pop-card--bottom anim-float-gentle" style="right:18px;bottom:16px;background:rgba(15,23,42,0.8);color:#FFF;border-color:rgba(255,255,255,0.2);">
          <span style="font-size:9px;font-weight:700;">f/1.4 · 50mm</span>
        </div>
      </div>`,

    /* Communication Studio */
    communication: `
      <div class="thumb-bg thumb-bg--violet">
        <div class="orb-3d orb-3d--sphere anim-float-gentle"></div>
      </div>
      <div class="thumb-mid">
        <div class="iso-panel iso-panel--left anim-float-gentle" style="width:150px;">
          <div style="display:flex;align-items:flex-end;gap:5px;height:42px;padding:6px;">
            <span class="anim-wave-1" style="width:6px;height:18px;background:#34D399;border-radius:3px;"></span>
            <span class="anim-wave-2" style="width:6px;height:34px;background:#34D399;border-radius:3px;"></span>
            <span class="anim-wave-3" style="width:6px;height:24px;background:#6EE7B7;border-radius:3px;"></span>
            <span class="anim-wave-1" style="width:6px;height:38px;background:#FBBF24;border-radius:3px;"></span>
            <span class="anim-wave-2" style="width:6px;height:26px;background:#34D399;border-radius:3px;"></span>
          </div>
        </div>
      </div>
      <div class="thumb-fg">
        <div class="ui-pop-card ui-pop-card--bottom anim-float-gentle-alt" style="right:18px;bottom:18px;">
          <span style="font-size:9px;font-weight:800;color:#4F46E5;">Pitch Studio</span>
        </div>
      </div>`,

    react: `
      <div class="thumb-bg thumb-bg--obsidian-blue"><div class="iso-circuit-floor"></div></div>
      <div class="thumb-mid">
        <svg viewBox="0 0 360 180" style="width:100%;height:100%;" aria-hidden="true">
          <g transform="translate(180,90)" fill="none" stroke="#38BDF8" stroke-width="2" class="anim-spin-slow">
            <circle cx="0" cy="0" r="6" fill="#38BDF8"/>
            <ellipse rx="48" ry="18"/><ellipse rx="48" ry="18" transform="rotate(60)"/><ellipse rx="48" ry="18" transform="rotate(120)"/>
          </g>
        </svg>
      </div>
      <div class="thumb-fg">
        <div class="ui-pop-card ui-pop-card--bottom anim-float-gentle" style="right:16px;bottom:16px;">
          <span style="font-size:9px;font-weight:800;color:#0284C7;">useReducer</span>
        </div>
      </div>`,

    git: `
      <div class="thumb-bg thumb-bg--obsidian"><div class="iso-circuit-floor"></div></div>
      <div class="thumb-mid">
        <svg viewBox="0 0 360 180" style="width:100%;height:100%;" aria-hidden="true">
          <line x1="60" y1="68" x2="300" y2="68" stroke="#3B82F6" stroke-width="3"/>
          <path class="anim-line-draw" d="M110 68 C 130 68, 130 116, 154 116 L 236 116 C 258 116, 258 68, 276 68" fill="none" stroke="#F97316" stroke-width="3"/>
          <circle class="anim-pulse-node" cx="60" cy="68" r="7" fill="#3B82F6" stroke="#FFF" stroke-width="2"/>
          <circle class="anim-pulse-node2" cx="164" cy="116" r="7" fill="#F97316" stroke="#FFF" stroke-width="2"/>
          <circle class="anim-pulse-node" cx="276" cy="68" r="8" fill="#10B981" stroke="#FFF" stroke-width="2"/>
        </svg>
      </div>`,

    interview: `
      <div class="thumb-bg thumb-bg--obsidian-blue"><div class="iso-circuit-floor"></div></div>
      <div class="thumb-mid">
        <div class="iso-panel iso-panel--left anim-float-gentle">
          <div class="iso-code-line" style="color:#60A5FA;">Client → API</div>
          <div class="iso-code-line" style="color:#34D399;">API → Cache</div>
        </div>
        <div class="iso-panel iso-panel--right anim-float-gentle-alt">
          <div class="iso-terminal-text" style="color:#FBBF24;">O(log n)<br/>System Ready</div>
        </div>
      </div>`,

    writing: `
      <div class="thumb-bg thumb-bg--pearl"></div>
      <div class="thumb-mid">
        <div class="iso-browser" style="background:#FFFFFF;padding:14px;">
          <div style="width:65%;height:8px;border-radius:4px;background:#0F172A;margin-bottom:8px;"></div>
          <div class="anim-build-1" style="width:90%;height:5px;border-radius:3px;background:#94A3B8;margin-bottom:6px;"></div>
          <div class="anim-build-2" style="width:78%;height:5px;border-radius:3px;background:#CBD5E1;margin-bottom:8px;"></div>
          <div style="padding:5px 8px;border-radius:6px;background:#EFF6FF;color:#1D4ED8;font-size:8.5px;font-weight:700;">Thesis &amp; Citations</div>
        </div>
      </div>`,

    math: `
      <div class="thumb-bg thumb-bg--obsidian-blue"><div class="iso-circuit-floor"></div></div>
      <div class="thumb-mid">
        <svg viewBox="0 0 360 180" style="width:100%;height:100%;" aria-hidden="true">
          <line x1="140" y1="24" x2="140" y2="156" stroke="#475569" stroke-width="1.4"/>
          <line x1="50" y1="90" x2="230" y2="90" stroke="#475569" stroke-width="1.4"/>
          <path class="anim-line-draw" d="M60 136 Q 140 24 220 46" fill="none" stroke="#38BDF8" stroke-width="2.5"/>
          <line class="anim-vector" x1="140" y1="90" x2="195" y2="46" stroke="#FBBF24" stroke-width="2.5"/>
          <circle cx="195" cy="46" r="4.5" fill="#FBBF24"/>
          <text x="246" y="84" fill="#6EE7B7" font-family="Georgia,serif" font-size="16" font-style="italic">Av = λv</text>
        </svg>
      </div>`,

    excel: `
      <div class="thumb-bg thumb-bg--ice-emerald"></div>
      <div class="thumb-mid">
        <div class="iso-dash" style="border-color:#A7F3D0;">
          <div style="font-family:monospace;font-size:8.5px;color:#059669;font-weight:700;margin-bottom:6px;">=SUM(B2:B5) · 100%</div>
          <div class="sql-row anim-sql-row1"><span>Q1</span><span>$4.2k</span><span style="color:#059669;">+18%</span></div>
          <div class="sql-row anim-sql-row2"><span>Q2</span><span>$6.8k</span><span style="color:#2563EB;">+32%</span></div>
        </div>
      </div>`,
  };

  function render(offer) {
    const theme = resolveTheme(offer);
    const scene = SCENES[theme] || SCENES.python;
    return `
      <div class="thumb-stage" data-thumb-theme="${theme}">
        ${scene}
        <div class="thumb-sheen" aria-hidden="true"></div>
      </div>
    `;
  }

  function bindInteractive(container) {
    if (!container) return;
    const stages = container.querySelectorAll(".thumb-stage");
    if (!stages.length) return;

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          entry.target.classList.toggle("is-in-view", entry.isIntersecting);
        });
      },
      { threshold: 0.05 }
    );

    stages.forEach((stage) => {
      observer.observe(stage);
      if (REDUCED_MOTION) return;

      let rafId = null;
      let targetX = 0;
      let targetY = 0;

      function applyParallax() {
        stage.style.setProperty("--px", targetX.toFixed(3));
        stage.style.setProperty("--py", targetY.toFixed(3));
        rafId = null;
      }

      stage.addEventListener("mousemove", (e) => {
        const rect = stage.getBoundingClientRect();
        targetX = (e.clientX - rect.left) / rect.width - 0.5;
        targetY = (e.clientY - rect.top) / rect.height - 0.5;
        if (!rafId) rafId = requestAnimationFrame(applyParallax);
      });

      stage.addEventListener("mouseleave", () => {
        targetX = 0;
        targetY = 0;
        if (rafId) cancelAnimationFrame(rafId);
        stage.style.setProperty("--px", "0");
        stage.style.setProperty("--py", "0");
      });

      stage.addEventListener(
        "touchstart",
        () => {
          stage.classList.add("is-touched");
          setTimeout(() => stage.classList.remove("is-touched"), 1200);
        },
        { passive: true }
      );
    });
  }

  window.SkillSwapThumbs = { render, bindInteractive };
})();
