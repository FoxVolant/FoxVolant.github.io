/* 南窗 —— 一点必要的交互 */
(function () {
  "use strict";

  var root = document.documentElement;
  var toggle = document.getElementById("theme-toggle");
  var themeMeta = document.querySelector('meta[name="theme-color"]');
  var THEME_COLORS = { light: "#ffffff", dark: "#152028" };

  function currentTheme() {
    return root.classList.contains("theme--dark") ? "dark" : "light";
  }

  function syncChrome(theme) {
    if (themeMeta) themeMeta.setAttribute("content", THEME_COLORS[theme]);
    if (toggle) {
      toggle.setAttribute(
        "aria-label",
        theme === "dark" ? "切换到浅色模式" : "切换到深色模式"
      );
      toggle.setAttribute("aria-pressed", theme === "dark" ? "true" : "false");
    }
  }

  function applyTheme(theme) {
    root.classList.toggle("theme--dark", theme === "dark");
    root.classList.toggle("theme--light", theme !== "dark");
    try {
      localStorage.setItem("theme", theme);
    } catch (e) {
      /* 隐私模式下忽略 */
    }
    syncChrome(theme);
  }

  if (toggle) {
    toggle.addEventListener("click", function () {
      applyTheme(currentTheme() === "dark" ? "light" : "dark");
    });
    syncChrome(currentTheme());
  }

  /* 代码块：复制按钮 */
  var copyLabel = "复制";
  document.querySelectorAll(".code-block").forEach(function (block) {
    var pre = block.querySelector("pre");
    if (!pre) return;

    var button = document.createElement("button");
    button.type = "button";
    button.className = "copy-btn";
    button.textContent = copyLabel;
    button.setAttribute("aria-label", "复制这段代码");

    button.addEventListener("click", function () {
      var text = pre.innerText.replace(/\n$/, "");
      var done = function () {
        button.textContent = "已复制";
        window.setTimeout(function () {
          button.textContent = copyLabel;
        }, 1600);
      };

      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, function () {
          fallbackCopy(text, done);
        });
      } else {
        fallbackCopy(text, done);
      }
    });

    block.appendChild(button);
  });

  function fallbackCopy(text, done) {
    var textarea = document.createElement("textarea");
    textarea.value = text;
    textarea.setAttribute("readonly", "");
    textarea.style.position = "fixed";
    textarea.style.top = "-9999px";
    document.body.appendChild(textarea);
    textarea.select();
    try {
      document.execCommand("copy");
      done();
    } catch (e) {
      /* 忽略 */
    }
    document.body.removeChild(textarea);
  }

  /* 标题锚点：让每一节都可以被链接 */
  var used = Object.create(null);
  document.querySelectorAll(".post-content h2, .post-content h3").forEach(function (heading) {
    var base = heading.textContent
      .trim()
      .toLowerCase()
      .replace(/[\s]+/g, "-")
      .replace(/[^\p{L}\p{N}_-]/gu, "");
    if (!base) base = "section";
    var id = base;
    var n = 2;
    while (used[id]) {
      id = base + "-" + n++;
    }
    used[id] = true;
    heading.id = id;

    var anchor = document.createElement("a");
    anchor.className = "heading-anchor";
    anchor.href = "#" + id;
    anchor.setAttribute("aria-label", "本节链接");
    anchor.textContent = "#";
    heading.appendChild(anchor);
  });

  /* 外链：新窗口打开，图片懒加载 */
  document.querySelectorAll(".post-content a[href^='http']").forEach(function (link) {
    if (link.classList.contains("link-card")) return;
    if (link.host && link.host !== window.location.host) {
      link.target = "_blank";
      link.rel = "noopener noreferrer";
    }
    var arrow = document.createElement("span");
    arrow.className = "external-mark";
    arrow.textContent = "↗";
    link.appendChild(arrow);
  });

  document.querySelectorAll(".post-content img").forEach(function (img) {
    img.loading = "lazy";
    img.decoding = "async";
  });
})();
