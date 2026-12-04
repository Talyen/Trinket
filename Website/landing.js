(() => {
  // Header scroll separation
  const header = document.querySelector("[data-header]");
  if (header) {
    const syncHeader = () => {
      header.classList.toggle("is-scrolled", window.scrollY > 18);
    };
    syncHeader();
    window.addEventListener("scroll", syncHeader, { passive: true });
  }

  // Navigation: mark the section in view and show which edges can still scroll
  const nav = document.querySelector(".site-nav");
  if (nav) {
    const syncEdges = () => {
      const maxScroll = nav.scrollWidth - nav.clientWidth;
      nav.classList.toggle("can-scroll-start", nav.scrollLeft > 4);
      nav.classList.toggle("can-scroll-end", maxScroll - nav.scrollLeft > 4);
    };
    syncEdges();
    nav.addEventListener("scroll", syncEdges, { passive: true });
    window.addEventListener("resize", syncEdges, { passive: true });

    const links = new Map(
      [...nav.querySelectorAll('a[href^="#"]')]
        .map((link) => [document.getElementById(link.hash.slice(1)), link])
        .filter(([section]) => section)
    );
    if (links.size) {
      const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
      let marked;
      const markCurrent = () => {
        const line = window.innerHeight * 0.4;
        let current;
        for (const section of links.keys()) {
          const box = section.getBoundingClientRect();
          if (box.top <= line && box.bottom > line) current = section;
        }
        if (current === marked) return;
        marked = current;
        for (const [section, link] of links) {
          if (section === current) link.setAttribute("aria-current", "true");
          else link.removeAttribute("aria-current");
        }
        const link = links.get(current);
        if (link && nav.scrollWidth > nav.clientWidth) {
          const navBox = nav.getBoundingClientRect();
          const linkBox = link.getBoundingClientRect();
          const target = nav.scrollLeft + linkBox.left - navBox.left - (navBox.width - linkBox.width) / 2;
          nav.scrollTo({ left: target, behavior: reduceMotion.matches ? "auto" : "smooth" });
        }
      };
      markCurrent();
      window.addEventListener("scroll", markCurrent, { passive: true });
      window.addEventListener("resize", markCurrent, { passive: true });
    }
  }

  // Trailer player preloading and interactive chapter seeking
  const player = document.querySelector("[data-trailer-player]");
  if (player) {
    const video = player.querySelector("video");
    const chapters = [...document.querySelectorAll(".chapter-list [data-seek]")];
    const chapterList = document.querySelector(".chapter-list");

    if (video && !navigator.connection?.saveData) {
      const warmVideo = () => {
        if (video.preload !== "auto") video.preload = "auto";
      };
      player.addEventListener("pointerenter", warmVideo, { once: true });
      player.addEventListener("focusin", warmVideo, { once: true });
      chapterList?.addEventListener("pointerenter", warmVideo, { once: true });
      chapterList?.addEventListener("focusin", warmVideo, { once: true });
    }

    if (video && chapters.length) {
      for (const chapter of chapters) {
        chapter.addEventListener("click", (event) => {
          if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
          event.preventDefault();
          video.currentTime = Number(chapter.dataset.seek);
          video.play().catch(() => video.focus());
          video.focus({ preventScroll: true });
          player.scrollIntoView({ block: "nearest" });
        });
      }

      const markChapter = () => {
        const active = chapters.findLast(
          (chapter) => Number(chapter.dataset.seek) <= video.currentTime
        );
        for (const chapter of chapters) {
          if (chapter === active) chapter.setAttribute("aria-current", "time");
          else chapter.removeAttribute("aria-current");
        }
      };
      video.addEventListener("seeked", markChapter);
      video.addEventListener("timeupdate", markChapter);
    }
  }

  // Accessible segmented tabs for screenshot categories
  const tablist = document.querySelector('[role="tablist"]');
  if (tablist) {
    const tabs = [...tablist.querySelectorAll('[role="tab"]')];
    const panels = tabs.map((tab) => document.getElementById(tab.getAttribute("aria-controls")));
    const activateTab = (nextTab, moveFocus = false) => {
      for (const tab of tabs) {
        const selected = tab === nextTab;
        tab.setAttribute("aria-selected", String(selected));
        tab.tabIndex = selected ? 0 : -1;
        const panel = document.getElementById(tab.getAttribute("aria-controls"));
        if (panel) panel.hidden = !selected;
      }
      if (moveFocus) nextTab.focus();
    };

    for (const tab of tabs) {
      tab.addEventListener("click", () => activateTab(tab));
    }

    tablist.addEventListener("keydown", (event) => {
      const index = tabs.indexOf(document.activeElement);
      if (index === -1) return;
      if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
        event.preventDefault();
        const delta = event.key === "ArrowRight" ? 1 : -1;
        activateTab(tabs[(index + delta + tabs.length) % tabs.length], true);
      } else if (event.key === "Home") {
        event.preventDefault();
        activateTab(tabs[0], true);
      } else if (event.key === "End") {
        event.preventDefault();
        activateTab(tabs[tabs.length - 1], true);
      }
    });

    if (tabs.length && panels.every(Boolean)) {
      for (const [index, panel] of panels.entries()) {
        panel.setAttribute("role", "tabpanel");
        panel.setAttribute("aria-labelledby", tabs[index].id);
        panel.querySelector(".gallery-category").hidden = true;
      }
      activateTab(tabs[0]);
      tablist.hidden = false;
    }
  }

  // Native modal screenshot lightbox with closedby="any" + Safari fallback
  const dialog = document.querySelector("#lightbox");
  if (dialog && typeof dialog.showModal === "function") {
    const photo = dialog.querySelector("[data-photo]");
    const captionEl = dialog.querySelector("[data-caption]");
    const countEl = dialog.querySelector("[data-count]");
    const closeBtn = dialog.querySelector("[data-close]");
    const prevBtn = dialog.querySelector("[data-prev]");
    const nextBtn = dialog.querySelector("[data-next]");
    let activeLinks = [];
    let current = 0;

    const show = (index) => {
      current = (index + activeLinks.length) % activeLinks.length;
      const link = activeLinks[current];
      const figure = link.closest("figure");
      const caption = figure?.querySelector("figcaption")?.textContent ?? "";
      photo.src = link.href;
      photo.alt = link.querySelector("img")?.alt ?? caption;
      captionEl.textContent = caption;
      countEl.textContent = `${current + 1} / ${activeLinks.length}`;
      dialog.setAttribute("aria-label", `Screenshot ${current + 1} of ${activeLinks.length}: ${caption}`);
    };

    for (const link of document.querySelectorAll("[data-lightbox]")) {
      link.setAttribute("aria-haspopup", "dialog");
      link.addEventListener("click", (event) => {
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        const panel = link.closest('[role="tabpanel"]');
        activeLinks = panel
          ? [...panel.querySelectorAll("[data-lightbox]")]
          : [...document.querySelectorAll("[data-lightbox]")];
        show(activeLinks.indexOf(link));
        dialog.showModal();
      });
    }

    closeBtn?.addEventListener("click", () => dialog.close());
    prevBtn?.addEventListener("click", () => show(current - 1));
    nextBtn?.addEventListener("click", () => show(current + 1));

    dialog.addEventListener("keydown", (event) => {
      if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
        event.preventDefault();
        show(current + (event.key === "ArrowLeft" ? -1 : 1));
      }
    });

    // Touch swipe navigation for mobile lightbox browsing
    const stage = dialog.querySelector(".lightbox-stage");
    let touchStart = null;
    stage?.addEventListener("touchstart", (event) => {
      touchStart = event.touches.length === 1 ? event.touches[0] : null;
    }, { passive: true });
    stage?.addEventListener("touchcancel", () => { touchStart = null; });
    stage?.addEventListener("touchend", (event) => {
      if (!touchStart || event.touches.length) return;
      const dx = event.changedTouches[0].clientX - touchStart.clientX;
      const dy = event.changedTouches[0].clientY - touchStart.clientY;
      touchStart = null;
      if (Math.abs(dx) > 48 && Math.abs(dx) > 1.5 * Math.abs(dy)) {
        show(current + (dx < 0 ? 1 : -1));
      }
    }, { passive: true });

    // Fallback light-dismiss for browsers without closedby="any" support (e.g. Safari)
    if (!("closedBy" in HTMLDialogElement.prototype)) {
      dialog.addEventListener("click", (event) => {
        if (event.target !== dialog) return;
        const rect = dialog.getBoundingClientRect();
        const isDialogContent =
          rect.top <= event.clientY &&
          event.clientY <= rect.top + rect.height &&
          rect.left <= event.clientX &&
          event.clientX <= rect.left + rect.width;
        if (isDialogContent) return;
        dialog.close();
      });
    }
  }
})();
