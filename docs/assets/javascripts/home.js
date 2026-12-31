(function () {
  "use strict";

  var MOTIONS = ["raster", "shutter", "focus"];
  var MOTION_LABELS = {
    raster: "渲染快门徽标，当前动效：光栅扫描",
    shutter: "渲染快门徽标，当前动效：取景快门",
    focus: "渲染快门徽标，当前动效：脉冲对焦",
  };
  var SONAR_EVENT = "hr:sonar";
  var SECTION_IDS = ["#stage", "#pipeline", "#contracts", "#guard", "#config", "#cta"];

  var motionMedia =
    typeof window.matchMedia === "function"
      ? window.matchMedia("(prefers-reduced-motion: reduce)")
      : null;

  function isReducedMotion() {
    return Boolean(motionMedia && motionMedia.matches);
  }

  function isDark() {
    return Boolean(document.body && document.body.getAttribute("data-md-color-scheme") === "slate");
  }

  function clamp(val, min, max) {
    return val < min ? min : val > max ? max : val;
  }

  function emitSonar(clientX, clientY, strength) {
    document.dispatchEvent(
      new CustomEvent(SONAR_EVENT, {
        detail: {
          clientX: clientX,
          clientY: clientY,
          strength: typeof strength === "number" ? strength : 1,
        },
      })
    );
  }

  function emitSonarFromEvent(el, event, strength) {
    var x = event && typeof event.clientX === "number" ? event.clientX : 0;
    var y = event && typeof event.clientY === "number" ? event.clientY : 0;
    if (!x && !y && el) {
      var rect = el.getBoundingClientRect();
      x = rect.left + rect.width * 0.5;
      y = rect.top + rect.height * 0.5;
    }
    emitSonar(x, y, strength);
  }

  function copyText(text) {
    if (!text) {
      return Promise.reject(new Error("Empty text"));
    }
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text).catch(function () {
        return legacyCopy(text);
      });
    }
    return legacyCopy(text);
  }

  function legacyCopy(text) {
    return new Promise(function (resolve, reject) {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.top = "-9999px";
      ta.style.left = "-9999px";
      document.body.appendChild(ta);
      ta.select();
      try {
        var ok = document.execCommand("copy");
        document.body.removeChild(ta);
        if (ok) resolve();
        else reject(new Error("execCommand failed"));
      } catch (err) {
        document.body.removeChild(ta);
        reject(err);
      }
    });
  }

  function setActiveAttr(el, active) {
    if (!el) return;
    el.classList.toggle("is-active", active);
    if (active) {
      el.setAttribute("data-active", "true");
    } else {
      el.removeAttribute("data-active");
    }
    if (el.hasAttribute("aria-pressed")) {
      el.setAttribute("aria-pressed", active ? "true" : "false");
    }
    if (el.getAttribute("role") === "radio" || el.hasAttribute("aria-checked")) {
      el.setAttribute("aria-checked", active ? "true" : "false");
    }
    if (el.getAttribute("role") === "tab" || el.hasAttribute("aria-selected")) {
      el.setAttribute("aria-selected", active ? "true" : "false");
    }
  }

  function setupCanvasBacking(canvas, hostEl) {
    var rect = (hostEl || canvas).getBoundingClientRect();
    var w = Math.max(1, Math.round(rect.width));
    var h = Math.max(1, Math.round(rect.height));
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var targetW = Math.round(w * dpr);
    var targetH = Math.round(h * dpr);
    if (canvas.width !== targetW || canvas.height !== targetH) {
      canvas.width = targetW;
      canvas.height = targetH;
    }
    return { w: w, h: h, dpr: dpr };
  }

  /* ========================================================================
     1. Theme Change Bus & Canvas Registry
     ======================================================================== */
  var themeListeners = [];
  var motionListeners = [];
  var observersInstalled = false;

  function installGlobalObservers() {
    if (observersInstalled) return;
    observersInstalled = true;

    if (typeof MutationObserver === "function" && document.body) {
      var schemeObserver = new MutationObserver(function (mutations) {
        for (var i = 0; i < mutations.length; i++) {
          if (mutations[i].attributeName === "data-md-color-scheme") {
            for (var j = 0; j < themeListeners.length; j++) {
              themeListeners[j]();
            }
            break;
          }
        }
      });
      schemeObserver.observe(document.body, {
        attributes: true,
        attributeFilter: ["data-md-color-scheme"],
      });
    }

    if (motionMedia) {
      var onMotionChange = function () {
        for (var i = 0; i < motionListeners.length; i++) {
          motionListeners[i]();
        }
      };
      if (typeof motionMedia.addEventListener === "function") {
        motionMedia.addEventListener("change", onMotionChange);
      } else if (typeof motionMedia.addListener === "function") {
        motionMedia.addListener(onMotionChange);
      }
    }
  }

  /* ========================================================================
     2. Hero Magnetic Crosshairs + Optical Glow + Sonar Ripples
     ======================================================================== */
  function initMagneticCanvas(root) {
    var canvas = root.querySelector("[data-hr-magnetic-canvas]");
    if (!canvas) return;
    var shell = canvas.closest(".hr-hero-shell") || canvas.parentElement || root;
    var ctx = canvas.getContext("2d");
    if (!ctx) return;

    var size = setupCanvasBacking(canvas, shell);
    var visible = true;
    var rafId = 0;

    var pointerInside = false;
    var targetX = size.w * 0.5;
    var targetY = size.h * 0.45;
    var smoothX = targetX;
    var smoothY = targetY;
    var glowAlpha = 0;

    var sonars = [];
    var STEP = 64;
    var ARM = 2.5;
    var PULL_RADIUS = 190;
    var GLOW_RADIUS = 240;

    function requestFrame() {
      if (rafId || !visible) return;
      rafId = window.requestAnimationFrame(render);
    }

    function stopFrame() {
      if (rafId) {
        window.cancelAnimationFrame(rafId);
        rafId = 0;
      }
    }

    function render(now) {
      rafId = 0;
      if (!visible) return;

      var reduced = isReducedMotion();
      var dark = isDark();
      var w = size.w;
      var h = size.h;
      var dpr = size.dpr;

      if (reduced) {
        smoothX = targetX;
        smoothY = targetY;
        glowAlpha = 0;
        sonars.length = 0;
      } else {
        smoothX += (targetX - smoothX) * 0.14;
        smoothY += (targetY - smoothY) * 0.14;
        var targetGlow = pointerInside ? 1 : 0;
        glowAlpha += (targetGlow - glowAlpha) * 0.12;
      }

      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);

      // Subtle optical cobalt glow under cursor
      if (!reduced && glowAlpha > 0.01) {
        var grad = ctx.createRadialGradient(smoothX, smoothY, 0, smoothX, smoothY, GLOW_RADIUS);
        if (dark) {
          grad.addColorStop(0, "rgba(91, 140, 255, " + (0.14 * glowAlpha).toFixed(4) + ")");
          grad.addColorStop(0.55, "rgba(91, 140, 255, " + (0.05 * glowAlpha).toFixed(4) + ")");
          grad.addColorStop(1, "rgba(91, 140, 255, 0)");
        } else {
          grad.addColorStop(0, "rgba(52, 81, 178, " + (0.09 * glowAlpha).toFixed(4) + ")");
          grad.addColorStop(0.55, "rgba(52, 81, 178, " + (0.035 * glowAlpha).toFixed(4) + ")");
          grad.addColorStop(1, "rgba(52, 81, 178, 0)");
        }
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, w, h);
      }

      // Prune finished sonars
      var activeSonars = [];
      for (var s = 0; s < sonars.length; s++) {
        var sn = sonars[s];
        var elapsed = Math.max(0, now - sn.start);
        if (elapsed < sn.duration) {
          var t = elapsed / sn.duration;
          var ease = 1 - Math.pow(1 - t, 3);
          sn.radius = Math.max(0.5, ease * sn.maxRadius);
          sn.alpha = (1 - t) * 0.62 * sn.strength;
          activeSonars.push(sn);
        }
      }
      sonars = activeSonars;

      // Draw expanding dual-ring cobalt sonar ripples
      ctx.lineWidth = 1.25;
      for (var k = 0; k < sonars.length; k++) {
        var ring = sonars[k];
        if (ring.radius <= 0.5) continue;
        var rgb = dark ? "91, 140, 255" : "52, 81, 178";
        ctx.strokeStyle = "rgba(" + rgb + ", " + ring.alpha.toFixed(3) + ")";
        ctx.beginPath();
        ctx.arc(ring.x, ring.y, ring.radius, 0, Math.PI * 2);
        ctx.stroke();

        var innerR = ring.radius * 0.72;
        if (innerR > 4) {
          ctx.strokeStyle = "rgba(" + rgb + ", " + (ring.alpha * 0.52).toFixed(3) + ")";
          ctx.beginPath();
          ctx.arc(ring.x, ring.y, innerR, 0, Math.PI * 2);
          ctx.stroke();
        }
      }

      // Draw 64px grid of 5px registration crosshairs
      var offsetX = (w % STEP) * 0.5 || STEP * 0.5;
      var offsetY = 32;
      var baseAlpha = dark ? 0.14 : 0.12;
      var baseRgb = dark ? "203, 213, 225" : "30, 41, 59";
      var accentRgb = dark ? "91, 140, 255" : "52, 81, 178";

      ctx.lineWidth = 1;
      for (var gx = offsetX; gx < w; gx += STEP) {
        for (var gy = offsetY; gy < h; gy += STEP) {
          var drawX = gx;
          var drawY = gy;
          var cobaltMix = 0;

          if (!reduced && glowAlpha > 0.01) {
            var dx = smoothX - gx;
            var dy = smoothY - gy;
            var dist = Math.hypot(dx, dy);
            if (dist < PULL_RADIUS && dist > 0.001) {
              var falloff = 1 - dist / PULL_RADIUS;
              var pull = falloff * falloff * 11 * glowAlpha;
              drawX += (dx / dist) * pull;
              drawY += (dy / dist) * pull;
              cobaltMix = Math.max(cobaltMix, falloff * glowAlpha);
            }
          }

          if (!reduced && sonars.length) {
            for (var r = 0; r < sonars.length; r++) {
              var sr = sonars[r];
              var sdx = gx - sr.x;
              var sdy = gy - sr.y;
              var sdist = Math.hypot(sdx, sdy);
              var band = 58;
              var delta = Math.abs(sdist - sr.radius);
              if (delta < band && sdist > 0.001) {
                var wave = (1 - delta / band) * Math.sin((1 - delta / band) * Math.PI);
                var push = wave * 7 * (sr.alpha / 0.62);
                drawX += (sdx / sdist) * push;
                drawY += (sdy / sdist) * push;
                cobaltMix = Math.max(cobaltMix, wave * 0.9);
              }
            }
          }

          var px = Math.round(drawX) + 0.5;
          var py = Math.round(drawY) + 0.5;

          if (cobaltMix > 0.03) {
            var a = baseAlpha + cobaltMix * (dark ? 0.68 : 0.62);
            ctx.strokeStyle = "rgba(" + accentRgb + ", " + clamp(a, 0, 0.92).toFixed(3) + ")";
          } else {
            ctx.strokeStyle = "rgba(" + baseRgb + ", " + baseAlpha.toFixed(3) + ")";
          }

          ctx.beginPath();
          ctx.moveTo(px - ARM, py);
          ctx.lineTo(px + ARM, py);
          ctx.moveTo(px, py - ARM);
          ctx.lineTo(px, py + ARM);
          ctx.stroke();
        }
      }

      if (!reduced) {
        var settled =
          !pointerInside &&
          glowAlpha < 0.01 &&
          Math.abs(targetX - smoothX) < 0.25 &&
          Math.abs(targetY - smoothY) < 0.25 &&
          sonars.length === 0;
        if (!settled) {
          requestFrame();
        }
      }
    }

    shell.addEventListener(
      "pointermove",
      function (e) {
        var rect = shell.getBoundingClientRect();
        targetX = e.clientX - rect.left;
        targetY = e.clientY - rect.top;
        pointerInside = true;
        if (!isReducedMotion()) {
          requestFrame();
        }
      },
      { passive: true }
    );

    shell.addEventListener(
      "pointerleave",
      function () {
        pointerInside = false;
        if (!isReducedMotion()) {
          requestFrame();
        }
      },
      { passive: true }
    );

    document.addEventListener(SONAR_EVENT, function (e) {
      if (!document.body.contains(canvas) || isReducedMotion() || !visible) return;
      var detail = e.detail || {};
      var rect = canvas.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      sonars.push({
        x: detail.clientX - rect.left,
        y: detail.clientY - rect.top,
        start: performance.now(),
        duration: 920,
        maxRadius: 300 * (detail.strength || 1),
        strength: clamp(detail.strength || 1, 0.4, 1.5),
        radius: 0,
        alpha: 0.6,
      });
      if (sonars.length > 6) {
        sonars.shift();
      }
      requestFrame();
    });

    if (typeof ResizeObserver === "function") {
      var ro = new ResizeObserver(function () {
        size = setupCanvasBacking(canvas, shell);
        render(performance.now());
      });
      ro.observe(shell);
    }

    if (typeof IntersectionObserver === "function") {
      var io = new IntersectionObserver(
        function (entries) {
          for (var i = 0; i < entries.length; i++) {
            visible = entries[i].isIntersecting;
            if (visible) {
              render(performance.now());
            } else {
              stopFrame();
            }
          }
        },
        { threshold: 0.01 }
      );
      io.observe(shell);
    }

    themeListeners.push(function () {
      if (visible) render(performance.now());
    });
    motionListeners.push(function () {
      if (isReducedMotion()) stopFrame();
      if (visible) render(performance.now());
    });

    render(performance.now());
  }

  /* ========================================================================
     3. Global Vernier Scroll Caliper
     ======================================================================== */
  function initVernierRail(root) {
    var rail = root.querySelector(".hr-vernier-rail") || document.querySelector(".hr-vernier-rail");
    if (!rail) return;

    var fill = rail.querySelector("[data-hr-vernier-fill]");
    var needle = rail.querySelector("[data-hr-vernier-needle]");
    var readout = rail.querySelector("[data-hr-vernier-readout]");
    var jumpEls = Array.prototype.slice.call(rail.querySelectorAll("[data-hr-jump]"));

    var sections = [];
    for (var i = 0; i < SECTION_IDS.length; i++) {
      var target = document.querySelector(SECTION_IDS[i]);
      if (target) {
        sections.push({ id: SECTION_IDS[i], el: target });
      }
    }

    var scheduled = false;

    function getJumpTarget(el) {
      return el.getAttribute("data-hr-jump") || el.getAttribute("href") || "";
    }

    function updateVernier() {
      scheduled = false;
      var docEl = document.documentElement;
      var maxScroll = Math.max(1, docEl.scrollHeight - window.innerHeight);
      var scrollY = window.scrollY || window.pageYOffset || 0;
      var progress = clamp(scrollY / maxScroll, 0, 1);

      if (fill) {
        fill.style.transform = "scaleY(" + progress.toFixed(4) + ")";
      }
      if (needle) {
        needle.style.top = (6 + progress * 88).toFixed(2) + "%";
      }
      if (readout) {
        var tick = clamp(Math.round(progress * 99), 0, 99);
        readout.textContent = String(tick).padStart(2, "0");
      }

      if (sections.length && jumpEls.length) {
        var activeId = sections[0].id;
        var nearBottom = scrollY + window.innerHeight >= docEl.scrollHeight - 40;
        if (nearBottom) {
          activeId = sections[sections.length - 1].id;
        } else {
          var focusLine = window.innerHeight * 0.36;
          for (var s = 0; s < sections.length; s++) {
            var rect = sections[s].el.getBoundingClientRect();
            if (rect.top <= focusLine) {
              activeId = sections[s].id;
            }
          }
        }

        for (var j = 0; j < jumpEls.length; j++) {
          var btn = jumpEls[j];
          var match = getJumpTarget(btn) === activeId;
          btn.classList.toggle("is-active", match);
          if (match) {
            btn.setAttribute("data-active", "true");
            btn.setAttribute("aria-current", "true");
          } else {
            btn.removeAttribute("data-active");
            btn.removeAttribute("aria-current");
          }
        }
      }
    }

    function scheduleUpdate() {
      if (scheduled) return;
      scheduled = true;
      window.requestAnimationFrame(updateVernier);
    }

    for (var j = 0; j < jumpEls.length; j++) {
      (function (btn) {
        btn.addEventListener("click", function (e) {
          var sel = getJumpTarget(btn);
          if (!sel) return;
          var targetEl = document.querySelector(sel);
          if (!targetEl) return;
          e.preventDefault();
          targetEl.scrollIntoView({
            behavior: isReducedMotion() ? "auto" : "smooth",
            block: "start",
          });
          emitSonarFromEvent(btn, e, 0.75);
        });
      })(jumpEls[j]);
    }

    window.addEventListener("scroll", scheduleUpdate, { passive: true });
    window.addEventListener("resize", scheduleUpdate, { passive: true });
    if (typeof ResizeObserver === "function" && document.body) {
      var ro = new ResizeObserver(scheduleUpdate);
      ro.observe(document.body);
    }
    updateVernier();
  }

  /* ========================================================================
     4. Hero Emblem, Copy Buttons, 5-Card Fan Deck & Takumi Measure Pin
     ======================================================================== */
  function initHeroInteractions(root) {
    // Emblem cycler
    var emblemBtn = root.querySelector(".hr-emblem-btn");
    var emblemSvg = root.querySelector(".hr-emblem-svg");
    if (emblemBtn) {
      var initialMotion =
        emblemBtn.getAttribute("data-motion") ||
        (emblemSvg && emblemSvg.getAttribute("data-motion")) ||
        "raster";
      emblemBtn.setAttribute("data-motion", initialMotion);
      if (emblemSvg) emblemSvg.setAttribute("data-motion", initialMotion);

      emblemBtn.addEventListener("click", function (e) {
        var current =
          emblemBtn.getAttribute("data-motion") ||
          (emblemSvg && emblemSvg.getAttribute("data-motion")) ||
          "raster";
        var next = MOTIONS[(MOTIONS.indexOf(current) + 1) % MOTIONS.length];
        emblemBtn.setAttribute("data-motion", next);
        if (emblemSvg) emblemSvg.setAttribute("data-motion", next);
        emblemBtn.setAttribute("aria-label", MOTION_LABELS[next] || next);
        emitSonarFromEvent(emblemBtn, e, 0.9);
      });
    }

    // Toast helper
    var toastAgent = root.querySelector("[data-hr-toast-agent]");
    var toastMsg = root.querySelector("[data-hr-toast-msg]");
    function setToast(agent, msg) {
      if (toastAgent) toastAgent.textContent = agent ? agent + " ›" : "";
      if (toastMsg) toastMsg.textContent = msg || "";
    }

    // 5-Card Fan Deck
    var fanDeck = root.querySelector("[data-hr-fan-cards]") || root.querySelector(".hr-fan-cards");
    var cards = Array.prototype.slice.call(root.querySelectorAll(".hr-fan-card"));
    var segBtns = Array.prototype.slice.call(root.querySelectorAll(".hr-seg-btn"));
    var segIndicator = root.querySelector(".hr-seg-indicator");

    var initialIdx = 0;
    var hasFront = false;
    for (var c = 0; c < cards.length; c++) {
      if (cards[c].getAttribute("data-slot") === "0") {
        initialIdx = c;
        hasFront = true;
        break;
      }
    }
    if (!hasFront && cards.length >= 3) {
      initialIdx = 2;
    }
    var activeIndex = initialIdx;

    function updateSegIndicator() {
      var activeBtn = segBtns[activeIndex];
      if (!activeBtn || !segIndicator) return;
      segIndicator.style.width = activeBtn.offsetWidth + "px";
      segIndicator.style.transform = "translate3d(" + activeBtn.offsetLeft + "px, 0, 0)";
    }

    function syncActiveToast() {
      var activeCard = cards[activeIndex];
      if (!activeCard) return;
      var agent = activeCard.getAttribute("data-toast-agent") || "Takumi";
      var msg = activeCard.getAttribute("data-toast-msg") || "";
      setToast(agent, msg);
    }

    function setPeekState(card, peeking) {
      card.setAttribute("data-peek", peeking ? "true" : "false");
      var peekBtn = card.querySelector("[data-hr-peek-btn]");
      if (peekBtn) {
        peekBtn.setAttribute("aria-pressed", peeking ? "true" : "false");
        var labelEl = peekBtn.querySelector("[data-hr-peek-label]");
        if (labelEl) {
          labelEl.textContent = peeking ? "返回预览" : "</> 源码";
        } else {
          peekBtn.textContent = peeking ? "返回预览" : "</> 源码";
        }
      }
    }

    function selectCard(nextIndex) {
      var total = cards.length;
      if (!total) return;
      activeIndex = ((nextIndex % total) + total) % total;

      var half = Math.floor(total / 2);
      var offset = total + half;

      for (var i = 0; i < total; i++) {
        var card = cards[i];
        var slot = ((i - activeIndex + offset) % total) - half;
        var isFront = slot === 0;
        card.setAttribute("data-slot", String(slot));
        card.setAttribute("aria-hidden", isFront ? "false" : "true");

        if (!isFront) {
          setPeekState(card, false);
          card.style.setProperty("--rx", "0deg");
          card.style.setProperty("--ry", "0deg");
        }

        var focusables = card.querySelectorAll("a, button");
        for (var f = 0; f < focusables.length; f++) {
          focusables[f].tabIndex = isFront ? 0 : -1;
        }
      }

      for (var b = 0; b < segBtns.length; b++) {
        setActiveAttr(segBtns[b], b === activeIndex);
      }

      updateSegIndicator();
      syncActiveToast();
    }

    // Card click, tilt, glare & source peek
    for (var i = 0; i < cards.length; i++) {
      (function (card, idx) {
        card.addEventListener("click", function (e) {
          if (e.target.closest("[data-hr-peek-btn]")) return;
          var slot = Number(card.getAttribute("data-slot") || "0");
          if (slot !== 0) {
            e.preventDefault();
            selectCard(idx);
            emitSonarFromEvent(card, e, 0.9);
          } else if (!e.target.closest("a, button, [data-hr-measure-canvas]")) {
            emitSonarFromEvent(card, e, 0.65);
          }
        });

        card.addEventListener(
          "pointermove",
          function (e) {
            if (isReducedMotion()) return;
            if (card.getAttribute("data-slot") !== "0") return;
            if (fanDeck && fanDeck.getAttribute("data-dragging") === "true") return;
            var rect = card.getBoundingClientRect();
            if (!rect.width || !rect.height) return;
            var nx = clamp((e.clientX - rect.left) / rect.width, 0, 1);
            var ny = clamp((e.clientY - rect.top) / rect.height, 0, 1);
            card.style.setProperty("--rx", ((0.5 - ny) * 7).toFixed(2) + "deg");
            card.style.setProperty("--ry", ((nx - 0.5) * 9).toFixed(2) + "deg");
            card.style.setProperty("--gx", (nx * 100).toFixed(1) + "%");
            card.style.setProperty("--gy", (ny * 100).toFixed(1) + "%");
          },
          { passive: true }
        );

        card.addEventListener("pointerleave", function () {
          card.style.setProperty("--rx", "0deg");
          card.style.setProperty("--ry", "0deg");
        });

        var peekBtn = card.querySelector("[data-hr-peek-btn]");
        if (peekBtn) {
          peekBtn.addEventListener("click", function (e) {
            e.stopPropagation();
            if (card.getAttribute("data-slot") !== "0") return;
            var nextPeek = card.getAttribute("data-peek") !== "true";
            setPeekState(card, nextPeek);
            emitSonarFromEvent(peekBtn, e, 0.7);
          });
        }
      })(cards[i], i);
    }

    // Segmented controls
    for (var s = 0; s < segBtns.length; s++) {
      (function (btn, idx) {
        btn.addEventListener("click", function (e) {
          selectCard(idx);
          emitSonarFromEvent(btn, e, 0.85);
        });
        btn.addEventListener("keydown", function (e) {
          if (e.key === "ArrowRight") {
            e.preventDefault();
            var next = (idx + 1) % segBtns.length;
            selectCard(next);
            segBtns[next].focus();
          } else if (e.key === "ArrowLeft") {
            e.preventDefault();
            var prev = (idx - 1 + segBtns.length) % segBtns.length;
            selectCard(prev);
            segBtns[prev].focus();
          }
        });
      })(segBtns[s], s);
    }

    // Horizontal pointer drag physics on fan deck
    if (fanDeck) {
      var dragState = {
        down: false,
        dragging: false,
        pointerId: -1,
        startX: 0,
        startY: 0,
        dx: 0,
        suppressClick: false,
      };

      fanDeck.addEventListener(
        "click",
        function (e) {
          if (dragState.suppressClick) {
            e.preventDefault();
            e.stopPropagation();
            dragState.suppressClick = false;
          }
        },
        true
      );

      fanDeck.addEventListener("pointerdown", function (e) {
        if (e.button !== 0) return;
        if (e.target.closest("[data-hr-measure-canvas]")) return;
        dragState.down = true;
        dragState.dragging = false;
        dragState.pointerId = e.pointerId;
        dragState.startX = e.clientX;
        dragState.startY = e.clientY;
        dragState.dx = 0;
      });

      fanDeck.addEventListener("pointermove", function (e) {
        if (!dragState.down || e.pointerId !== dragState.pointerId) return;
        var dx = e.clientX - dragState.startX;
        var dy = e.clientY - dragState.startY;
        dragState.dx = dx;

        if (!dragState.dragging) {
          if (Math.abs(dy) > 12 && Math.abs(dy) > Math.abs(dx)) {
            dragState.down = false;
            return;
          }
          if (Math.abs(dx) > 8) {
            dragState.dragging = true;
            fanDeck.setAttribute("data-dragging", "true");
            try {
              fanDeck.setPointerCapture(dragState.pointerId);
            } catch (_err) {
              // ignore pointer capture failure
            }
          }
        }

        if (dragState.dragging) {
          var clamped = Math.max(-140, Math.min(140, dx));
          fanDeck.style.setProperty("--drag", clamped.toFixed(1));
        }
      });

      var endDrag = function (e) {
        if (!dragState.down || e.pointerId !== dragState.pointerId) return;
        dragState.down = false;
        if (dragState.dragging) {
          dragState.dragging = false;
          dragState.suppressClick = true;
          window.setTimeout(function () {
            dragState.suppressClick = false;
          }, 0);
          fanDeck.setAttribute("data-dragging", "false");
          fanDeck.style.setProperty("--drag", "0");
          if (dragState.dx < -55) {
            selectCard(activeIndex + 1);
            emitSonarFromEvent(fanDeck, e, 0.8);
          } else if (dragState.dx > 55) {
            selectCard(activeIndex - 1);
            emitSonarFromEvent(fanDeck, e, 0.8);
          }
        }
      };

      fanDeck.addEventListener("pointerup", endDrag);
      fanDeck.addEventListener("pointercancel", endDrag);
    }

    // Takumi Playable Measure Pin
    var measureCanvas = root.querySelector("[data-hr-measure-canvas]");
    var measurePin = root.querySelector("[data-hr-measure-pin]");
    var measureNote = root.querySelector("[data-hr-measure-note]");
    var measureReadout = root.querySelector("[data-hr-measure-readout]");
    if (measureCanvas && measurePin && measureNote && measureReadout) {
      var scrubbingMeasure = false;

      var updateMeasurePin = function (clientX, clientY) {
        var parentCard = measureCanvas.closest(".hr-fan-card");
        if (parentCard && parentCard.getAttribute("data-slot") !== "0") {
          return false;
        }
        var rect = measureCanvas.getBoundingClientRect();
        if (!rect.width || !rect.height) return false;
        var rawX = Math.round(clientX - rect.left);
        var rawY = Math.round(clientY - rect.top);
        var x = clamp(rawX, 28, Math.round(rect.width - 28));
        var y = clamp(rawY, 32, Math.round(rect.height - 20));

        var xRatio = x / rect.width;
        var yRatio = y / rect.height;
        var zone = "主内容网格 · 348×124";
        var flipLeft = xRatio > 0.56;
        if (yRatio < 0.31) {
          zone = "顶栏容器 · 508×42";
        } else if (xRatio < 0.33) {
          zone = "侧栏导航 · 148×124";
        }

        measurePin.style.left = ((x / rect.width) * 100).toFixed(1) + "%";
        measurePin.style.top = ((y / rect.height) * 100).toFixed(1) + "%";
        measurePin.setAttribute("data-flip", flipLeft ? "true" : "false");
        measureNote.textContent = zone;

        measureReadout.textContent = "measure (" + x + ", " + y + ")";
        var toastText = "lease_api().measure_html() -> (" + x + ", " + y + ") · " + zone;
        if (parentCard) {
          parentCard.setAttribute("data-toast-msg", toastText);
        }
        setToast("Takumi", toastText);
        return true;
      };

      measureCanvas.addEventListener("pointerdown", function (e) {
        if (e.button !== 0) return;
        if (updateMeasurePin(e.clientX, e.clientY)) {
          scrubbingMeasure = true;
          emitSonarFromEvent(measureCanvas, e, 0.85);
        }
      });

      measureCanvas.addEventListener(
        "pointermove",
        function (e) {
          if (!scrubbingMeasure) return;
          updateMeasurePin(e.clientX, e.clientY);
        },
        { passive: true }
      );

      var stopScrub = function () {
        scrubbingMeasure = false;
      };
      measureCanvas.addEventListener("pointerup", stopScrub);
      measureCanvas.addEventListener("pointercancel", stopScrub);
      measureCanvas.addEventListener("click", function (e) {
        if (updateMeasurePin(e.clientX, e.clientY)) {
          emitSonarFromEvent(measureCanvas, e, 0.85);
        }
      });
    }

    // Copy buttons (Hero .hr-cmd-copy + Composer [data-hr-copy-target="uv|yaml"])
    var copyBtns = Array.prototype.slice.call(
      root.querySelectorAll(".hr-cmd-copy, [data-hr-copy-target]")
    );
    var copyTimers = new WeakMap();
    var origCopyLabels = new WeakMap();

    function getCopyLabelEl(btn) {
      return (
        btn.querySelector(".hr-cmd-copy__label") ||
        btn.querySelector(".hr-yaml-copy__label") ||
        btn.querySelector("[data-hr-copy-label]") ||
        btn.querySelector("span:not(.hr-icon)")
      );
    }

    function readCopySource(btn) {
      var targetAttr = btn.getAttribute("data-hr-copy-target");
      if (targetAttr === "uv") {
        var uvEl = root.querySelector("[data-hr-composed-uv]");
        return uvEl && uvEl.textContent ? uvEl.textContent.trim() : "";
      }
      if (targetAttr === "yaml") {
        var yamlEl = root.querySelector("[data-hr-composed-yaml]");
        return yamlEl && yamlEl.textContent ? yamlEl.textContent.trim() : "";
      }
      if (targetAttr) {
        var targetEl =
          root.querySelector(targetAttr) ||
          document.querySelector(targetAttr) ||
          document.getElementById(targetAttr);
        if (targetEl && targetEl.textContent) {
          return targetEl.textContent.trim();
        }
      }
      var inlineCopy = btn.getAttribute("data-hr-copy-text") || btn.getAttribute("data-copy");
      if (inlineCopy) return inlineCopy.trim();

      var cmdGroup = btn.closest(".hr-cmd, .hr-cmd-pill, .hr-composer-cmd-bar");
      var cmdEl =
        (cmdGroup && cmdGroup.querySelector("[data-hr-cmd-text], [data-hr-composed-uv], code, pre")) ||
        root.querySelector("[data-hr-cmd-text]");
      return cmdEl && cmdEl.textContent ? cmdEl.textContent.trim() : "";
    }

    for (var cb = 0; cb < copyBtns.length; cb++) {
      (function (btn) {
        var labelEl = getCopyLabelEl(btn);
        origCopyLabels.set(btn, (labelEl ? labelEl.textContent : btn.textContent).trim() || "复制");

        btn.addEventListener("click", function (e) {
          var text = readCopySource(btn);
          if (!text) return;
          emitSonarFromEvent(btn, e, 0.95);

          copyText(text).then(function () {
            btn.setAttribute("data-copied", "true");
            var targetLabel = getCopyLabelEl(btn);
            if (targetLabel) {
              targetLabel.textContent = "已复制";
            } else {
              btn.textContent = "已复制";
            }

            if (btn.classList.contains("hr-cmd-copy") && !btn.hasAttribute("data-hr-copy-target")) {
              setToast("uv", "Copied `" + text + "` to clipboard");
            }

            var prevTimer = copyTimers.get(btn);
            if (prevTimer) window.clearTimeout(prevTimer);
            var nextTimer = window.setTimeout(function () {
              btn.setAttribute("data-copied", "false");
              var orig = origCopyLabels.get(btn) || "复制";
              var lbl = getCopyLabelEl(btn);
              if (lbl) lbl.textContent = orig;
              else btn.textContent = orig;
              if (btn.classList.contains("hr-cmd-copy") && !btn.hasAttribute("data-hr-copy-target")) {
                syncActiveToast();
              }
            }, 1600);
            copyTimers.set(btn, nextTimer);
          });
        });
      })(copyBtns[cb]);
    }

    if (typeof ResizeObserver === "function" && segBtns.length) {
      var segBar = segBtns[0].parentElement;
      if (segBar) {
        var segRo = new ResizeObserver(updateSegIndicator);
        segRo.observe(segBar);
      }
    }
    window.addEventListener("resize", updateSegIndicator, { passive: true });
    selectCard(activeIndex);
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(updateSegIndicator);
    }
  }

  /* ========================================================================
     5. Chapter 2: Two-Stage Pipeline Workbench + Optical Fiber Canvas
     ======================================================================== */
  var PIPE_INPUT_DATA = {
    markdown: {
      method: "prepare_markdown()",
      file: "release_021.md · 输入源码",
      stage: "Markdown + Pygments",
      source:
        "# v0.2.1 发布速览\n" +
        "设置 `html.markdown_theme` 为 dark，正文与代码同步切换到深色。\n\n" +
        "```python\n" +
        "await renderer.rasterize_prepared(ir)\n" +
        "```",
      offsets: "base_tag @0..38 · body @42..1248",
      assets: "0 external · Pygments inline CSS",
      summary: 'PreparedHtml(source="markdown", frozen=True, parse_calls=1)',
      local: false,
      js: false,
      net: false,
    },
    template: {
      method: "prepare_template()",
      file: "templates/status.html.j2 · 输入模板",
      stage: "Jinja2 + LocalAccessPolicy",
      source:
        '<style>{% include "panel.css" %}</style>\n' +
        '<section class="status-card">\n' +
        "  <h3>{{ service.name }} · ONLINE</h3>\n" +
        '  <img src="assets/badge.png" />\n' +
        "</section>",
      offsets: "TemplateRef('templates') · include @128..364",
      assets: "2 local (badge.png, NotoSansSC.woff2) · allowed_paths ✓",
      summary: 'PreparedHtml(source="template", requires=LOCAL_RESOURCE)',
      local: true,
      js: false,
      net: false,
    },
    math: {
      method: "prepare_markdown(math=True)",
      file: "gaussian_math.md · 输入公式文档",
      stage: "Arithmatex + KaTeX",
      source:
        "### 高斯积分与频谱密度\n\n" +
        "$$\\int_{-\\infty}^{+\\infty} e^{-ax^2}\\,\\mathrm{d}x = \\sqrt{\\pi / a}$$\n\n" +
        "离线注入 KaTeX 字体与渲染脚本。",
      offsets: "katex.css @48..310 · katex.js @312..980",
      assets: "12 offline KaTeX assets · math=True",
      summary: 'PreparedHtml(source="markdown", requires=JAVASCRIPT)',
      local: false,
      js: true,
      net: false,
    },
  };

  var PIPE_EXEC_DATA = {
    "takumi-mobile": {
      target: "Takumi · 420px @ 2x",
      layout: "compact",
      pill: "2.0x PNG",
      meta: 'RenderedImage(840×560, "image/png") · 0 次二次 HTML 解析',
    },
    "takumi-wide": {
      target: "Takumi · 960px @ 2x",
      layout: "wide",
      pill: "2.0x PNG",
      meta: 'RenderedImage(1920×760, "image/png") · 0 次二次 HTML 解析',
    },
    playwright: {
      target: "Playwright · 远程浏览器 @ 2x",
      layout: "wide",
      pill: "KaTeX + CDP",
      meta: 'RenderedImage(1920×1080, "image/png") · 完整 DOM + KaTeX 已执行',
    },
  };

  var PIPE_FRAME_TITLES = {
    markdown: {
      compact: "release_021.png · 840 × 560",
      wide: "release_board.png · 1920 × 720",
    },
    template: {
      compact: "status_card.png · 840 × 620",
      wide: "status_panel.png · 1920 × 840",
    },
    math: {
      compact: "gaussian_math.png · 840 × 480",
      wide: "gaussian_math.png · 1600 × 680",
    },
  };

  function initPipelineWorkbench(root) {
    var section = root.querySelector("#pipeline");
    if (!section) return;

    var grid = section.querySelector("[data-hr-pipe-grid]");
    var inputBtns = Array.prototype.slice.call(
      section.querySelectorAll("[data-hr-pipe-input], [data-pipe-input]")
    );
    var execBtns = Array.prototype.slice.call(
      section.querySelectorAll("[data-hr-pipe-exec], [data-pipe-exec]")
    );
    var methodEl = section.querySelector("[data-hr-pipe-method]");
    var irFileEl = section.querySelector("[data-hr-ir-file]");
    var irStageEl = section.querySelector("[data-hr-ir-stage]");
    var irSourceEl = section.querySelector("[data-hr-ir-source]");
    var offsetsEl = section.querySelector("[data-hr-ir-offsets]");
    var assetsEl = section.querySelector("[data-hr-ir-assets]");
    var summaryEl = section.querySelector("[data-hr-ir-summary]");
    var reqLocal = section.querySelector('[data-req="local"]');
    var reqJs = section.querySelector('[data-req="js"]');
    var reqNet = section.querySelector('[data-req="net"]');
    var targetEl = section.querySelector("[data-hr-pipe-target]");
    var execOkEl = section.querySelector("[data-hr-exec-ok]");
    var execFrameEl = section.querySelector("[data-hr-exec-frame]");
    var execCards = execFrameEl
      ? Array.prototype.slice.call(execFrameEl.querySelectorAll("[data-exec-card]"))
      : [];
    var execFrameTitleEl = section.querySelector("[data-hr-exec-frame-title]");
    var execFramePillEl = section.querySelector("[data-hr-exec-frame-pill]");
    var execMetaEl = section.querySelector("[data-hr-exec-meta]");
    var execGuardEl = section.querySelector("[data-hr-exec-guard]");
    var switchPwBtn = section.querySelector("[data-hr-switch-playwright]");
    var canvas = section.querySelector("[data-hr-pipeline-canvas]");

    function getInputKey(btn) {
      return btn.getAttribute("data-hr-pipe-input") || btn.getAttribute("data-pipe-input") || "markdown";
    }
    function getExecKey(btn) {
      return btn.getAttribute("data-hr-pipe-exec") || btn.getAttribute("data-pipe-exec") || "takumi-mobile";
    }

    var pipeInput = "markdown";
    for (var i = 0; i < inputBtns.length; i++) {
      if (
        inputBtns[i].classList.contains("is-active") ||
        inputBtns[i].getAttribute("aria-pressed") === "true" ||
        inputBtns[i].getAttribute("data-active") === "true"
      ) {
        pipeInput = getInputKey(inputBtns[i]);
        break;
      }
    }

    var pipeExec = "takumi-mobile";
    for (var j = 0; j < execBtns.length; j++) {
      if (
        execBtns[j].classList.contains("is-active") ||
        execBtns[j].getAttribute("aria-pressed") === "true" ||
        execBtns[j].getAttribute("data-active") === "true"
      ) {
        pipeExec = getExecKey(execBtns[j]);
        break;
      }
    }

    var isBlocked = false;
    var redrawCanvas = function () {};

    function setReqPill(pill, active) {
      if (!pill) return;
      pill.classList.toggle("is-active", active);
      pill.setAttribute("data-active", active ? "true" : "false");
    }

    function updatePipeline() {
      var meta = PIPE_INPUT_DATA[pipeInput] || PIPE_INPUT_DATA.markdown;
      var execMeta = PIPE_EXEC_DATA[pipeExec] || PIPE_EXEC_DATA["takumi-mobile"];
      isBlocked = pipeInput === "math" && pipeExec.indexOf("takumi") === 0;

      for (var a = 0; a < inputBtns.length; a++) {
        setActiveAttr(inputBtns[a], getInputKey(inputBtns[a]) === pipeInput);
      }
      for (var b = 0; b < execBtns.length; b++) {
        setActiveAttr(execBtns[b], getExecKey(execBtns[b]) === pipeExec);
      }

      if (methodEl) methodEl.textContent = meta.method;
      if (irFileEl) irFileEl.textContent = meta.file;
      if (irStageEl) irStageEl.textContent = meta.stage;
      if (irSourceEl) irSourceEl.textContent = meta.source;
      if (offsetsEl) offsetsEl.textContent = meta.offsets;
      if (assetsEl) assetsEl.textContent = meta.assets;
      if (summaryEl) summaryEl.textContent = meta.summary;

      setReqPill(reqLocal, meta.local);
      setReqPill(reqJs, meta.js);
      setReqPill(reqNet, meta.net);

      if (targetEl) {
        targetEl.textContent = execMeta.target;
      }
      if (execFrameEl) {
        var layout = pipeExec === "takumi-mobile" ? "compact" : "wide";
        execFrameEl.setAttribute("data-pipe-view", pipeInput);
        execFrameEl.setAttribute("data-pipe-layout", layout);
        execFrameEl.style.removeProperty("max-width");
        execFrameEl.style.removeProperty("width");
      }
      for (var c = 0; c < execCards.length; c++) {
        var hideCard = execCards[c].getAttribute("data-exec-card") !== pipeInput;
        execCards[c].hidden = hideCard;
        execCards[c].style.display = hideCard ? "none" : "";
      }
      if (execFrameTitleEl) {
        var titlePair = PIPE_FRAME_TITLES[pipeInput] || PIPE_FRAME_TITLES.markdown;
        execFrameTitleEl.textContent =
          pipeExec === "takumi-mobile" ? titlePair.compact : titlePair.wide;
      }
      if (execFramePillEl) {
        execFramePillEl.textContent =
          pipeExec === "playwright"
            ? pipeInput === "math"
              ? "KaTeX + CDP"
              : "2.0x PNG · CDP"
            : execMeta.pill;
      }
      if (execMetaEl) {
        execMetaEl.textContent = execMeta.meta;
      }

      if (grid) {
        grid.setAttribute("data-pipe-state", isBlocked ? "blocked" : "ok");
      }
      if (execOkEl) {
        execOkEl.hidden = isBlocked;
        execOkEl.style.display = isBlocked ? "none" : "";
        execOkEl.setAttribute("aria-hidden", isBlocked ? "true" : "false");
      }
      if (execGuardEl) {
        execGuardEl.hidden = !isBlocked;
        execGuardEl.style.display = isBlocked ? "" : "none";
        execGuardEl.setAttribute("aria-hidden", isBlocked ? "false" : "true");
      }

      redrawCanvas();
    }

    for (var ii = 0; ii < inputBtns.length; ii++) {
      (function (btn) {
        btn.addEventListener("click", function (e) {
          pipeInput = getInputKey(btn);
          updatePipeline();
          emitSonarFromEvent(btn, e, 0.7);
        });
      })(inputBtns[ii]);
    }

    for (var ee = 0; ee < execBtns.length; ee++) {
      (function (btn) {
        btn.addEventListener("click", function (e) {
          pipeExec = getExecKey(btn);
          updatePipeline();
          emitSonarFromEvent(btn, e, 0.7);
        });
      })(execBtns[ee]);
    }

    if (switchPwBtn) {
      switchPwBtn.addEventListener("click", function (e) {
        pipeExec = "playwright";
        updatePipeline();
        emitSonarFromEvent(switchPwBtn, e, 0.9);
      });
    }

    // Pipeline optical fiber canvas
    if (canvas) {
      var host = canvas.parentElement || grid || section;
      var ctx = canvas.getContext("2d");
      if (ctx) {
        var size = setupCanvasBacking(canvas, host);
        var visible = true;
        var rafId = 0;
        var phase = 0;
        var lastTime = performance.now();

        var bezierPoint = function (t, p0, p1, p2, p3) {
          var u = 1 - t;
          var tt = t * t;
          var uu = u * u;
          var uuu = uu * u;
          var ttt = tt * t;
          return {
            x: uuu * p0.x + 3 * uu * t * p1.x + 3 * u * tt * p2.x + ttt * p3.x,
            y: uuu * p0.y + 3 * uu * t * p1.y + 3 * u * tt * p2.y + ttt * p3.y,
          };
        };

        var renderFiber = function (now) {
          rafId = 0;
          if (!visible) return;

          var dt = Math.min(0.05, Math.max(0, (now - lastTime) / 1000));
          lastTime = now;

          var reduced = isReducedMotion();
          if (!reduced) {
            phase = (phase + dt * 0.42) % 1;
          }

          var dark = isDark();
          var w = size.w;
          var h = size.h;
          var dpr = size.dpr;

          ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
          ctx.clearRect(0, 0, w, h);

          var lanes = [0.24, 0.5, 0.76];
          var cobaltRgb = dark ? "91, 140, 255" : "52, 81, 178";
          var emeraldRgb = dark ? "52, 211, 153" : "16, 185, 129";
          var amberRgb = dark ? "251, 191, 36" : "217, 119, 6";

          for (var l = 0; l < lanes.length; l++) {
            var y0 = h * lanes[l];
            var yMid = h * (0.5 + (lanes[l] - 0.5) * 0.36);
            var p0 = { x: 0, y: y0 };
            var p1 = { x: w * 0.36, y: y0 };
            var p2 = { x: w * 0.64, y: yMid };
            var p3 = { x: w, y: y0 };

            var fiberGrad = ctx.createLinearGradient(0, 0, w, 0);
            if (isBlocked) {
              fiberGrad.addColorStop(0, "rgba(" + cobaltRgb + ", 0.36)");
              fiberGrad.addColorStop(0.48, "rgba(" + amberRgb + ", 0.62)");
              fiberGrad.addColorStop(0.56, "rgba(" + amberRgb + ", 0.14)");
              fiberGrad.addColorStop(1, "rgba(" + amberRgb + ", 0.08)");
            } else {
              fiberGrad.addColorStop(0, "rgba(" + cobaltRgb + ", 0.36)");
              fiberGrad.addColorStop(0.5, "rgba(" + cobaltRgb + ", 0.48)");
              fiberGrad.addColorStop(1, "rgba(" + emeraldRgb + ", 0.44)");
            }

            ctx.strokeStyle = fiberGrad;
            ctx.lineWidth = 1.6;
            ctx.setLineDash(isBlocked ? [4, 3] : []);
            ctx.beginPath();
            ctx.moveTo(p0.x, p0.y);
            ctx.bezierCurveTo(p1.x, p1.y, p2.x, p2.y, p3.x, p3.y);
            ctx.stroke();
            ctx.setLineDash([]);

            var pulseCount = 2;
            for (var q = 0; q < pulseCount; q++) {
              var rawT = reduced ? 0.32 + q * 0.36 : (phase + l * 0.22 + q * 0.5) % 1;
              var t = isBlocked ? Math.min(rawT, 0.5) : rawT;
              var pt = bezierPoint(t, p0, p1, p2, p3);
              var pulseRgb = isBlocked && t >= 0.46 ? amberRgb : t > 0.6 ? emeraldRgb : cobaltRgb;
              var pulseAlpha = isBlocked && t >= 0.49 ? 0.55 + 0.35 * Math.sin(now * 0.008 + l) : 0.92;

              ctx.fillStyle = "rgba(" + pulseRgb + ", " + clamp(pulseAlpha, 0.2, 1).toFixed(3) + ")";
              ctx.beginPath();
              ctx.arc(pt.x, pt.y, isBlocked && t >= 0.49 ? 3.4 : 2.8, 0, Math.PI * 2);
              ctx.fill();

              ctx.fillStyle = "rgba(" + pulseRgb + ", 0.22)";
              ctx.beginPath();
              ctx.arc(pt.x, pt.y, 7.5, 0, Math.PI * 2);
              ctx.fill();
            }

            if (isBlocked) {
              var gatePt = bezierPoint(0.5, p0, p1, p2, p3);
              ctx.strokeStyle = "rgba(" + amberRgb + ", 0.72)";
              ctx.lineWidth = 1.4;
              ctx.beginPath();
              ctx.arc(gatePt.x, gatePt.y, 5.5, 0, Math.PI * 2);
              ctx.stroke();
            }
          }

          if (!reduced && visible) {
            rafId = window.requestAnimationFrame(renderFiber);
          }
        };

        redrawCanvas = function () {
          lastTime = performance.now();
          if (rafId) {
            window.cancelAnimationFrame(rafId);
            rafId = 0;
          }
          if (visible) renderFiber(lastTime);
        };

        if (typeof ResizeObserver === "function") {
          var ro = new ResizeObserver(function () {
            size = setupCanvasBacking(canvas, host);
            redrawCanvas();
          });
          ro.observe(host);
        }

        if (typeof IntersectionObserver === "function") {
          var io = new IntersectionObserver(
            function (entries) {
              for (var k = 0; k < entries.length; k++) {
                visible = entries[k].isIntersecting;
                if (visible) {
                  redrawCanvas();
                } else if (rafId) {
                  window.cancelAnimationFrame(rafId);
                  rafId = 0;
                }
              }
            },
            { threshold: 0.01 }
          );
          io.observe(host);
        }

        themeListeners.push(redrawCanvas);
        motionListeners.push(redrawCanvas);
        redrawCanvas();
      }
    }

    updatePipeline();
  }

  /* ========================================================================
     6. Chapter 3: 6-Contract Studio
     ======================================================================== */
  function initContractsStudio(root) {
    var section = root.querySelector("#contracts");
    if (!section) return;

    // Tabs
    var tabs = Array.prototype.slice.call(section.querySelectorAll("[data-hr-studio-tab]"));
    var panels = Array.prototype.slice.call(section.querySelectorAll("[data-hr-studio-panel]"));

    function activateTab(key) {
      for (var i = 0; i < tabs.length; i++) {
        var tabKey = tabs[i].getAttribute("data-hr-studio-tab");
        var isMatch = tabKey === key;
        setActiveAttr(tabs[i], isMatch);
        tabs[i].tabIndex = isMatch ? 0 : -1;
      }
      for (var p = 0; p < panels.length; p++) {
        var panelKey = panels[p].getAttribute("data-hr-studio-panel");
        var show = panelKey === key;
        panels[p].classList.toggle("is-active", show);
        panels[p].setAttribute("data-active", show ? "true" : "false");
        panels[p].hidden = !show;
        panels[p].style.display = show ? "" : "none";
      }
    }

    for (var t = 0; t < tabs.length; t++) {
      (function (tab, idx) {
        tab.addEventListener("click", function (e) {
          activateTab(tab.getAttribute("data-hr-studio-tab"));
          emitSonarFromEvent(tab, e, 0.7);
        });
        tab.addEventListener("keydown", function (e) {
          if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
            e.preventDefault();
            var dir = e.key === "ArrowRight" ? 1 : -1;
            var next = (idx + dir + tabs.length) % tabs.length;
            activateTab(tabs[next].getAttribute("data-hr-studio-tab"));
            tabs[next].focus();
          }
        });
      })(tabs[t], t);
    }

    if (tabs.length) {
      var activeTab = tabs[0].getAttribute("data-hr-studio-tab");
      for (var k = 0; k < tabs.length; k++) {
        if (
          tabs[k].classList.contains("is-active") ||
          tabs[k].getAttribute("aria-selected") === "true" ||
          tabs[k].getAttribute("data-active") === "true"
        ) {
          activeTab = tabs[k].getAttribute("data-hr-studio-tab");
          break;
        }
      }
      activateTab(activeTab);
    }

    // Panel 1: HtmlRenderer 4-method output switcher
    var RM_METHODS = {
      markdown: {
        readout: "RenderedImage · 1440 × 840 px · image/png",
        code: [
          "img = await renderer.rasterize_markdown(",
          '    "# Release 0.2.1\\n\\n- **Takumi** 引擎",',
          "    raster=RasterOptions(width=720),",
          ")",
        ].join("\n"),
      },
      template: {
        readout: "RenderedImage · 1440 × 920 px · image/png",
        code: [
          'tpl = TemplateRef(ROOT, "status.html.j2")',
          "img = await renderer.rasterize_template(",
          "    tpl,",
          '    {"bot": "Entari", "latency_ms": 11.4},',
          "    raster=RasterOptions(width=720),",
          ")",
        ].join("\n"),
      },
      html: {
        readout: "RenderedImage · 1280 × 720 px · image/png",
        code: [
          "html = \"<article class='card'>OK</article>\"",
          "img = await renderer.rasterize_html(",
          "    html,",
          "    raster=RasterOptions(width=640),",
          ")",
        ].join("\n"),
      },
      text: {
        readout: "RenderedImage · 1280 × 520 px · image/png",
        code: [
          'log = "INFO  worker ready in 11.4 ms"',
          "img = await renderer.rasterize_text(",
          "    log,",
          "    raster=RasterOptions(width=640),",
          ")",
        ].join("\n"),
      },
    };

    var rmTabs = Array.prototype.slice.call(section.querySelectorAll("[data-hr-rm-tab]"));
    var rmViews = Array.prototype.slice.call(section.querySelectorAll("[data-hr-rm-view]"));
    var rmCodeEl = section.querySelector("[data-hr-rm-code]");
    var rasterReadout = section.querySelector("[data-hr-raster-readout]");

    function selectRmMethod(key) {
      var methodKey = RM_METHODS[key] ? key : "markdown";
      var meta = RM_METHODS[methodKey];

      for (var i = 0; i < rmTabs.length; i++) {
        var tabKey = rmTabs[i].getAttribute("data-hr-rm-tab");
        var isMatch = tabKey === methodKey;
        rmTabs[i].classList.toggle("is-active", isMatch);
        rmTabs[i].setAttribute("aria-pressed", isMatch ? "true" : "false");
        if (isMatch) {
          rmTabs[i].setAttribute("data-active", "true");
        } else {
          rmTabs[i].removeAttribute("data-active");
        }
      }

      for (var v = 0; v < rmViews.length; v++) {
        var hideView = rmViews[v].getAttribute("data-hr-rm-view") !== methodKey;
        rmViews[v].hidden = hideView;
        rmViews[v].style.display = hideView ? "none" : "";
      }

      if (rmCodeEl) {
        rmCodeEl.textContent = meta.code;
      }
      if (rasterReadout) {
        rasterReadout.textContent = meta.readout;
      }
    }

    if (rmTabs.length) {
      var initialRm = rmTabs[0].getAttribute("data-hr-rm-tab") || "markdown";
      for (var r = 0; r < rmTabs.length; r++) {
        if (
          rmTabs[r].classList.contains("is-active") ||
          rmTabs[r].getAttribute("aria-pressed") === "true" ||
          rmTabs[r].getAttribute("data-active") === "true"
        ) {
          initialRm = rmTabs[r].getAttribute("data-hr-rm-tab") || initialRm;
          break;
        }
      }

      for (var rt = 0; rt < rmTabs.length; rt++) {
        (function (btn) {
          btn.addEventListener("click", function (e) {
            selectRmMethod(btn.getAttribute("data-hr-rm-tab") || "markdown");
            emitSonarFromEvent(btn, e, 0.7);
          });
        })(rmTabs[rt]);
      }

      selectRmMethod(initialRm);
    }

    // Panel 3: Playwright selector clip
    var domEls = Array.prototype.slice.call(section.querySelectorAll("[data-dom-sel]"));
    var domReadout = section.querySelector("[data-hr-dom-readout]");
    var pwSelectorEl = section.querySelector("[data-hr-pw-selector]");

    function selectDomRegion(targetEl) {
      var sel = targetEl.getAttribute("data-dom-sel") || ".profile-card";
      var dim = targetEl.getAttribute("data-dom-size") || "";
      for (var i = 0; i < domEls.length; i++) {
        var isMatch = domEls[i] === targetEl;
        setActiveAttr(domEls[i], isMatch);
        domEls[i].classList.toggle("is-selected", isMatch);
        domEls[i].setAttribute("data-selected", isMatch ? "true" : "false");
      }
      if (pwSelectorEl) {
        pwSelectorEl.textContent = sel;
      }
      if (domReadout) {
        var customNote = targetEl.getAttribute("data-dom-info");
        domReadout.textContent = customNote || (dim ? sel + " · " + dim : sel);
      }
    }

    for (var ds = 0; ds < domEls.length; ds++) {
      (function (el) {
        el.addEventListener("click", function () {
          selectDomRegion(el);
        });
      })(domEls[ds]);
    }
  }

  /* ========================================================================
     7. Chapter 4: Security Policy Simulator
     ======================================================================== */
  var GUARD_VECTORS = {
    "allow-local": {
      path: "pass",
      host: "skip",
      dns: "skip",
      hop: "skip",
      verdict: "pass",
      badge: "PASS · 允许加载",
      detail: "Resolved within allowed_paths/templates · symlink check clean",
    },
    "allowed-local": {
      path: "pass",
      host: "skip",
      dns: "skip",
      hop: "skip",
      verdict: "pass",
      badge: "PASS · 允许加载",
      detail: "Resolved within allowed_paths/templates · symlink check clean",
    },
    "symlink-escape": {
      path: "block",
      host: "skip",
      dns: "skip",
      hop: "skip",
      verdict: "block",
      badge: "DENY · ResourceAccessDeniedError",
      detail: "ResourceAccessDeniedError: realpath() resolved outside allowed_paths (.ssh sensitive blocklist)",
    },
    traversal: {
      path: "block",
      host: "skip",
      dns: "skip",
      hop: "skip",
      verdict: "block",
      badge: "DENY · ResourceAccessDeniedError",
      detail: "ResourceAccessDeniedError: path traversal escaped allowed_paths whitelist",
    },
    "cgnat-ssrf": {
      path: "pass",
      host: "pass",
      dns: "block",
      hop: "skip",
      verdict: "block",
      badge: "DENY · ResourceAccessDeniedError",
      detail: "ResourceAccessDeniedError: resolved IP 100.64.0.12 falls in blocked CGNAT range 100.64.0.0/10",
    },
    loopback: {
      path: "pass",
      host: "pass",
      dns: "block",
      hop: "skip",
      verdict: "block",
      badge: "DENY · ResourceAccessDeniedError",
      detail: "ResourceAccessDeniedError: loopback / RFC 1918 private network blocked unless explicitly allowlisted",
    },
    "redirect-ssrf": {
      path: "pass",
      host: "pass",
      dns: "pass",
      hop: "block",
      verdict: "block",
      badge: "DENY · ResourceAccessDeniedError",
      detail: "ResourceAccessDeniedError: hop #2 redirected to 127.0.0.1:8080 (loopback blocked & auth headers stripped)",
    },
    "allow-remote": {
      path: "pass",
      host: "pass",
      dns: "pass",
      hop: "pass",
      verdict: "pass",
      badge: "PASS · 允许加载",
      detail: "cdn.example.com matched allow_hosts · public IP socket-bound · 0 unsafe redirects",
    },
    "public-cdn": {
      path: "pass",
      host: "pass",
      dns: "pass",
      hop: "pass",
      verdict: "pass",
      badge: "PASS · 允许加载",
      detail: "cdn.example.com matched allow_hosts · public IP socket-bound · 0 unsafe redirects",
    },
    "network-error": {
      path: "pass",
      host: "pass",
      dns: "block",
      hop: "skip",
      verdict: "block",
      badge: "ERROR · ResourceNetworkError",
      detail: "ResourceNetworkError: upstream connection reset or exceeded request_timeout_seconds",
    },
  };

  function initGuardSimulator(root) {
    var section = root.querySelector("#guard");
    if (!section) return;

    var vectorBtns = Array.prototype.slice.call(section.querySelectorAll("[data-vector]"));
    var gates = {
      path: section.querySelector('[data-gate="path"]'),
      host: section.querySelector('[data-gate="host"]'),
      dns: section.querySelector('[data-gate="dns"]'),
      hop: section.querySelector('[data-gate="hop"]'),
    };
    var verdictEl = section.querySelector("[data-hr-guard-verdict]");
    var badgeEl = section.querySelector("[data-hr-verdict-badge]");
    var detailEl = section.querySelector("[data-hr-verdict-detail]");

    function applyVector(btn) {
      var key = btn.getAttribute("data-vector") || "allow-local";
      var fallback = GUARD_VECTORS[key] || GUARD_VECTORS["symlink-escape"];

      var states = {
        path: btn.getAttribute("data-path") || fallback.path,
        host: btn.getAttribute("data-host") || fallback.host,
        dns: btn.getAttribute("data-dns") || fallback.dns,
        hop: btn.getAttribute("data-hop") || fallback.hop,
      };
      var verdict = btn.getAttribute("data-verdict") || fallback.verdict;
      var badge = btn.getAttribute("data-badge") || fallback.badge;
      var detail = btn.getAttribute("data-detail") || fallback.detail;

      for (var i = 0; i < vectorBtns.length; i++) {
        setActiveAttr(vectorBtns[i], vectorBtns[i] === btn);
      }

      var gateNames = ["path", "host", "dns", "hop"];
      for (var g = 0; g < gateNames.length; g++) {
        var gName = gateNames[g];
        if (gates[gName]) {
          gates[gName].setAttribute("data-state", states[gName]);
        }
      }

      if (verdictEl) verdictEl.setAttribute("data-verdict", verdict);
      if (badgeEl) badgeEl.textContent = badge;
      if (detailEl) detailEl.textContent = detail;
    }

    for (var v = 0; v < vectorBtns.length; v++) {
      (function (btn) {
        btn.addEventListener("click", function (e) {
          applyVector(btn);
          emitSonarFromEvent(btn, e, 0.75);
        });
      })(vectorBtns[v]);
    }

    if (vectorBtns.length) {
      var initialBtn = vectorBtns[0];
      for (var k = 0; k < vectorBtns.length; k++) {
        if (
          vectorBtns[k].classList.contains("is-active") ||
          vectorBtns[k].getAttribute("data-active") === "true" ||
          vectorBtns[k].getAttribute("aria-pressed") === "true"
        ) {
          initialBtn = vectorBtns[k];
          break;
        }
      }
      applyVector(initialBtn);
    }
  }

  /* ========================================================================
     8. Chapter 5: Modular Extras Composer
     ======================================================================== */
  var COMPOSER_PRESETS = {
    recommended: { provider: "takumi", gfx: ["pillow"], extras: [] },
    minimal: { provider: "takumi", gfx: [], extras: [] },
    cluster: { provider: "playwright", gfx: [], extras: ["filehost"] },
    "drawing-only": { provider: "none", gfx: ["pillow", "skia"], extras: [] },
    full: {
      provider: "playwright",
      gfx: ["pillow", "skia"],
      extras: ["filehost", "prometheus", "sentry"],
    },
  };

  function initExtrasComposer(root) {
    var section = root.querySelector("#config");
    if (!section) return;

    var providerBtns = Array.prototype.slice.call(section.querySelectorAll("[data-hr-cfg-provider]"));
    var themeGroup = section.querySelector("[data-hr-theme-group]");
    var themeBtns = section.querySelectorAll("[data-hr-cfg-theme]");
    var markdownTheme = "light";
    var gfxBtns = Array.prototype.slice.call(section.querySelectorAll("[data-hr-cfg-gfx]"));
    var extraBtns = Array.prototype.slice.call(section.querySelectorAll("[data-hr-cfg-extra]"));
    var presetBtns = Array.prototype.slice.call(section.querySelectorAll("[data-hr-preset]"));

    var uvOut = section.querySelector("[data-hr-composed-uv]");
    var yamlOut = section.querySelector("[data-hr-composed-yaml]");
    var notesOut = section.querySelector("[data-hr-composed-notes]");

    var provider = "takumi";
    var gfx = new Set(["pillow"]);
    var extras = new Set();

    for (var p = 0; p < providerBtns.length; p++) {
      if (
        providerBtns[p].classList.contains("is-active") ||
        providerBtns[p].getAttribute("data-active") === "true" ||
        providerBtns[p].getAttribute("aria-checked") === "true"
      ) {
        provider = providerBtns[p].getAttribute("data-hr-cfg-provider") || "takumi";
        break;
      }
    }

    var preMarkedGfx = gfxBtns.filter(function (b) {
      return (
        b.classList.contains("is-active") ||
        b.getAttribute("data-active") === "true" ||
        b.getAttribute("aria-pressed") === "true"
      );
    });
    if (preMarkedGfx.length) {
      gfx.clear();
      preMarkedGfx.forEach(function (b) {
        gfx.add(b.getAttribute("data-hr-cfg-gfx"));
      });
    }

    extraBtns.forEach(function (b) {
      if (
        b.classList.contains("is-active") ||
        b.getAttribute("data-active") === "true" ||
        b.getAttribute("aria-pressed") === "true"
      ) {
        extras.add(b.getAttribute("data-hr-cfg-extra"));
      }
    });

    function buildUvCommand() {
      var pkgs = [];
      if (provider !== "none") pkgs.push(provider);
      if (gfx.has("pillow")) pkgs.push("pillow");
      if (gfx.has("skia")) pkgs.push("skia");
      if (extras.has("filehost")) pkgs.push("filehost");
      if (extras.has("prometheus")) pkgs.push("prometheus");
      if (extras.has("sentry")) pkgs.push("sentry");

      if (!pkgs.length) {
        return 'uv add "entari-plugin-htmlrender>=0.2.1"';
      }
      return 'uv add "entari-plugin-htmlrender[' + pkgs.join(",") + ']>=0.2.1"';
    }

    function buildYamlConfig() {
      var lines = ["plugins:", "  htmlrender:"];
      if (provider === "none") {
        lines.push("    provider: null");
        lines.push("    startup: off");
      } else {
        lines.push("    provider: " + provider);
        lines.push("    startup: probe");
        lines.push("    html:");
        lines.push("      markdown_theme: " + markdownTheme);
        if (provider === "takumi") {
          lines.push("    provider_config:");
          lines.push('      font_families: ["Noto Sans SC"]');
        } else if (provider === "playwright") {
          lines.push("    provider_config:");
          if (extras.has("filehost")) {
            lines.push("      connect_ws:");
            lines.push("        endpoint: ${{ env.PLAYWRIGHT_WS_URL }}");
            lines.push("      remote_local_resource_policy: filehost");
          } else {
            lines.push("      engine: chromium");
          }
        }
      }

      if (gfx.size > 0) {
        var gList = [];
        if (gfx.has("pillow")) gList.push("pillow");
        if (gfx.has("skia")) gList.push("skia");
        lines.push("    graphics:");
        lines.push("      backends: [" + gList.join(", ") + "]");
      }

      lines.push("    resources:");
      lines.push("      local_access:");
      lines.push("        allowed_paths: [templates, assets, fonts]");
      if (extras.has("filehost")) {
        lines.push("      filehost:");
        lines.push('        public_base_url: "https://assets.example.com/htmlrender"');
        lines.push("        request_header_value: ${{ env.FILEHOST_SECRET }}");
      }

      if (extras.has("prometheus") || extras.has("sentry")) {
        lines.push("    observability:");
        lines.push("      prometheus: " + (extras.has("prometheus") ? "true" : "false"));
        lines.push("      sentry: " + (extras.has("sentry") ? "true" : "false"));
      }

      return lines.join("\n");
    }

    function buildNotes() {
      var notes = [];
      if (provider === "takumi") {
        notes.push("进程内 Rust 排版");
        notes.push("零浏览器开销");
      } else if (provider === "playwright") {
        notes.push("Playwright 浏览器 / KaTeX");
      } else {
        notes.push("provider: null · startup: off");
      }

      if (gfx.has("pillow")) notes.push("Pillow 拼图合成");
      if (gfx.has("skia")) notes.push("Skia 矢量绘图");

      if (extras.has("filehost")) {
        notes.push(
          provider === "playwright"
            ? "Filehost 租约托管"
            : "Filehost（配合远程 Playwright）"
        );
      }
      if (extras.has("prometheus")) notes.push("Prometheus 指标");
      if (extras.has("sentry")) notes.push("Sentry 2.x 追踪");
      if (provider !== "none") notes.push("startup: probe");
      return notes;
    }

    function sameSet(setA, arrB) {
      if (setA.size !== arrB.length) return false;
      for (var i = 0; i < arrB.length; i++) {
        if (!setA.has(arrB[i])) return false;
      }
      return true;
    }

    function parsePreset(btn) {
      var key = btn.getAttribute("data-hr-preset") || "";
      var base = COMPOSER_PRESETS[key] || { provider: "takumi", gfx: [], extras: [] };
      var pVal = btn.getAttribute("data-preset-provider") || base.provider;
      var gAttr = btn.getAttribute("data-preset-gfx");
      var eAttr = btn.getAttribute("data-preset-extras");
      return {
        provider: pVal,
        gfx: gAttr != null ? (gAttr ? gAttr.split(",") : []) : base.gfx,
        extras: eAttr != null ? (eAttr ? eAttr.split(",") : []) : base.extras,
      };
    }

    function escapeHtml(str) {
      return str
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");
    }

    function highlightYaml(raw) {
      return raw
        .split("\n")
        .map(function (line) {
          var m = line.match(/^(\s*)([a-zA-Z0-9_-]+:)(.*)$/);
          if (!m) return escapeHtml(line);
          var indent = m[1];
          var key = '<span class="hr-tok-key">' + escapeHtml(m[2]) + "</span>";
          var rest = escapeHtml(m[3])
            .replace(/"[^"]*"/g, '<span class="hr-tok-str">$&</span>')
            .replace(/\$\{\{[^}]+\}\}/g, '<span class="hr-tok-val">$&</span>')
            .replace(/\b(true|false|null|probe|off|takumi|playwright|filehost|light|dark)\b/g, '<span class="hr-tok-val">$1</span>');
          return indent + key + rest;
        })
        .join("\n");
    }

    function renderComposer() {
      if (themeGroup) themeGroup.hidden = provider === "none";
      themeBtns.forEach(function (btn) {
        setActiveAttr(btn, btn.dataset.hrCfgTheme === markdownTheme);
      });
      for (var i = 0; i < providerBtns.length; i++) {
        setActiveAttr(providerBtns[i], providerBtns[i].getAttribute("data-hr-cfg-provider") === provider);
      }
      for (var j = 0; j < gfxBtns.length; j++) {
        setActiveAttr(gfxBtns[j], gfx.has(gfxBtns[j].getAttribute("data-hr-cfg-gfx")));
      }
      for (var k = 0; k < extraBtns.length; k++) {
        setActiveAttr(extraBtns[k], extras.has(extraBtns[k].getAttribute("data-hr-cfg-extra")));
      }
      for (var r = 0; r < presetBtns.length; r++) {
        var preset = parsePreset(presetBtns[r]);
        var matches =
          preset.provider === provider &&
          sameSet(gfx, preset.gfx) &&
          sameSet(extras, preset.extras);
        setActiveAttr(presetBtns[r], matches);
      }

      if (uvOut) uvOut.textContent = buildUvCommand();
      if (yamlOut) yamlOut.innerHTML = highlightYaml(buildYamlConfig());

      if (notesOut) {
        notesOut.textContent = "";
        var notes = buildNotes();
        for (var n = 0; n < notes.length; n++) {
          var chip = document.createElement("span");
          chip.className = "hr-composer-tag";
          chip.textContent = notes[n];
          notesOut.appendChild(chip);
        }
      }
    }

    providerBtns.forEach(function (btn) {
      btn.addEventListener("click", function (e) {
        provider = btn.getAttribute("data-hr-cfg-provider") || "takumi";
        renderComposer();
        emitSonarFromEvent(btn, e, 0.7);
      });
    });

    themeBtns.forEach(function (btn) {
      btn.addEventListener("click", function (e) {
        markdownTheme = btn.dataset.hrCfgTheme;
        renderComposer();
        emitSonarFromEvent(btn, e, 0.7);
      });
    });

    gfxBtns.forEach(function (btn) {
      btn.addEventListener("click", function (e) {
        var key = btn.getAttribute("data-hr-cfg-gfx");
        if (!key) return;
        if (gfx.has(key)) gfx.delete(key);
        else gfx.add(key);
        renderComposer();
        emitSonarFromEvent(btn, e, 0.7);
      });
    });

    extraBtns.forEach(function (btn) {
      btn.addEventListener("click", function (e) {
        var key = btn.getAttribute("data-hr-cfg-extra");
        if (!key) return;
        if (extras.has(key)) extras.delete(key);
        else extras.add(key);
        renderComposer();
        emitSonarFromEvent(btn, e, 0.7);
      });
    });

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function (e) {
        var preset = parsePreset(btn);
        provider = preset.provider;
        gfx = new Set(preset.gfx);
        extras = new Set(preset.extras);
        renderComposer();
        emitSonarFromEvent(btn, e, 0.85);
      });
    });

    renderComposer();
  }

  /* ========================================================================
     9. Universal Spotlight, Chapter 6 3D Prism Canvas & Chapter 7 Horizon
     ======================================================================== */
  function initSpotlightTracker(root) {
    var activeCard = null;

    root.addEventListener(
      "pointermove",
      function (e) {
        if (isReducedMotion()) return;
        var card = e.target.closest ? e.target.closest("[data-spot-card]") : null;
        if (activeCard && activeCard !== card) {
          activeCard.setAttribute("data-spot", "false");
        }
        if (card) {
          var rect = card.getBoundingClientRect();
          card.style.setProperty("--sx", (e.clientX - rect.left).toFixed(1) + "px");
          card.style.setProperty("--sy", (e.clientY - rect.top).toFixed(1) + "px");
          card.setAttribute("data-spot", "true");
          activeCard = card;
        } else {
          activeCard = null;
        }
      },
      { passive: true }
    );

    root.addEventListener("pointerleave", function () {
      if (activeCard) {
        activeCard.setAttribute("data-spot", "false");
        activeCard = null;
      }
    });
  }

  function initCtaPrismCanvas(root) {
    var canvas = root.querySelector("[data-hr-cta-canvas]");
    if (!canvas) return;
    var host = canvas.closest(".hr-cta") || canvas.parentElement || root;
    var ctx = canvas.getContext("2d");
    if (!ctx) return;

    var size = setupCanvasBacking(canvas, host);
    var visible = true;
    var rafId = 0;
    var angle = 0.55;
    var lastTime = performance.now();
    var targetPx = 0;
    var targetPy = 0;
    var smoothPx = 0;
    var smoothPy = 0;

    var pw = 1.32;
    var ph = 0.82;
    var pd = 0.24;
    var verts = [
      [-pw, -ph, -pd],
      [pw, -ph, -pd],
      [pw, ph, -pd],
      [-pw, ph, -pd],
      [-pw, -ph, pd],
      [pw, -ph, pd],
      [pw, ph, pd],
      [-pw, ph, pd],
    ];
    var edges = [
      [0, 1], [1, 2], [2, 3], [3, 0],
      [4, 5], [5, 6], [6, 7], [7, 4],
      [0, 4], [1, 5], [2, 6], [3, 7],
    ];

    function project(pt, rotY, rotX, cx, cy, scale) {
      var cosY = Math.cos(rotY);
      var sinY = Math.sin(rotY);
      var cosX = Math.cos(rotX);
      var sinX = Math.sin(rotX);

      var x1 = pt[0] * cosY - pt[2] * sinY;
      var z1 = pt[0] * sinY + pt[2] * cosY;
      var y2 = pt[1] * cosX - z1 * sinX;
      var z2 = pt[1] * sinX + z1 * cosX;

      var fov = 4.2;
      var persp = fov / (fov + z2 + 1.4);
      return {
        x: cx + x1 * scale * persp,
        y: cy + y2 * scale * persp,
        z: z2,
      };
    }

    function renderPrism(now) {
      rafId = 0;
      if (!visible) return;

      var dt = Math.min(0.05, Math.max(0, (now - lastTime) / 1000));
      lastTime = now;

      var reduced = isReducedMotion();
      if (!reduced) {
        angle += dt * 0.36;
        smoothPx += (targetPx - smoothPx) * 0.08;
        smoothPy += (targetPy - smoothPy) * 0.08;
      } else {
        smoothPx = 0;
        smoothPy = 0;
      }

      var dark = isDark();
      var w = size.w;
      var h = size.h;
      var dpr = size.dpr;

      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);

      var cx = w > 520 ? w * 0.78 : w * 0.5;
      var cy = h * 0.5;
      var scale = Math.min(w, h) * 0.36;

      var rotY = angle + smoothPx * 0.32;
      var rotX = 0.38 + smoothPy * 0.22;

      var cobalt = dark ? "91, 140, 255" : "52, 81, 178";
      var slate = dark ? "203, 213, 225" : "30, 41, 59";

      var segments = 36;
      var ringR = 1.65;
      ctx.lineWidth = 1.1;
      ctx.strokeStyle = "rgba(" + cobalt + ", " + (dark ? 0.36 : 0.28) + ")";
      ctx.beginPath();
      for (var s = 0; s <= segments; s++) {
        var theta = (s / segments) * Math.PI * 2;
        var rp = project(
          [Math.cos(theta) * ringR, Math.sin(theta) * ringR * 0.32, Math.sin(theta) * ringR * 0.85],
          rotY * 0.7,
          rotX + 0.35,
          cx,
          cy,
          scale
        );
        if (s === 0) ctx.moveTo(rp.x, rp.y);
        else ctx.lineTo(rp.x, rp.y);
      }
      ctx.stroke();

      var innerR = 1.42;
      ctx.strokeStyle = "rgba(" + slate + ", " + (dark ? 0.16 : 0.14) + ")";
      ctx.setLineDash([3, 5]);
      ctx.beginPath();
      for (var s2 = 0; s2 <= segments; s2++) {
        var theta2 = (s2 / segments) * Math.PI * 2;
        var rp2 = project(
          [Math.cos(theta2) * innerR, Math.sin(theta2) * innerR * 0.2, Math.sin(theta2) * innerR * 0.95],
          -rotY * 0.45,
          rotX + 0.18,
          cx,
          cy,
          scale
        );
        if (s2 === 0) ctx.moveTo(rp2.x, rp2.y);
        else ctx.lineTo(rp2.x, rp2.y);
      }
      ctx.stroke();
      ctx.setLineDash([]);

      var proj = [];
      for (var v = 0; v < verts.length; v++) {
        proj.push(project(verts[v], rotY, rotX, cx, cy, scale));
      }

      for (var e = 0; e < edges.length; e++) {
        var a = proj[edges[e][0]];
        var b = proj[edges[e][1]];
        var isFrontFace = edges[e][0] >= 4 && edges[e][1] >= 4;
        ctx.strokeStyle = isFrontFace
          ? "rgba(" + cobalt + ", " + (dark ? 0.72 : 0.62) + ")"
          : "rgba(" + slate + ", " + (dark ? 0.26 : 0.22) + ")";
        ctx.lineWidth = isFrontFace ? 1.5 : 1.0;
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(b.x, b.y);
        ctx.stroke();
      }

      ctx.fillStyle = "rgba(" + cobalt + ", 0.9)";
      for (var n = 4; n < 8; n++) {
        ctx.beginPath();
        ctx.arc(proj[n].x, proj[n].y, 2.2, 0, Math.PI * 2);
        ctx.fill();
      }

      if (!reduced && visible) {
        rafId = window.requestAnimationFrame(renderPrism);
      }
    }

    host.addEventListener(
      "pointermove",
      function (e) {
        if (isReducedMotion()) return;
        var rect = host.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        targetPx = ((e.clientX - rect.left) / rect.width - 0.5) * 2;
        targetPy = ((e.clientY - rect.top) / rect.height - 0.5) * 2;
      },
      { passive: true }
    );

    host.addEventListener("pointerleave", function () {
      targetPx = 0;
      targetPy = 0;
    });

    var redrawPrism = function () {
      lastTime = performance.now();
      if (rafId) {
        window.cancelAnimationFrame(rafId);
        rafId = 0;
      }
      if (visible) renderPrism(lastTime);
    };

    if (typeof ResizeObserver === "function") {
      var ro = new ResizeObserver(function () {
        size = setupCanvasBacking(canvas, host);
        redrawPrism();
      });
      ro.observe(host);
    }

    if (typeof IntersectionObserver === "function") {
      var io = new IntersectionObserver(
        function (entries) {
          for (var i = 0; i < entries.length; i++) {
            visible = entries[i].isIntersecting;
            if (visible) redrawPrism();
            else if (rafId) {
              window.cancelAnimationFrame(rafId);
              rafId = 0;
            }
          }
        },
        { threshold: 0.01 }
      );
      io.observe(host);
    }

    themeListeners.push(redrawPrism);
    motionListeners.push(redrawPrism);
    redrawPrism();
  }

  function initFooterHorizon(root) {
    var horizon = root.querySelector("[data-hr-footer-horizon]");
    if (!horizon) return;

    var coordEl = horizon.querySelector("[data-hr-footer-coord]") || root.querySelector("[data-hr-footer-coord]");
    var dprStr = (window.devicePixelRatio || 1).toFixed(1);

    horizon.addEventListener(
      "pointermove",
      function (e) {
        var rect = horizon.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        var x = clamp(e.clientX - rect.left, 0, rect.width);
        var y = clamp(e.clientY - rect.top, 0, rect.height);
        var nx = (x / rect.width - 0.5) * 2;
        var ny = (y / rect.height - 0.5) * 2;

        horizon.style.setProperty("--fx", x.toFixed(1) + "px");
        horizon.style.setProperty("--fy", y.toFixed(1) + "px");
        horizon.style.setProperty("--fnx", nx.toFixed(3));
        horizon.style.setProperty("--fny", ny.toFixed(3));
        horizon.setAttribute("data-active", "true");

        if (coordEl) {
          coordEl.textContent =
            "CURSOR · X: " +
            String(Math.round(x)).padStart(3, "0") +
            " · Y: " +
            String(Math.round(y)).padStart(3, "0") +
            " · DPR " +
            dprStr;
        }
      },
      { passive: true }
    );

    horizon.addEventListener("pointerleave", function () {
      horizon.setAttribute("data-active", "false");
      horizon.style.setProperty("--fnx", "0");
      horizon.style.setProperty("--fny", "0");
      if (coordEl) {
        coordEl.textContent =
          "VIEWPORT · " + window.innerWidth + " × " + window.innerHeight + " · DPR " + dprStr;
      }
    });
  }

  /* ========================================================================
     Bootstrap
     ======================================================================== */
  function initHome() {
    var root = document.querySelector(".htmlrender-home");
    if (!root || root.dataset.hrReady === "true") {
      return;
    }
    root.dataset.hrReady = "true";
    themeListeners.length = 0;
    motionListeners.length = 0;

    installGlobalObservers();
    initMagneticCanvas(root);
    initVernierRail(root);
    initHeroInteractions(root);
    initPipelineWorkbench(root);
    initContractsStudio(root);
    initGuardSimulator(root);
    initExtrasComposer(root);
    initSpotlightTracker(root);
    initCtaPrismCanvas(root);
    initFooterHorizon(root);
  }

  if (typeof window.document$ !== "undefined" && typeof window.document$.subscribe === "function") {
    window.document$.subscribe(initHome);
  } else if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initHome);
  } else {
    initHome();
  }
})();
