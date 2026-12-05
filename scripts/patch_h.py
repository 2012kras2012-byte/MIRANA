# -*- coding: utf-8 -*-
"""Патч H: цена за кадр по числу людей — блок в ценах, FAQ, разметка."""
import io
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(BASE, "index.html")
src = io.open(HTML, encoding="utf-8").read()
n = 0


def rep(old, new):
    global src, n
    if src.count(old) != 1:
        sys.exit(f"СОВПАДЕНИЙ {src.count(old)}: {old[:160]!r}")
    src = src.replace(old, new)
    n += 1


# 1. подзаголовок секции цен
rep('''      <p class="sec-sub reveal">Одна генерация — 50 токенов ≈ 26 ₽.
        Токены покупаются один раз и не сгорают.</p>''',
    '''      <p class="sec-sub reveal">50 токенов за каждого человека в кадре ≈ 26 ₽.
        Токены покупаются один раз и не сгорают.</p>''')

# 2. таблица цен по числу людей — после пакетов
rep('''      <div class="pay-note reveal">''',
    '''      <div class="people-price reveal">
        <div class="pp-head">
          <span class="pp-title">Сколько человек в кадре</span>
          <span class="pp-note">50 токенов за каждого · в больших пакетах дешевле</span>
        </div>
        <ul class="pp-list">
          <li><b>1</b><span class="pp-who">человек</span><span class="pp-sum">26 ₽</span></li>
          <li><b>2</b><span class="pp-who">человека</span><span class="pp-sum">52 ₽</span></li>
          <li><b>3</b><span class="pp-who">человека</span><span class="pp-sum">78 ₽</span></li>
          <li><b>4</b><span class="pp-who">человека</span><span class="pp-sum">104 ₽</span></li>
        </ul>
        <p class="pp-foot">Четыре человека в кадре из пакета «Для больших планов» — 72 ₽,
          то есть 18 ₽ за человека.</p>
      </div>

      <div class="pay-note reveal">''')

# 3. FAQ
rep('''        <details>
          <summary>Как оплатить и что делать с VPN?<span class="plus" aria-hidden="true"></span></summary>''',
    '''        <details>
          <summary>Сколько стоит кадр, если в нём несколько человек?<span class="plus" aria-hidden="true"></span></summary>
          <div class="faq-a"><p>50 токенов за каждого человека в кадре. Двое — 100 токенов,
            это ≈ 52 ₽, трое — ≈ 78 ₽, четверо — ≈ 104 ₽. В больших пакетах дешевле:
            из пакета за 1799 ₽ человек выходит по 18 ₽, то есть кадр с четырьмя — 72 ₽.
            Сколько фото нужно для конкретного образа, бот подскажет перед запуском.</p></div>
        </details>

        <details>
          <summary>Как оплатить и что делать с VPN?<span class="plus" aria-hidden="true"></span></summary>''')

# 4. JSON-LD
rep('''        { "@type": "Question", "name": "Как оплатить и что делать с VPN?",''',
    '''        { "@type": "Question", "name": "Сколько стоит кадр, если в нём несколько человек?",
          "acceptedAnswer": { "@type": "Answer", "text": "50 токенов за каждого человека в кадре. Двое — 100 токенов ≈ 52 ₽, трое ≈ 78 ₽, четверо ≈ 104 ₽. В большом пакете человек выходит по 18 ₽." } },
        { "@type": "Question", "name": "Как оплатить и что делать с VPN?",''')

# 5. стили
CSS = '''
/* --- v8: цена по числу людей --- */
.people-price{
  margin-top:26px;padding:clamp(18px,2.6vw,26px);
  border:1px solid var(--paper-line);border-radius:18px;
  background:rgba(255,255,255,.55);
}
.pp-head{display:flex;flex-wrap:wrap;align-items:baseline;gap:8px 18px;margin-bottom:16px}
.pp-title{font-size:10px;letter-spacing:.2em;text-transform:uppercase;color:#6C6252;font-weight:600}
.pp-note{font-size:12px;color:#7A7160}
.pp-list{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(4,1fr);gap:1px;background:var(--paper-line);border-radius:12px;overflow:hidden}
.pp-list li{
  background:#F7F2E9;padding:14px 16px;display:flex;flex-direction:column;gap:2px;
}
.pp-list b{font-family:var(--serif);font-size:26px;line-height:1;color:#191510;font-weight:500}
.pp-who{font-size:11px;color:#7A7160}
.pp-sum{margin-top:6px;font-family:var(--serif);font-size:19px;color:#8A6A33}
.pp-foot{margin:14px 0 0;font-size:12px;line-height:1.55;color:#5E5546}
@media (max-width:720px){
  .pp-list{grid-template-columns:repeat(2,1fr)}
  .pp-list b{font-size:23px}
}
'''
src = src.replace("</style>", CSS + "</style>", 1)
n += 1

io.open(HTML, "w", encoding="utf-8", newline="").write(src)
print(f"patch H ok: правок {n}")
