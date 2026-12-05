# -*- coding: utf-8 -*-
"""Функциональные тесты интерфейса: фильтр, «показать ещё», слайдер,
лайтбокс, копирование, липкий CTA. Запускается через headless Chrome --dump-dom."""
import io
import os
import re
import subprocess
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PROFILE = r"C:\Users\oks\Documents\deepseek-harness\default-workspace\mirana\chrome-profile"

TEST_JS = r"""
<script>
window.addEventListener("load", function () {
  var log = [];
  function t(name, cond, extra) {
    log.push((cond ? "OK   " : "FAIL ") + name + (extra !== undefined ? "  [" + extra + "]" : ""));
  }
  setTimeout(function () {
    try {
      var chips = [].slice.call(document.querySelectorAll("#chips .chip"));
      var kids = chips.filter(function (c) { var t = c.querySelector(".chip-t"); return (t ? t.textContent : c.textContent).trim() === "Дети"; })[0];
      t("чип «Дети» найден", !!kids);
      kids.click();
      var all = [].slice.call(document.querySelectorAll("#gallery .tile"));
      var deti = all.filter(function (x) { return x.getAttribute("data-cat") === "deti"; });
      var vis = all.filter(function (x) { return !x.hidden; });
      t("фильтр показывает 12", vis.length === 12, vis.length);
      t("в категории больше 12", deti.length > 12, deti.length);

      var more = document.getElementById("galleryMore");
      t("кнопка «ещё» видна", !more.hidden);
      more.click();
      var vis2 = all.filter(function (x) { return !x.hidden; });
      t("ещё +12", vis2.length === Math.min(24, deti.length), vis2.length + "/" + deti.length);

      var r = document.querySelector(".cmp-range");
      r.value = 30;
      r.dispatchEvent(new Event("input"));
      var pos = document.getElementById("cmp").style.getPropertyValue("--pos");
      t("слайдер ставит --pos", pos === "30%", pos);

      var tile = vis2[0];
      tile.click();
      var lb = document.getElementById("lb");
      t("лайтбокс открылся", !lb.hidden);
      t("заголовок заполнен", document.getElementById("lbTitle").textContent.length > 3,
        document.getElementById("lbTitle").textContent);
      t("ссылка на бота", /t\.me\/MIRANA_NS_bot/.test(document.getElementById("lbCta").getAttribute("href")));
      document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
      t("Escape закрывает", lb.hidden);

      var cp = document.querySelector(".strip [data-copy]");
      cp.click();
      setTimeout(function () {
        t("подсказка «скопировано»", cp.textContent.indexOf("скопировано") >= 0, cp.textContent.trim());
        window.dispatchEvent(new Event("scroll"));
        t("липкий CTA инициализирован", !!document.getElementById("stickyCta"));
        var menu = document.getElementById("menu");
        t("меню инертно в покое", menu.hasAttribute("inert"));
        var burger = document.getElementById("burger");
        burger.click();
        t("меню открывается", menu.classList.contains("open") && !menu.hasAttribute("inert"));
        t("aria-expanded", burger.getAttribute("aria-expanded") === "true");
        document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
        t("меню закрывается", !menu.classList.contains("open") && menu.hasAttribute("inert"));
        finish();
      }, 250);
    } catch (e) {
      log.push("EXCEPTION " + e.message);
      finish();
    }
    function finish() {
      var pre = document.createElement("pre");
      pre.id = "TESTLOG";
      pre.textContent = "RESULT\n" + log.join("\n");
      document.body.appendChild(pre);
    }
  }, 1200);
});
</script>
"""


def main():
    src = io.open(os.path.join(BASE, "index.html"), encoding="utf-8").read()
    page = src.replace("<head>", '<head><base href="./">', 1).replace("</body>", TEST_JS + "</body>", 1)
    path = os.path.join(BASE, "out", "test.html")
    io.open(path, "w", encoding="utf-8", newline="").write(page)

    url = "file:///" + path.replace("\\", "/")
    out = subprocess.run(
        [CHROME, "--headless=new", "--no-sandbox", "--disable-gpu", "--disable-crash-reporter",
         "--disable-breakpad", "--allow-file-access-from-files", "--user-data-dir=" + PROFILE,
         "--window-size=1440,1000", "--virtual-time-budget=9000", "--dump-dom", url],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
    ).stdout

    m = re.search(r'<pre id="TESTLOG">(.*?)</pre>', out, re.S)
    if not m:
        print("НЕ НАЙДЕН ЛОГ ТЕСТОВ")
        return 1
    log = m.group(1).replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
    print(log)
    return 1 if "FAIL" in log or "EXCEPTION" in log else 0


if __name__ == "__main__":
    sys.exit(main())
