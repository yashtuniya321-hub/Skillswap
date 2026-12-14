(function () {
  const STORAGE_KEY = "skillswap_member_id";
  const REDUCED_MOTION = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  let membersCache = [];
  let activeMemberId = Number(localStorage.getItem(STORAGE_KEY) || "1");
  let displayedBalance = null;
  let wishlistIds = new Set();

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatDateTime(iso) {
    if (!iso) return "—";
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return iso;
    return new Intl.DateTimeFormat(undefined, {
      weekday: "short",
      month: "short",
      day: "numeric",
      hour: "numeric",
      minute: "2-digit",
    }).format(d);
  }

  function thumbnailForOffer(offer) {
    const text = `${offer.title || ""} ${offer.description || ""}`.toLowerCase();
    if (text.includes("python")) return "/static/thumbnails/python-fundamentals.svg";
    if (text.includes("figma")) return "/static/thumbnails/design-in-figma.svg";
    if (text.includes("speak") || text.includes("confidence") || text.includes("pitch") || text.includes("presentation"))
      return "/static/thumbnails/speak-with-confidence.svg";
    if (text.includes("java") && !text.includes("javascript")) return "/static/thumbnails/java-programming.svg";
    if (text.includes("sql") || text.includes("database")) return "/static/thumbnails/sql-data-modeling.svg";
    if (text.includes("react") || text.includes("state")) return "/static/thumbnails/react-state-patterns.svg";
    if (text.includes("typography") || text.includes("font")) return "/static/thumbnails/typography-layout.svg";
    if (text.includes("interview")) return "/static/thumbnails/technical-interview-prep.svg";
    if (text.includes("git")) return "/static/thumbnails/git-github-workflows.svg";
    if (text.includes("prompt") || text.includes("ai") || text.includes("neural") || text.includes("llm"))
      return "/static/thumbnails/prompt-engineering-lab.svg";
    if (text.includes("writing") || text.includes("thesis") || text.includes("essay"))
      return "/static/thumbnails/academic-writing-clinic.svg";
    if (text.includes("algebra") || text.includes("math") || text.includes("calculus"))
      return "/static/thumbnails/linear-algebra-intuition.svg";
    if (text.includes("css") || text.includes("html") || text.includes("web") || text.includes("javascript") || text.includes("grid"))
      return "/static/thumbnails/css-grid-flexbox.svg";
    if (text.includes("data") || text.includes("analytics") || text.includes("pandas"))
      return "/static/thumbnails/data-science.svg";

    switch (offer.category) {
      case "Coding":
        return "/static/thumbnails/python-fundamentals.svg";
      case "Design":
        return "/static/thumbnails/design-in-figma.svg";
      case "Communication":
        return "/static/thumbnails/speak-with-confidence.svg";
      case "Data & AI":
        return "/static/thumbnails/data-science.svg";
      default:
        return "/static/thumbnails/linear-algebra-intuition.svg";
    }
  }

  async function apiFetch(url, options = {}) {
    const res = await fetch(url, {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.error || `Request failed (${res.status})`);
    }
    return data;
  }

  function getActiveMember() {
    return membersCache.find((m) => Number(m.id) === Number(activeMemberId)) || membersCache[0] || null;
  }

  function animateBalanceCount(target) {
    const els = document.querySelectorAll("[data-balance-display]");
    if (!els.length) return;
    if (REDUCED_MOTION || displayedBalance === null || displayedBalance === target) {
      displayedBalance = target;
      els.forEach((el) => {
        el.textContent = el.dataset.balancePrefix ? `${el.dataset.balancePrefix}${target} credits` : `${target} credits`;
      });
      return;
    }
    const startVal = displayedBalance;
    const startTime = performance.now();
    const duration = 420;
    function step(now) {
      const progress = Math.min((now - startTime) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      const current = Math.round(startVal + (target - startVal) * eased);
      els.forEach((el) => {
        el.textContent = el.dataset.balancePrefix ? `${el.dataset.balancePrefix}${current} credits` : `${current} credits`;
      });
      if (progress < 1) {
        requestAnimationFrame(step);
      } else {
        displayedBalance = target;
      }
    }
    requestAnimationFrame(step);
  }

  function updateMemberChrome() {
    const member = getActiveMember();
    if (!member) return;
    animateBalanceCount(member.balance);
    document.querySelectorAll("[data-member-name-display]").forEach((el) => {
      el.textContent = member.name;
    });
    document.querySelectorAll("[data-member-meta-display]").forEach((el) => {
      el.textContent = `${member.major} · ${member.year}`;
    });
    document.querySelectorAll("[data-member-initials]").forEach((el) => {
      el.textContent = member.initials;
    });
    document.querySelectorAll("[data-upcoming-badge]").forEach((el) => {
      const cnt = Number(member.active_bookings_count || 0);
      el.textContent = `${cnt} upcoming`;
    });
  }

  function showToast(message) {
    let stack = document.getElementById("toast-stack");
    if (!stack) {
      stack = document.createElement("div");
      stack.id = "toast-stack";
      stack.className = "toast-stack";
      document.body.appendChild(stack);
    }
    const item = document.createElement("div");
    item.className = "toast-item";
    item.textContent = message;
    stack.appendChild(item);
    setTimeout(() => {
      item.style.opacity = "0";
      item.style.transform = "translateY(6px)";
      item.style.transition = "opacity 0.25s ease, transform 0.25s ease";
      setTimeout(() => item.remove(), 260);
    }, 3200);
  }

  function initThemeToggle() {
    const saved = localStorage.getItem("skillswap_theme") || "light";
    document.documentElement.setAttribute("data-theme", saved);
    const topRight = document.querySelector(".topbar-right");
    if (!topRight || document.getElementById("theme-toggle-btn")) return;
    const btn = document.createElement("button");
    btn.id = "theme-toggle-btn";
    btn.type = "button";
    btn.className = "theme-toggle-btn";
    btn.setAttribute("aria-label", "Toggle dark or light theme");
    btn.textContent = saved === "dark" ? "☀️" : "🌙";
    btn.addEventListener("click", () => {
      const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      localStorage.setItem("skillswap_theme", next);
      btn.textContent = next === "dark" ? "☀️" : "🌙";
      showToast(`Switched to ${next} theme`);
    });
    topRight.insertBefore(btn, topRight.firstChild);
  }

  function initAnimatedCursor() {
    if (REDUCED_MOTION || !window.matchMedia("(hover: hover) and (pointer: fine)").matches) return;
    const dot = document.createElement("div");
    dot.className = "cursor-dot";
    const ring = document.createElement("div");
    ring.className = "cursor-ring";
    document.body.appendChild(dot);
    document.body.appendChild(ring);

    let mx = -100, my = -100, rx = -100, ry = -100;
    let visible = false;

    document.addEventListener("mousemove", (e) => {
      mx = e.clientX;
      my = e.clientY;
      if (!visible) {
        visible = true;
        dot.style.opacity = "1";
        ring.style.opacity = "1";
      }
      dot.style.transform = `translate3d(${mx}px, ${my}px, 0) translate(-50%, -50%)`;
    });

    document.addEventListener("mousedown", () => ring.classList.add("is-clicking"));
    document.addEventListener("mouseup", () => ring.classList.remove("is-clicking"));
    document.addEventListener("mouseover", (e) => {
      if (e.target.closest("a, button, select, input, textarea, .skill-card, label")) {
        ring.classList.add("is-hovering");
      } else {
        ring.classList.remove("is-hovering");
      }
    });

    function tick() {
      rx += (mx - rx) * 0.18;
      ry += (my - ry) * 0.18;
      ring.style.transform = `translate3d(${rx.toFixed(1)}px, ${ry.toFixed(1)}px, 0) translate(-50%, -50%)`;
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  }

  async function loadWishlist() {
    try {
      const data = await apiFetch(`/api/wishlist?member_id=${activeMemberId}`);
      wishlistIds = new Set((data.wishlist_ids || []).map(Number));
    } catch {
      wishlistIds = new Set();
    }
  }

  async function loadMembers(onReady) {
    const data = await apiFetch("/api/members");
    membersCache = data.members || [];
    if (!membersCache.some((m) => Number(m.id) === Number(activeMemberId)) && membersCache.length > 0) {
      activeMemberId = Number(membersCache[0].id);
      localStorage.setItem(STORAGE_KEY, String(activeMemberId));
    }

    const select = document.getElementById("member-switcher");
    if (select) {
      select.innerHTML = membersCache
        .map(
          (m) =>
            `<option value="${m.id}" ${Number(m.id) === Number(activeMemberId) ? "selected" : ""}>${escapeHtml(
              m.name
            )} (${m.balance} cr)</option>`
        )
        .join("");

      if (!select.dataset.bound) {
        select.dataset.bound = "1";
        select.addEventListener("change", async () => {
          activeMemberId = Number(select.value);
          localStorage.setItem(STORAGE_KEY, String(activeMemberId));
          updateMemberChrome();
          await loadWishlist();
          await loadNotifications();
          window.dispatchEvent(new CustomEvent("skillswap:member-changed", { detail: { memberId: activeMemberId } }));
        });
      }
    }

    updateMemberChrome();
    loadNotifications();
    await loadWishlist();
    if (typeof onReady === "function") onReady();
  }

  async function loadNotifications() {
    const listEl = document.getElementById("notif-list");
    const dotEl = document.getElementById("notif-dot");
    if (!listEl) return;
    try {
      const [notifData, sessData] = await Promise.all([
        apiFetch(`/api/notifications?member_id=${activeMemberId}`),
        apiFetch(`/api/my-sessions?member_id=${activeMemberId}`),
      ]);
      const notifs = notifData.notifications || [];
      const upcoming = (sessData.bookings || []).filter((b) => b.status === "Booked").slice(0, 2);
      const unreadCount = notifs.filter((n) => Number(n.is_read) === 0).length;

      const items = [];
      if (unreadCount > 0) {
        items.push(`<div style="display:flex;justify-content:flex-end;margin-bottom:6px;">
          <button type="button" id="mark-notifs-read-btn" class="btn btn-outline btn-sm" style="padding:4px 9px;font-size:0.75rem;">Mark all read</button>
        </div>`);
      }
      notifs.slice(0, 5).forEach((n) => {
        const unreadStyle = Number(n.is_read) === 0 ? "border-left:3px solid var(--blue);padding-left:8px;" : "opacity:0.78;";
        items.push(`<div style="padding:7px 0;border-bottom:1px solid var(--border);font-size:0.82rem;${unreadStyle}">
          <strong>${escapeHtml(n.title)}:</strong> ${escapeHtml(n.body)}
        </div>`);
      });
      upcoming.forEach((b) => {
        items.push(`<div style="padding:7px 0;border-bottom:1px solid var(--border);font-size:0.82rem;">
          <strong>Reminder:</strong> ${escapeHtml(b.skill_title)} (${escapeHtml(b.booking_code)})<br/>
          <span style="color:var(--text-muted);">${escapeHtml(formatDateTime(b.start_time))}</span>
        </div>`);
      });

      if (dotEl) dotEl.style.display = unreadCount > 0 || upcoming.length > 0 ? "block" : "none";
      listEl.innerHTML = items.length
        ? items.join("")
        : `<p style="font-size:0.84rem;color:var(--text-muted);margin:0;">All caught up!</p>`;

      const markBtn = document.getElementById("mark-notifs-read-btn");
      if (markBtn) {
        markBtn.addEventListener("click", async (e) => {
          e.stopPropagation();
          await apiFetch("/api/notifications/read-all", {
            method: "POST",
            body: JSON.stringify({ member_id: activeMemberId }),
          });
          await loadNotifications();
          showToast("Notifications marked as read");
        });
      }
    } catch {
      listEl.innerHTML = `<p style="font-size:0.84rem;color:var(--text-muted);margin:0;">No new alerts.</p>`;
    }
  }

  function initShellInteractions() {
    const sidebar = document.getElementById("app-sidebar");
    const backdrop = document.getElementById("sidebar-backdrop");
    const menuBtn = document.getElementById("mobile-menu-btn");
    if (menuBtn && sidebar && backdrop) {
      menuBtn.addEventListener("click", () => {
        sidebar.classList.toggle("is-open");
        backdrop.classList.toggle("is-open");
      });
      backdrop.addEventListener("click", () => {
        sidebar.classList.remove("is-open");
        backdrop.classList.remove("is-open");
      });
    }

    const notifBtn = document.getElementById("notif-btn");
    const notifPop = document.getElementById("notif-popover");
    if (notifBtn && notifPop) {
      notifBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        notifPop.classList.toggle("is-open");
      });
      document.addEventListener("click", (e) => {
        if (!notifPop.contains(e.target) && e.target !== notifBtn) {
          notifPop.classList.remove("is-open");
        }
      });
    }

    const topSearch = document.getElementById("top-global-search");
    if (topSearch) {
      topSearch.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
          const val = topSearch.value.trim();
          const page = document.body.getAttribute("data-page");
          if (page === "marketplace") {
            const filterSearch = document.getElementById("filter-search");
            if (filterSearch) {
              filterSearch.value = val;
              filterSearch.dispatchEvent(new Event("input"));
            }
          } else {
            window.location.href = `/marketplace?search=${encodeURIComponent(val)}`;
          }
        }
      });
    }

    if (!REDUCED_MOTION) {
      document.querySelectorAll(".btn-magnetic").forEach((btn) => {
        btn.addEventListener("mousemove", (e) => {
          const rect = btn.getBoundingClientRect();
          const x = (e.clientX - rect.left - rect.width / 2) * 0.14;
          const y = (e.clientY - rect.top - rect.height / 2) * 0.14;
          btn.style.transform = `translate(${x}px, ${y}px)`;
        });
        btn.addEventListener("mouseleave", () => {
          btn.style.transform = "";
        });
      });
    }
  }

  function applyCardEffects(container) {
    if (!container) return;
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08 }
    );

    container.querySelectorAll(".reveal-on-scroll").forEach((el) => observer.observe(el));

    if (!REDUCED_MOTION) {
      container.querySelectorAll(".skill-card").forEach((card) => {
        card.addEventListener("mousemove", (e) => {
          const rect = card.getBoundingClientRect();
          const px = (e.clientX - rect.left) / rect.width - 0.5;
          const py = (e.clientY - rect.top) / rect.height - 0.5;
          card.style.transform = `perspective(900px) rotateX(${(-py * 4).toFixed(2)}deg) rotateY(${(px * 4).toFixed(
            2
          )}deg) translateY(-4px)`;
        });
        card.addEventListener("mouseleave", () => {
          card.style.transform = "";
        });
      });
    }

    if (window.SkillSwapThumbs) {
      window.SkillSwapThumbs.bindInteractive(container);
    }
  }

  /* ---------------- SHARED BOOKING MODAL ---------------- */
  function setupBookingModal(onBooked) {
    const dialog = document.getElementById("booking-dialog");
    if (!dialog) return () => {};
    const dialogTitle = document.getElementById("dialog-skill-title");
    const dialogMeta = document.getElementById("dialog-skill-meta");
    const dialogSlots = document.getElementById("dialog-slots");
    const dialogMsg = document.getElementById("dialog-message");
    const confirmBtn = document.getElementById("dialog-confirm-btn");
    const closeBtn = document.getElementById("dialog-close-btn");

    let selectedOffer = null;
    closeBtn.addEventListener("click", () => dialog.close());

    confirmBtn.addEventListener("click", async () => {
      if (!selectedOffer) return;
      const checked = dialogSlots.querySelector('input[name="slot_id"]:checked');
      if (!checked) {
        dialogMsg.innerHTML = `<div class="alert alert-error">Please select a time slot.</div>`;
        return;
      }
      confirmBtn.disabled = true;
      dialogMsg.innerHTML = "";
      try {
        const res = await apiFetch("/api/bookings", {
          method: "POST",
          body: JSON.stringify({
            learner_id: activeMemberId,
            offer_id: selectedOffer.id,
            slot_id: Number(checked.value),
          }),
        });
        dialog.close();
        await loadMembers();
        if (typeof onBooked === "function") onBooked(res);
      } catch (err) {
        dialogMsg.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
        confirmBtn.disabled = false;
      }
    });

    return function openModal(offer) {
      if (!offer || offer.is_fully_booked) return;
      selectedOffer = offer;
      dialogTitle.textContent = offer.title;
      dialogMeta.textContent = `Mentor: ${offer.mentor_name} · ${offer.duration_minutes} min · Cost: ${
        offer.credit_cost
      } ${offer.credit_cost === 1 ? "credit" : "credits"}`;
      dialogMsg.innerHTML = "";
      confirmBtn.disabled = false;
      dialogSlots.innerHTML = offer.available_slots
        .map(
          (slot, idx) => `
          <label class="slot-option">
            <input type="radio" name="slot_id" value="${slot.id}" ${idx === 0 ? "checked" : ""} />
            <span>${escapeHtml(formatDateTime(slot.start_time))}</span>
          </label>
        `
        )
        .join("");
      dialog.showModal();
    };
  }

  function renderSkillCard(o) {
    const ratingText =
      o.avg_rating !== null ? `★ ${o.avg_rating.toFixed(1)} (${o.rating_count})` : "New";
    const slotBadge = o.is_fully_booked
      ? `<span class="skill-card-slots slots-full">Fully Booked</span>`
      : `<span class="skill-card-slots slots-open">${o.available_slot_count} ${
          o.available_slot_count === 1 ? "slot" : "slots"
        }</span>`;

    const isSaved = wishlistIds.has(Number(o.id));
    const thumbHtml = window.SkillSwapThumbs
      ? window.SkillSwapThumbs.render(o)
      : `<img class="skill-card-img" src="${thumbnailForOffer(o)}" alt="${escapeHtml(o.title)} illustration" loading="lazy" />`;

    return `
      <article class="skill-card reveal-on-scroll">
        <div class="skill-card-media">
          ${thumbHtml}
          <span class="skill-card-tag">${escapeHtml(o.category)}</span>
          ${slotBadge}
          <button type="button" class="wishlist-btn ${isSaved ? "is-saved" : ""}" data-wishlist-offer="${o.id}" aria-label="${
      isSaved ? "Remove from wishlist" : "Save to wishlist"
    }">${isSaved ? "♥" : "♡"}</button>
        </div>
        <div class="skill-card-body">
          <h3 class="skill-card-title">${escapeHtml(o.title)}</h3>
          <p class="skill-card-desc">${escapeHtml(o.description)}</p>
          <div class="tutor-row">
            <span class="avatar" aria-hidden="true">${escapeHtml(o.mentor_initials)}</span>
            <div>
              <strong>${escapeHtml(o.mentor_name)}</strong>
              <span style="color:var(--text-muted);"> · ${escapeHtml(o.level)}</span>
            </div>
          </div>
          <div class="skill-card-meta">
            <span>${o.duration_minutes} min</span>
            <span>${escapeHtml(ratingText)}</span>
          </div>
          <div class="skill-card-foot">
            <span class="price-tag">${o.credit_cost} ${o.credit_cost === 1 ? "credit" : "credits"}</span>
            <button
              type="button"
              class="btn ${o.is_fully_booked ? "btn-outline" : "btn-primary"} btn-sm"
              data-book-offer="${o.id}"
              ${o.is_fully_booked ? "disabled" : ""}
            >
              ${o.is_fully_booked ? "Fully Booked" : "Book session"}
            </button>
          </div>
        </div>
      </article>
    `;
  }

  /* ---------------- HERO CAROUSEL ---------------- */
  function initHeroCarousel() {
    const carousel = document.getElementById("hero-carousel");
    const track = document.getElementById("carousel-track");
    const dots = Array.from(document.querySelectorAll(".carousel-dot"));
    const prevBtn = document.getElementById("carousel-prev");
    const nextBtn = document.getElementById("carousel-next");
    if (!carousel || !track || dots.length === 0) return;

    let current = 0;
    const total = dots.length;
    let timer = null;
    let paused = false;

    function goTo(index) {
      current = (index + total) % total;
      track.style.transform = `translate3d(-${current * 100}%, 0, 0)`;
      dots.forEach((dot, i) => {
        dot.classList.remove("is-active");
        // Force reflow to restart CSS progress bar animation
        void dot.offsetWidth;
        if (i === current) dot.classList.add("is-active");
      });
    }

    function startTimer() {
      if (timer) clearInterval(timer);
      timer = setInterval(() => {
        if (!paused) goTo(current + 1);
      }, 5000);
    }

    prevBtn?.addEventListener("click", () => {
      goTo(current - 1);
      startTimer();
    });
    nextBtn?.addEventListener("click", () => {
      goTo(current + 1);
      startTimer();
    });
    dots.forEach((dot, i) => {
      dot.addEventListener("click", () => {
        goTo(i);
        startTimer();
      });
    });

    carousel.addEventListener("mouseenter", () => {
      paused = true;
    });
    carousel.addEventListener("mouseleave", () => {
      paused = false;
    });

    // Touch swipe support
    let touchStartX = 0;
    carousel.addEventListener(
      "touchstart",
      (e) => {
        touchStartX = e.changedTouches[0].clientX;
      },
      { passive: true }
    );
    carousel.addEventListener(
      "touchend",
      (e) => {
        const dx = e.changedTouches[0].clientX - touchStartX;
        if (Math.abs(dx) > 45) {
          goTo(dx < 0 ? current + 1 : current - 1);
          startTimer();
        }
      },
      { passive: true }
    );

    // Mouse-following spotlight effect
    if (!REDUCED_MOTION) {
      let rafPending = false;
      carousel.addEventListener("mousemove", (e) => {
        if (rafPending) return;
        rafPending = true;
        requestAnimationFrame(() => {
          const rect = carousel.getBoundingClientRect();
          const x = ((e.clientX - rect.left) / rect.width) * 100;
          const y = ((e.clientY - rect.top) / rect.height) * 100;
          carousel.style.setProperty("--mx", `${x.toFixed(1)}%`);
          carousel.style.setProperty("--my", `${y.toFixed(1)}%`);
          rafPending = false;
        });
      });
    }

    goTo(0);
    startTimer();
  }

  /* ---------------- HOME PAGE ---------------- */
  async function initHomePage() {
    initHeroCarousel();
    const grid = document.getElementById("home-offers-grid");
    const tabs = Array.from(document.querySelectorAll("[data-home-cat]"));
    const banner = document.getElementById("home-banner");
    if (!grid) return;

    let allOffers = [];
    let activeCategory = "All";

    const openModal = setupBookingModal(async (res) => {
      banner.innerHTML = `<div class="alert alert-success">Session booked! Booking ID: <strong>${escapeHtml(
        res.booking_code
      )}</strong> · ${res.credit_cost} credits deducted. Remaining balance: <strong>${res.new_balance} credits</strong>.</div>`;
      await loadHomeOffers();
    });

    function renderHomeGrid() {
      const filtered =
        activeCategory === "All" ? allOffers : allOffers.filter((o) => o.category === activeCategory);
      const shown = filtered.slice(0, 6);
      if (!shown.length) {
        grid.innerHTML = `<div class="card"><p>No offers in this category right now.</p></div>`;
        return;
      }
      grid.innerHTML = shown.map(renderSkillCard).join("");
      applyCardEffects(grid);
    }

    async function loadHomeOffers() {
      try {
        const data = await apiFetch("/api/offers");
        allOffers = data.offers || [];
        renderHomeGrid();
      } catch (err) {
        grid.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
      }
    }

    tabs.forEach((tab) => {
      tab.addEventListener("click", () => {
        activeCategory = tab.getAttribute("data-home-cat") || "All";
        tabs.forEach((t) => t.classList.toggle("is-active", t === tab));
        renderHomeGrid();
      });
    });

    grid.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-book-offer]");
      if (!btn || btn.disabled) return;
      const offer = allOffers.find((o) => Number(o.id) === Number(btn.getAttribute("data-book-offer")));
      openModal(offer);
    });

    window.addEventListener("skillswap:member-changed", loadHomeOffers);
    await loadHomeOffers();
  }

  /* ---------------- MARKETPLACE PAGE ---------------- */
  async function initMarketplacePage() {
    const grid = document.getElementById("offers-grid");
    const countEl = document.getElementById("marketplace-count");
    const searchInput = document.getElementById("filter-search");
    const categorySelect = document.getElementById("filter-category");
    const levelSelect = document.getElementById("filter-level");
    const sortSelect = document.getElementById("filter-sort");
    const banner = document.getElementById("marketplace-banner");
    if (!grid) return;

    const params = new URLSearchParams(window.location.search);
    if (params.get("search") && searchInput) searchInput.value = params.get("search");
    if (params.get("category") && categorySelect) categorySelect.value = params.get("category");

    let currentOffers = [];
    const openModal = setupBookingModal(async (res) => {
      banner.innerHTML = `<div class="alert alert-success">Session booked! Booking ID: <strong>${escapeHtml(
        res.booking_code
      )}</strong> · ${res.credit_cost} credits deducted. Remaining balance: <strong>${res.new_balance} credits</strong>.</div>`;
      await fetchAndRenderOffers();
    });

    async function fetchAndRenderOffers() {
      const qs = new URLSearchParams({
        search: searchInput.value.trim(),
        category: categorySelect.value,
        level: levelSelect.value,
        sort: sortSelect.value,
      });
      try {
        const data = await apiFetch(`/api/offers?${qs.toString()}`);
        currentOffers = data.offers || [];
        countEl.textContent = `${currentOffers.length} ${currentOffers.length === 1 ? "offer" : "offers"} available`;
        if (!currentOffers.length) {
          grid.innerHTML = `<div class="card"><p>No skill offers match your current search or filters.</p></div>`;
          return;
        }
        grid.innerHTML = currentOffers.map(renderSkillCard).join("");
        applyCardEffects(grid);
      } catch (err) {
        grid.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
      }
    }

    grid.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-book-offer]");
      if (!btn || btn.disabled) return;
      const offer = currentOffers.find((o) => Number(o.id) === Number(btn.getAttribute("data-book-offer")));
      openModal(offer);
    });

    [searchInput, categorySelect, levelSelect, sortSelect].forEach((el) => {
      el.addEventListener("input", fetchAndRenderOffers);
      el.addEventListener("change", fetchAndRenderOffers);
    });

    window.addEventListener("skillswap:member-changed", fetchAndRenderOffers);
    await fetchAndRenderOffers();
  }

  /* ---------------- WALLET PAGE ---------------- */
  async function initWalletPage() {
    const summaryEl = document.getElementById("wallet-summary");
    const tbody = document.getElementById("wallet-ledger-body");
    if (!summaryEl || !tbody) return;

    async function loadWallet() {
      try {
        const data = await apiFetch(`/api/wallet?member_id=${activeMemberId}`);
        summaryEl.innerHTML = `
          <div class="card">
            <div style="color:var(--text-muted);font-size:0.88rem;">Current Balance (${escapeHtml(data.member.name)})</div>
            <div style="font-size:2.1rem;font-weight:800;margin-top:4px;color:var(--navy);">${data.balance} credits</div>
            <div style="color:var(--text-muted);font-size:0.86rem;margin-top:4px;">Computed as ${
              data.starting_credits
            } starting credits + sum of signed ledger entries</div>
          </div>
        `;
        if (!data.entries.length) {
          tbody.innerHTML = `<tr><td colspan="5">No ledger entries yet for this member.</td></tr>`;
          return;
        }
        const labelMap = {
          booking_debit: "Booking Debit",
          refund: "Cancellation Refund",
          mentor_earning: "Mentor Earning",
        };
        tbody.innerHTML = data.entries
          .map((e) => {
            const sign = e.amount > 0 ? `+${e.amount}` : String(e.amount);
            const cls = e.amount >= 0 ? "amount-pos" : "amount-neg";
            return `<tr>
              <td>${escapeHtml(formatDateTime(e.created_at))}</td>
              <td>${escapeHtml(labelMap[e.entry_type] || e.entry_type)}</td>
              <td><strong>${escapeHtml(e.booking_code || "—")}</strong></td>
              <td>${escapeHtml(e.description)}</td>
              <td class="${cls}">${escapeHtml(sign)}</td>
            </tr>`;
          })
          .join("");
      } catch (err) {
        summaryEl.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
      }
    }

    window.addEventListener("skillswap:member-changed", loadWallet);
    await loadWallet();
  }

  /* ---------------- MY SESSIONS PAGE ---------------- */
  async function initMySessionsPage() {
    const listEl = document.getElementById("my-sessions-list");
    const bannerEl = document.getElementById("sessions-banner");
    if (!listEl) return;

    async function loadSessions() {
      try {
        const data = await apiFetch(`/api/my-sessions?member_id=${activeMemberId}`);
        const bookings = data.bookings || [];
        if (!bookings.length) {
          listEl.innerHTML = `<div class="card"><p>No bookings yet for <strong>${escapeHtml(
            data.member.name
          )}</strong>. Visit <a href="/marketplace" style="color:var(--blue);font-weight:700;">Marketplace</a> to book a session.</p></div>`;
          return;
        }
        listEl.innerHTML = bookings
          .map((b) => {
            const statusClass =
              b.status === "Booked" ? "status-booked" : b.status === "Completed" ? "status-completed" : "status-cancelled";
            let actionHtml = "";
            if (b.status === "Booked") {
              actionHtml = `<button type="button" class="btn btn-danger-outline btn-sm" data-cancel-booking="${b.id}">Cancel session</button>`;
            } else if (b.status === "Completed") {
              actionHtml = b.rating_score
                ? `<span class="tag">Rated ${b.rating_score} / 5 ★</span>`
                : `<form class="rating-inline" data-rate-form="${b.id}">
                    <label class="sr-only" for="rate-${b.id}">Rating for ${escapeHtml(b.booking_code)}</label>
                    <select id="rate-${b.id}" name="score" class="select" style="width:auto;">
                      <option value="5">5 ★</option>
                      <option value="4">4 ★</option>
                      <option value="3">3 ★</option>
                      <option value="2">2 ★</option>
                      <option value="1">1 ★</option>
                    </select>
                    <button type="submit" class="btn btn-primary btn-sm">Submit rating</button>
                  </form>`;
            }
            return `
            <article class="card session-card">
              <div>
                <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px;">
                  <span class="tag">${escapeHtml(b.booking_code)}</span>
                  <span class="status-badge ${statusClass}">${escapeHtml(b.status)}</span>
                </div>
                <h3 style="margin:0;">${escapeHtml(b.skill_title)}</h3>
                <div class="session-meta">
                  <span>Mentor: <strong>${escapeHtml(b.mentor_name)}</strong></span>
                  <span>Starts: <strong>${escapeHtml(formatDateTime(b.start_time))}</strong></span>
                  <span>Cost: <strong>${b.credit_cost} ${b.credit_cost === 1 ? "credit" : "credits"}</strong></span>
                </div>
              </div>
              <div>${actionHtml}</div>
            </article>`;
          })
          .join("");
      } catch (err) {
        listEl.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
      }
    }

    listEl.addEventListener("click", async (e) => {
      const btn = e.target.closest("[data-cancel-booking]");
      if (!btn) return;
      const bookingId = Number(btn.getAttribute("data-cancel-booking"));
      btn.disabled = true;
      bannerEl.innerHTML = "";
      try {
        const res = await apiFetch(`/api/bookings/${bookingId}/cancel`, {
          method: "POST",
          body: JSON.stringify({ member_id: activeMemberId }),
        });
        const policyText = res.policy === "full" ? "Full refund" : "Late cancellation (50% rounded down)";
        bannerEl.innerHTML = `<div class="alert alert-success">Cancelled <strong>${escapeHtml(
          res.booking_code
        )}</strong>: ${policyText} of <strong>+${res.refund_amount} credits</strong>. New balance: <strong>${
          res.new_balance
        } credits</strong>.</div>`;
        await loadMembers();
        await loadSessions();
      } catch (err) {
        bannerEl.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
        btn.disabled = false;
      }
    });

    listEl.addEventListener("submit", async (e) => {
      const form = e.target.closest("[data-rate-form]");
      if (!form) return;
      e.preventDefault();
      const bookingId = Number(form.getAttribute("data-rate-form"));
      const score = Number(form.querySelector('select[name="score"]').value);
      bannerEl.innerHTML = "";
      try {
        const res = await apiFetch(`/api/bookings/${bookingId}/rate`, {
          method: "POST",
          body: JSON.stringify({ learner_id: activeMemberId, score }),
        });
        bannerEl.innerHTML = `<div class="alert alert-success">Rated ${res.score}/5! Offer average rating is now <strong>${res.offer_avg_rating}</strong>.</div>`;
        await loadSessions();
      } catch (err) {
        bannerEl.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
      }
    });

    window.addEventListener("skillswap:member-changed", loadSessions);
    await loadSessions();
  }

  /* ---------------- MENTOR DESK PAGE ---------------- */
  async function initMentorDeskPage() {
    const form = document.getElementById("create-offer-form");
    const slotsContainer = document.getElementById("offer-slots-inputs");
    const addSlotBtn = document.getElementById("add-slot-btn");
    const formMsg = document.getElementById("offer-form-msg");
    const bookingsList = document.getElementById("mentor-bookings-list");
    const deskBanner = document.getElementById("mentor-banner");
    if (!form || !bookingsList) return;

    function defaultFutureLocalInput(hoursAhead) {
      const d = new Date(Date.now() + hoursAhead * 3600 * 1000);
      d.setMinutes(0, 0, 0);
      const pad = (n) => String(n).padStart(2, "0");
      return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(
        d.getMinutes()
      )}`;
    }

    function addSlotInput(defaultVal = "") {
      const row = document.createElement("div");
      row.style.display = "flex";
      row.style.gap = "8px";
      row.style.marginTop = "6px";
      row.innerHTML = `
        <input type="datetime-local" class="input" name="slot_start" value="${escapeHtml(defaultVal)}" required />
        <button type="button" class="btn btn-outline btn-sm" data-remove-slot>Remove</button>
      `;
      slotsContainer.appendChild(row);
    }

    addSlotInput(defaultFutureLocalInput(24));
    addSlotBtn.addEventListener("click", () => addSlotInput(defaultFutureLocalInput(48)));
    slotsContainer.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-remove-slot]");
      if (btn && slotsContainer.children.length > 1) btn.parentElement.remove();
    });

    async function loadMentorDesk() {
      try {
        const data = await apiFetch(`/api/mentor-desk?member_id=${activeMemberId}`);
        const bookings = data.bookings || [];
        if (!bookings.length) {
          bookingsList.innerHTML = `<div class="card"><p>No learner bookings yet for <strong>${escapeHtml(
            data.member.name
          )}</strong>'s offers.</p></div>`;
          return;
        }
        bookingsList.innerHTML = bookings
          .map((b) => {
            const statusClass =
              b.status === "Booked" ? "status-booked" : b.status === "Completed" ? "status-completed" : "status-cancelled";
            const completeBtn =
              b.status === "Booked"
                ? `<button type="button" class="btn btn-emerald btn-sm" data-complete-booking="${b.id}">Mark Completed</button>`
                : "";
            return `
            <article class="card session-card">
              <div>
                <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px;">
                  <span class="tag">${escapeHtml(b.booking_code)}</span>
                  <span class="status-badge ${statusClass}">${escapeHtml(b.status)}</span>
                </div>
                <h3 style="margin:0;">${escapeHtml(b.skill_title)}</h3>
                <div class="session-meta">
                  <span>Learner: <strong>${escapeHtml(b.learner_name)}</strong></span>
                  <span>Starts: <strong>${escapeHtml(formatDateTime(b.start_time))}</strong></span>
                  <span>Value: <strong>${b.credit_cost} ${b.credit_cost === 1 ? "credit" : "credits"}</strong></span>
                </div>
              </div>
              <div>${completeBtn}</div>
            </article>`;
          })
          .join("");
      } catch (err) {
        bookingsList.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
      }
    }

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      formMsg.innerHTML = "";
      const slotStarts = Array.from(slotsContainer.querySelectorAll('input[name="slot_start"]'))
        .map((inp) => inp.value)
        .filter(Boolean)
        .map((val) => new Date(val).toISOString());
      try {
        const res = await apiFetch("/api/offers", {
          method: "POST",
          body: JSON.stringify({
            mentor_id: activeMemberId,
            title: form.title.value,
            category: form.category.value,
            level: form.level.value,
            duration_minutes: Number(form.duration_minutes.value),
            credit_cost: Number(form.credit_cost.value),
            description: form.description.value,
            slot_starts: slotStarts,
          }),
        });
        formMsg.innerHTML = `<div class="alert alert-success">Published <strong>${escapeHtml(
          res.title
        )}</strong> with ${res.slot_count} future ${res.slot_count === 1 ? "slot" : "slots"}!</div>`;
        form.reset();
        slotsContainer.innerHTML = "";
        addSlotInput(defaultFutureLocalInput(24));
        await loadMentorDesk();
      } catch (err) {
        formMsg.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
      }
    });

    bookingsList.addEventListener("click", async (e) => {
      const btn = e.target.closest("[data-complete-booking]");
      if (!btn) return;
      const bookingId = Number(btn.getAttribute("data-complete-booking"));
      btn.disabled = true;
      deskBanner.innerHTML = "";
      try {
        const res = await apiFetch(`/api/bookings/${bookingId}/complete`, {
          method: "POST",
          body: JSON.stringify({ mentor_id: activeMemberId }),
        });
        deskBanner.innerHTML = `<div class="alert alert-success">Marked <strong>${escapeHtml(
          res.booking_code
        )}</strong> Completed! Earned <strong>+${res.earned_credits} credits</strong>. New balance: <strong>${
          res.new_balance
        } credits</strong>.</div>`;
        await loadMembers();
        await loadMentorDesk();
      } catch (err) {
        deskBanner.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
        btn.disabled = false;
      }
    });

    window.addEventListener("skillswap:member-changed", loadMentorDesk);
    await loadMentorDesk();
  }

  /* ---------------- LEADERBOARD PAGE ---------------- */
  async function initLeaderboardPage() {
    const tbody = document.getElementById("leaderboard-body");
    if (!tbody) return;
    try {
      const data = await apiFetch("/api/leaderboard");
      const rows = data.leaderboard || [];
      tbody.innerHTML = rows
        .map(
          (r, idx) => `
          <tr>
            <td><strong>#${idx + 1}</strong></td>
            <td>
              <div style="display:flex;align-items:center;gap:10px;">
                <span class="avatar">${escapeHtml(r.initials)}</span>
                <div>
                  <strong>${escapeHtml(r.name)}</strong>
                  <div style="font-size:0.8rem;color:var(--text-muted);">${escapeHtml(r.major)} · ${escapeHtml(r.year)}</div>
                </div>
              </div>
            </td>
            <td>${r.offers_count}</td>
            <td>${r.completed_taught}</td>
            <td>${r.avg_rating !== null ? `★ ${r.avg_rating.toFixed(1)}` : "—"}</td>
            <td class="amount-pos">+${r.credits_earned} credits</td>
          </tr>`
        )
        .join("");
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="6">${escapeHtml(err.message)}</td></tr>`;
    }
  }

  /* ---------------- MESSAGES PAGE ---------------- */
  async function initMessagesPage() {
    const listEl = document.getElementById("messages-list");
    const form = document.getElementById("send-message-form");
    const recipientSelect = document.getElementById("msg-recipient");
    const msgBanner = document.getElementById("msg-banner");
    if (!listEl || !form) return;

    function populateRecipients() {
      recipientSelect.innerHTML = membersCache
        .filter((m) => Number(m.id) !== Number(activeMemberId))
        .map((m) => `<option value="${m.id}">${escapeHtml(m.name)} (${escapeHtml(m.major)})</option>`)
        .join("");
    }

    async function loadMessages() {
      populateRecipients();
      try {
        const data = await apiFetch(`/api/messages?member_id=${activeMemberId}`);
        const msgs = data.messages || [];
        if (!msgs.length) {
          listEl.innerHTML = `<div class="card"><p>No messages yet.</p></div>`;
          return;
        }
        listEl.innerHTML = msgs
          .map((m) => {
            const isOutgoing = Number(m.sender_id) === Number(activeMemberId);
            return `
            <article class="card">
              <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:6px;">
                <span class="tag">${isOutgoing ? `To ${escapeHtml(m.recipient_name)}` : `From ${escapeHtml(m.sender_name)}`}</span>
                <span style="font-size:0.8rem;color:var(--text-muted);">${escapeHtml(formatDateTime(m.created_at))}</span>
              </div>
              <p style="margin:0;">${escapeHtml(m.body)}</p>
            </article>`;
          })
          .join("");
      } catch (err) {
        listEl.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
      }
    }

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      msgBanner.innerHTML = "";
      try {
        await apiFetch("/api/messages", {
          method: "POST",
          body: JSON.stringify({
            sender_id: activeMemberId,
            recipient_id: Number(recipientSelect.value),
            body: form.body.value,
          }),
        });
        form.reset();
        msgBanner.innerHTML = `<div class="alert alert-success">Message sent!</div>`;
        await loadMessages();
        await loadNotifications();
      } catch (err) {
        msgBanner.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
      }
    });

    window.addEventListener("skillswap:member-changed", loadMessages);
    await loadMessages();
  }

  /* ---------------- BOOT ---------------- */
  document.addEventListener("DOMContentLoaded", () => {
    initThemeToggle();
    initAnimatedCursor();
    initShellInteractions();

    document.addEventListener("click", async (e) => {
      const wishBtn = e.target.closest("[data-wishlist-offer]");
      if (!wishBtn) return;
      const offerId = Number(wishBtn.getAttribute("data-wishlist-offer"));
      try {
        const res = await apiFetch("/api/wishlist", {
          method: "POST",
          body: JSON.stringify({ member_id: activeMemberId, offer_id: offerId }),
        });
        wishlistIds = new Set((res.wishlist_ids || []).map(Number));
        wishBtn.classList.toggle("is-saved", res.saved);
        wishBtn.textContent = res.saved ? "♥" : "♡";
        showToast(res.saved ? "Saved to your wishlist" : "Removed from wishlist");
      } catch (err) {
        showToast(err.message);
      }
    });

    const page = document.body.getAttribute("data-page");
    loadMembers(() => {
      if (page === "home") initHomePage();
      if (page === "marketplace") initMarketplacePage();
      if (page === "wallet") initWalletPage();
      if (page === "my-sessions") initMySessionsPage();
      if (page === "mentor-desk") initMentorDeskPage();
      if (page === "leaderboard") initLeaderboardPage();
      if (page === "messages") initMessagesPage();
    });
  });
})();
