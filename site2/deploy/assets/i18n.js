/* CRESARIS GROUP — i18n + interactions. No dependencies. */
(function () {
  "use strict";

  /* Language codes.
     "kk" is the ISO 639-1 code of the Kazakh language and is what the
     markup has to carry (lang="kk", hreflang="kk"): "kz" is the country
     code, and a search engine rejects it as a language — measured, the
     hreflang audit drops from "valid" to "invalid" and SEO from 100 to 92.
     For the visitor the country code is the familiar one, so the switcher
     reads "KZ" and the address bar carries ?lang=kz. Both spellings open
     the Kazakh version. */
  var LANGS = ["ru", "en", "kk"];
  var ALIAS = { ru: "ru", en: "en", kk: "kk", kz: "kk" };
  var LABEL = { ru: "RU", en: "EN", kk: "KZ" };
  var URL_CODE = { ru: "ru", en: "en", kk: "kz" };
  var DEFAULT_LANG = "ru";
  var DICT = window.__CRESARIS_I18N__ || { ru: {}, en: {}, kk: {} };
  var lang = DEFAULT_LANG;

  // Mark that scripting is available: the reveal animation only hides
  // elements when it can also reveal them again.
  document.documentElement.classList.add("js");

  function dictValue(key) {
    return (DICT[lang] && DICT[lang][key]) || "";
  }

  function applyLang(next) {
    var code = String(next || "").toLowerCase();
    lang = LANGS.indexOf(ALIAS[code]) === -1 ? DEFAULT_LANG : ALIAS[code];
    document.documentElement.setAttribute("data-lang", lang);
    document.documentElement.setAttribute("lang", lang);

    // Every switchable element carries all three languages; the build
    // refuses to emit a page where one of them is missing.
    document.querySelectorAll("[data-ru][data-en][data-kk]").forEach(function (el) {
      var v = el.getAttribute("data-" + lang);
      if (v !== null && v !== "") el.textContent = v;
    });

    document.querySelectorAll("[data-i18n]").forEach(function (el) {
      if (el.hasAttribute("data-menu-toggle")) return;
      var v = dictValue(el.getAttribute("data-i18n"));
      if (v) el.textContent = v;
    });
    var menuBtn = document.querySelector("[data-menu-toggle]");
    if (menuBtn) {
      var open = menuBtn.getAttribute("aria-expanded") === "true";
      var label = dictValue(open ? "menu_close" : "menu_open");
      if (label) menuBtn.textContent = label;
    }

    document.querySelectorAll("[data-i18n-placeholder]").forEach(function (el) {
      var v = dictValue(el.getAttribute("data-i18n-placeholder"));
      if (v) el.setAttribute("placeholder", v);
    });

    // Accessible names follow the language too.
    document.querySelectorAll("[data-i18n-aria]").forEach(function (el) {
      var v = dictValue(el.getAttribute("data-i18n-aria"));
      if (v) el.setAttribute("aria-label", v);
    });

    // The page title, the description and the social preview follow the
    // language as well.
    document.querySelectorAll("[data-i18n-title]").forEach(function (el) {
      var v = dictValue(el.getAttribute("data-i18n-title"));
      if (v) document.title = v;
    });
    document.querySelectorAll("[data-i18n-desc]").forEach(function (el) {
      var v = dictValue(el.getAttribute("data-i18n-desc"));
      if (v) el.setAttribute("content", v);
    });
    document.querySelectorAll("[data-i18n-content]").forEach(function (el) {
      var v = dictValue(el.getAttribute("data-i18n-content"));
      if (v) el.setAttribute("content", v);
    });

    document.querySelectorAll("[data-set-lang]").forEach(function (b) {
      var own = ALIAS[String(b.getAttribute("data-set-lang")).toLowerCase()];
      var on = own === lang;
      b.classList.toggle("is-active", on);
      b.setAttribute("aria-pressed", on ? "true" : "false");
      // every button keeps its own label — "RU", "EN", "KZ"
      if (LABEL[own]) b.textContent = LABEL[own];
    });
  }

  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-set-lang]");
    if (!b) return;
    applyLang(b.getAttribute("data-set-lang"));
    try {
      history.replaceState(null, "", "?lang=" + (URL_CODE[lang] || lang));
    } catch (err) {}
  });

  var m = /[?&]lang=(ru|en|kk|kz)/i.exec(location.search);
  applyLang(m ? m[1] : DEFAULT_LANG);

  /* ------------------------------------------------------------ reveal */
  var reveals = Array.prototype.slice.call(document.querySelectorAll(".reveal"));
  var io = "IntersectionObserver" in window
    ? new IntersectionObserver(function (entries) {
        entries.forEach(function (e) {
          if (e.isIntersecting) {
            e.target.classList.add("is-in");
            io.unobserve(e.target);
          }
        });
      }, { rootMargin: "0px 0px -8% 0px", threshold: 0.06 })
    : null;

  if (io) {
    reveals.forEach(function (el, i) {
      el.style.setProperty("--d", (i % 6) * 60 + "ms");
      io.observe(el);
    });
  }

  /* Geometric backstop. The IntersectionObserver is the primary mechanism,
     but content must never depend on it: if it does not fire (background
     tab, exotic engine, print) the reveal is performed by measuring
     element rectangles instead. Runs throttled on scroll and resize. */
  var ticking = false;
  function geometricReveal() {
    var h = window.innerHeight || document.documentElement.clientHeight;
    for (var i = 0; i < reveals.length; i++) {
      var el = reveals[i];
      if (el.classList.contains("is-in")) continue;
      var r = el.getBoundingClientRect();
      if (r.top < h * 0.92 && r.bottom > 0) {
        el.classList.add("is-in");
        if (io) io.unobserve(el);
      }
    }
  }
  function onScroll() {
    if (ticking) return;
    ticking = true;
    window.requestAnimationFrame(function () {
      geometricReveal();
      ticking = false;
    });
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", onScroll, { passive: true });
  window.addEventListener("load", geometricReveal);
  geometricReveal();

  /* ------------------------------------------------------------ current nav */
  var here = location.pathname.split("/").pop() || "index.html";
  document.querySelectorAll("[data-nav]").forEach(function (a) {
    if (a.getAttribute("data-nav") + ".html" === here) a.setAttribute("aria-current", "page");
  });

  /* ------------------------------------------------------------ card flip */
  var toggle = document.querySelector("[data-card-toggle]");
  var card = document.querySelector(".card");
  if (toggle && card) {
    var FLIP = {
      ru: { front: "Показать лицевую", back: "Показать оборот" },
      en: { front: "Show front", back: "Show reverse" },
      kk: { front: "Алдыңғы жағын көрсету", back: "Артқы жағын көрсету" }
    };
    toggle.addEventListener("click", function () {
      var flipped = card.classList.toggle("is-flipped");
      toggle.setAttribute("aria-pressed", flipped ? "true" : "false");
      var words = FLIP[lang] || FLIP.ru;
      var text = flipped ? words.front : words.back;
      toggle.textContent = text;
      LANGS.forEach(function (l) {
        toggle.setAttribute("data-" + l, FLIP[l][flipped ? "front" : "back"]);
      });
    });
  }

  /* ------------------------------------------------------------ mobile nav */
  var menuToggle = document.querySelector("[data-menu-toggle]");
  var siteNav = document.getElementById("site-nav");
  if (menuToggle && siteNav) {
    function setMenu(open) {
      menuToggle.setAttribute("aria-expanded", open ? "true" : "false");
      siteNav.classList.toggle("is-open", open);
      document.body.classList.toggle("nav-open", open);
      var label = dictValue(open ? "menu_close" : "menu_open");
      if (label) menuToggle.textContent = label;
    }
    menuToggle.addEventListener("click", function () {
      setMenu(menuToggle.getAttribute("aria-expanded") !== "true");
    });
    siteNav.addEventListener("click", function (e) {
      if (e.target.closest("a")) setMenu(false);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && menuToggle.getAttribute("aria-expanded") === "true") {
        setMenu(false);
        menuToggle.focus();
      }
    });
    document.addEventListener("click", function (e) {
      if (menuToggle.getAttribute("aria-expanded") !== "true") return;
      if (e.target.closest("#site-nav") || e.target.closest("[data-menu-toggle]")) return;
      setMenu(false);
    });
    window.addEventListener("resize", function () {
      if (window.innerWidth > 860 && menuToggle.getAttribute("aria-expanded") === "true") {
        setMenu(false);
      }
    });
  }
})();
