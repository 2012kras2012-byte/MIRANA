# Промты для фотографий MIRANA

Что нужно сайту: **17 изображений 4:5** — 15 образов в галерее, плюс пара
«фото с телефона / готовый образ» для переключателя в первом экране.

Ниже — готовые промты (на английском: модели понимают его точнее), единый каст
персонажей, правила съёмки и разбор, кто это лучше сделает.

---

## 1. Технический паспорт

| Файл | Что на кадре | Категория |
|---|---|---|
| `img/len-i-shtory.webp` | мама и дочь, утро, лён | мама и ребёнок |
| `img/semejnyj-portret.webp` | семья из трёх, студия | вся семья |
| `img/kashmir.webp` | семья из трёх, кашемир | вся семья |
| `img/fotobudka.webp` | мама и дочь, фотобудка | мама и ребёнок |
| `img/osennij-park.webp` | семья из трёх, осень | вся семья |
| `img/maminy-obyatiya.webp` | мама и дочь, объятия | мама и ребёнок |
| `img/piony.webp` | мама и дочь, пионы | мама и ребёнок |
| `img/utro.webp` | мама одна, спальня | мама и ребёнок |
| `img/papina-opora.webp` | папа и дочь, окно | папа и ребёнок |
| `img/plechom-k-plechu.webp` | папа и дочь, графичный свет | папа и ребёнок |
| `img/zimnij.webp` | семья из трёх, зима | вся семья |
| `img/novogodnij.webp` | семья из трёх, ёлка | вся семья |
| `img/noch-u-okna.webp` | женщина у окна | с родителями |
| `img/klassicheskij.webp` | портрет, Рембрандт | с родителями |
| `img/yuvelirnyj.webp` | портрет, ювелирный свет | с родителями |
| `img/do.webp` | «фото с телефона» | сравнение |
| `img/posle.webp` | тот же человек, студия | сравнение |

Требования к файлу:

- **пропорции 4:5**, 900×1125 px (можно 1080×1350 и больше — вёрстка тянет);
- WebP, качество 80–85, **до 200 КБ** (первый экран — до 120 КБ);
- формат кадра вертикальный, **нижняя треть темнее** — там лежит плашка
  с названием образа;
- лицо не должно попадать в нижние 30% кадра;
- никакого текста, логотипов, рамок и водяных знаков;
- один и тот же свет и грейдинг у всех 15 кадров — иначе каталог выглядит
  сборной солянкой.

---

## 2. Единый каст (важно для цельности каталога)

Все 15 кадров должны выглядеть как **одна съёмка одной семьи**. Опишите людей
один раз и подставляйте в каждый промт:

```
MOTHER: woman, 34, Slavic features, dark blonde shoulder-length hair,
light freckles, minimal makeup, natural skin with visible texture,
soft beige knitwear.
FATHER: man, 37, short dark hair, light stubble, charcoal wool sweater.
DAUGHTER: girl, 5, light blonde hair, linen dress or small knit cardigan.
```

Если сервис умеет референсы (Flux Kontext, Nano Banana, Seedream, Midjourney
`--cref`) — сгенерируйте по одному портрету каждого героя и дальше прикладывайте
их как референс. Тогда во всех 15 кадрах будут одни и те же люди.

Ещё один вариант, самый дешёвый: взять **реальные кадры MIRANA** — в каталоге
уже 26 шаблонов и результаты клиентов. Согласие клиента — и никакой генерации
не нужно.

---

## 3. Базовый стиль и негатив

**Хвост стиля** — добавляется в конец каждого промта, если пишете свой:

```
editorial family photograph, soft warm window light, muted ivory and camel
palette, shallow depth of field, 85mm lens at f/2, subtle film grain,
natural skin texture, cinematic warm grade, calm intimate mood,
subject in the upper two thirds of frame, lower third in soft shadow,
vertical 4:5 composition, no text
```

**Негативный промт** (вставляется в поле Negative / «исключить»):

```
text, watermark, logo, letters, signature, extra fingers, deformed hands,
plastic skin, airbrushed, oversaturated, neon colors, HDR, harsh flash,
busy background, cartoon, illustration, 3d render, cgi, doll-like faces,
asymmetrical eyes, cross-eyed, blurry faces, low resolution,
duplicated people, mannequin, heavy vignette
```

---

## 4. Промты образов

### 01 · Лён и белые шторы — `len-i-shtory.webp`

```
Warm morning light through sheer white linen curtains, mother (34, dark blonde
shoulder-length hair, light freckles, beige knit) sitting on a bed with her
five-year-old daughter in a linen dress, crumpled ivory linen around them,
soft backlight and gentle haze, tender calm moment, faces in the upper part of
the frame, muted cream and warm beige palette, editorial family photograph,
85mm f/2, subtle film grain, vertical 4:5, no text
```

Смысл: самый «тёплый» кадр каталога, задаёт настроение. Шторы — обязательны,
они дают рассеянный свет и узнаваемую фактуру.

### 02 · Семейный портрет — `semejnyj-portret.webp`

```
Studio family portrait of three standing close together against a warm dark
ochre backdrop: mother in cream knit, father in charcoal sweater, five-year-old
daughter between them, single soft key light from upper left, gentle falloff
into shadow, calm direct gaze, classic painterly composition, editorial family
photograph, 85mm f/2.8, subtle film grain, vertical 4:5, no text
```

Смысл: «официальный» семейный кадр — на печать в рамку. Здесь важна ровная
композиция и спокойные лица.

### 03 · Семья в кашемире — `kashmir.webp`

```
Family of three in soft camel and oatmeal cashmere, warm beige seamless studio
background, large window light from the right, relaxed embrace, father holding
his daughter slightly lifted, muted warm palette, soft natural shadows,
editorial fashion feel, 85mm f/2, film grain, vertical 4:5, no text
```

Смысл: тот же каст, но «дорогая» одежда и свет — показывает, что образ
про фактуру ткани, а не про декорации.

### 04 · Фотобудка с ребёнком — `fotobudka.webp`

```
Single photo booth frame with a white paper border, mother and five-year-old
daughter laughing with wide open smiles, direct on-camera flash, slightly
overexposed highlights, warm black-and-white with a beige tint, playful candid
moment, tiny motion blur, vintage photobooth look, vertical 4:5, no text
```

Смысл: единственный «смешной» кадр в каталоге, он снимает напряжение
«получится ли у меня». Кадр в полоске из четырёх тоже допустим, но генераторы
часто ломают полоску и лепят буквы — безопаснее одно окно с белой рамкой.

### 05 · Осенний парк — `osennij-park.webp`

```
Autumn park family walk: mother, father and five-year-old daughter in warm
wool coats on a path covered with golden birch leaves, low warm sunlight
backlighting their hair, shallow depth of field with bokeh of amber foliage,
cinematic amber grade, natural candid moment, 85mm f/2, vertical 4:5, no text
```

Смысл: уличный сценарий, «мы просто гуляли». Важен контровой свет в волосах.

### 06 · Мамины объятия — `maminy-obyatiya.webp`

```
Mother hugging her five-year-old daughter close, foreheads touching, eyes
closed, warm low window light in a dim room, emotional intimate moment,
deep soft shadows, desaturated warm palette, skin texture visible,
85mm f/2, film grain, vertical 4:5, no text
```

Смысл: кадр «про чувство», без улыбок в камеру. Хорошо работает в соцсетях
и на обложках подборок.

### 07 · Пионы и кружево — `piony.webp`

```
Mother and daughter with blush peonies, powder pink palette, delicate lace
details on the daughter's dress, diffused daylight, flowers in the foreground
out of focus, tender expression, soft pastel shadows, editorial still-life
mood in a portrait, 85mm f/2, film grain, vertical 4:5, no text
```

Смысл: «весенний» образ, подарок на 8 марта и день рождения. Розовый —
единственный тёплый акцент, который не спорит с золотом сайта.

### 08 · Утро в спальне — `utro.webp`

```
Young mother alone in a sunlit bedroom, white linen shirt, hair loose, sitting
on the edge of the bed with a ceramic cup, soft morning light through curtains,
quiet contemplative mood, lifestyle editorial, muted warm palette, 50mm f/1.8,
film grain, vertical 4:5, no text
```

Смысл: образ «для себя», без ребёнка. Показывает, что можно сниматься одной.

### 09 · Папина опора — `papina-opora.webp`

```
Father (37, short dark hair, light stubble, charcoal sweater) standing with his
five-year-old daughter in front of a large window in a dark green-brown room,
strong rim light on their hair, father's hand on her shoulder, protective calm
mood, deep shadows, graphic composition, 85mm f/2, vertical 4:5, no text
```

Смысл: первый «папин» образ. Свет из окна — единственный источник, поэтому
фон уходит в темноту.

### 10 · Плечом к плечу — `plechom-k-plechu.webp`

```
Father and daughter standing shoulder to shoulder against a cool grey-blue
wall, hard directional light creating one crisp shadow, minimal styling,
quiet dignity, near-monochrome frame with warm skin tones, editorial
portrait, 85mm f/2.8, film grain, vertical 4:5, no text
```

Смысл: холодный кадр в тёплом каталоге — нужен, чтобы сетка не сливалась
в бежевое пятно.

### 11 · Зимний свет — `zimnij.webp`

```
Family of three in icy blue winter light by a snow-covered window, warm wool
coats and knit hats, cold blue ambience against warm skin tones, frost on the
glass, visible breath, quiet winter mood, cinematic teal-and-amber grade,
50mm f/2, vertical 4:5, no text
```

Смысл: сезонный образ. Холодный фон + тёплые лица — контраст, который
держится на тёмной странице.

### 12 · Новогодний вечер — `novogodnij.webp`

```
Family of three by a Christmas tree at night, warm golden bokeh from string
lights, mother in a deep green velvet dress, father in a dark suit, daughter in
a party dress, intimate warm light on faces, dark room, festive but restrained,
85mm f/1.8, vertical 4:5, no text
```

Смысл: главный сезонный образ, декабрь — пик спроса. Гири И НЕ должно быть
много: ёлка размыта, лица освещены.

### 13 · Ночь у окна — `noch-u-okna.webp`

```
Woman in her forties standing by a dark window at night, warm lamp light on one
side of her face, city lights as soft bokeh outside, dark velvet dress,
contemplative expression, chiaroscuro lighting, 85mm f/1.8, film grain,
vertical 4:5, no text
```

Смысл: образ для взрослой аудитории — «портрет для мамы», подарок родителям.

### 14 · Классический портрет — `klassicheskij.webp`

```
Classic studio portrait of a woman, Rembrandt lighting with a soft triangle on
the cheek, dark olive-brown backdrop, black dress, pearl earrings, calm
confident gaze, fine art portrait, visible skin texture, 85mm f/4,
vertical 4:5, no text
```

Смысл: «музейный» кадр. Отличается от «ювелирного» более мягким светом и
открытым лицом.

### 15 · Ювелирный портрет — `yuvelirnyj.webp`

```
Jewelry editorial portrait: woman against black velvet, single narrow beam of
warm light, gold earrings catching the light, deep shadows, half of the face in
darkness, luxury restrained mood, 100mm macro, vertical 4:5, no text
```

Смысл: самый «дорогой» кадр каталога, перекликается с логотипом-кольцом.

---

## 5. Пара «до / после» для первого экрана

Здесь критично, чтобы это был **один и тот же человек**. Делается в два шага:
сначала «до», потом тот же кадр переделывается в «после» (image-to-image или
референс лица).

### `do.webp` — фото с телефона

```
Casual phone selfie of a woman, 34, dark blonde hair, no makeup, standing
against a plain grey wall in a dim room, flat overhead light, slightly washed
out, mild sensor noise, phone wide-angle lens, unflattering angle, ordinary
amateur photo, vertical 4:5, no text
```

### `posle.webp` — тот же человек в образе

```
Same woman, now a studio portrait: soft warm key light from the left, cream
linen backdrop, hair softly styled, subtle natural makeup, cashmere knit,
calm confident expression, editorial photograph, 85mm f/2, film grain,
vertical 4:5, no text
```

Если сервис умеет «edit image» (Flux Kontext, Nano Banana, любой face swap) —
загружайте `do.webp` как исходник и просите: *«same person, same pose, change
lighting to soft warm studio light, swap background to cream linen, tidy the
hair, add subtle makeup»*. Так сохранится лицо, а разница будет читаться.

---

## 6. Как адаптировать под сервис

| Сервис | Что дописать к промту |
|---|---|
| **Midjourney v7** | `--ar 4:5 --style raw --v 7`; для консистентности каста `--cref <ссылка>` и `--cw 100` |
| **Flux 1.1 Pro / Kontext** | ничего, пишите обычным текстом; для «после» — режим редактирования с референсом |
| **Nano Banana (Gemini)** | «Use the attached photo of this family as reference. Keep faces identical, change only light, wardrobe and background» |
| **Seedream / Krea / Freepik** | тот же английский текст, добавить `4:5 aspect ratio`, включить reference image |
| **Kandinsky / YandexART** | сократить до 2 предложений по-русски: «студийный семейный портрет, мама, папа и девочка 5 лет, тёплый мягкий свет, бежевый фон, плёночное зерно, вертикальный кадр» |
| **Stable Diffusion (локально)** | те же промты + негатив из раздела 3, `--ar` через размер 896×1152 |

Русские сервисы (Kandinsky, YandexART) доступны без VPN, но лица и дети у них
заметно слабее — годятся для фонов и черновиков, не для финального каталога.

---

## 7. Чек-лист приёмки кадра

Прежде чем класть файл в `img/`:

- [ ] пропорции ровно 4:5, разрешение ≥ 900×1125;
- [ ] нижняя треть темнее, лицо выше неё;
- [ ] нет текста, логотипов, рамок, водяных знаков;
- [ ] руки целые (пальцев ровно пять, без слияний);
- [ ] у людей одного кадра согласованные лица (у ребёнка нет «взрослых» черт);
- [ ] нет лишних людей и зеркальных дублей на фоне;
- [ ] цвет совпадает с соседними кадрами (тёплый, приглушённый, без неона);
- [ ] вес ≤ 200 КБ после WebP;
- [ ] имя файла — строчными, как в таблице раздела 1.

Проверить всё разом:

```powershell
cd C:\Users\oks\Documents\deepseek-harness\default-workspace\mirana-landing
python scripts\check_images.py
```

Скрипт сверит пропорции, вес, формат и наличие всех 17 файлов из `index.html`.

---

## 8. Кто это лучше сделает

### Порядок, в котором стоит пробовать

**1. Ваши собственные кадры (лучший вариант, 0 ₽).**
В каталоге уже 26 шаблонов и есть результаты клиентов. Отберите 15 работ,
где люди выглядят естественно, и получите у клиентов письменное согласие
на публикацию. Это единственные изображения, которые одновременно:
показывают реальное качество продукта, не вызывают вопросов «а это точно я
буду?» и не требуют генерации. Всё остальное — компромисс.

**2. AI-фотограф-исполнитель (быстро и ровно, 300–900 ₽ за кадр).**
Человек, который уже умеет держать одного и того же персонажа в серии.
Заказ на Kwork / FL.ru / в профильных Telegram-каналах: «15 кадров 4:5,
один каст (мама 34, папа 37, дочь 5), тёплая палитра, единый свет, WebP».
Бюджет 5–8 тыс ₽ за весь набор, срок 1–3 дня, правки обычно включены.
Плюс: вам не надо разбираться в моделях. Минус: качество зависит от человека —
просите портфолио именно серий, а не одиночных картинок.

**3. Сгенерировать самому на Flux Kontext или Nano Banana (0–20 $/мес).**
Лучший баланс «фотореализм + одинаковые лица»: оба умеют держать референс.
Flux Kontext особенно хорошо переделывает один и тот же кадр в разные образы —
ровно то, что нужно для 15 картинок с одной семьёй.

**4. Midjourney v7 (10–30 $/мес).**
Самые красивые одиночные кадры, но лица «глянцевые», а консистентность каста
держится хуже. Хорош для атмосферных образов без крупных лиц (осенний парк,
ночь у окна) и для быстрых идей.

**5. Реальный фотограф (15–40 тыс ₽ за смену).**
Дорого и долго, но даёт настоящих людей и запас кадров на год вперёд.
Имеет смысл, если планируете офлайн-рекламу или хотите полностью уйти от
вопросов «это нейросеть?».

**6. Фотосток (Pexels, Unsplash) — не рекомендую.**
Бесплатно, но: лица узнаваемы, модели не давали согласия на рекламу
конкретного бренда, и все эти кадры уже видели в чужих рекламах. Ваш бриф
прямо запрещает «стоковый нейросетевой» вид.

### Сравнение

| Кто | Качество | Цена | Срок | Риск |
|---|---|---|---|---|
| Свои кадры | ★★★★★ | 0 ₽ | 1 день | нужно согласие клиентов |
| AI-фотограф | ★★★★ | 5–8 тыс ₽ | 1–3 дня | зависит от исполнителя |
| Flux Kontext / Nano Banana самому | ★★★★ | 0–20 $ | 2–4 часа | нужен навык промтинга и отбора |
| Midjourney | ★★★★ | 10–30 $ | 1–2 часа | лица «кукольные», каст плывёт |
| Kandinsky / YandexART | ★★ | 0 ₽ | 1–2 часа | дети и руки выходят плохо |
| Реальный фотограф | ★★★★★ | 15–40 тыс ₽ | 3–7 дней | дорого, нужны модели |
| Фотосток | ★★★ | 0 ₽ | час | юридический риск, «стоковый» вид |

### Короткий вывод

Сначала — **отобрать 15 своих работ**. Если каких-то образов нет, добить их
**Flux Kontext / Nano Banana** по референсу одной «семьи» (промты выше уже
написаны под это). Если не хочется возиться самому — **AI-фотограф за 5–8 тыс ₽**
с этим же файлом в руках: там всё готово, включая негатив и чек-лист.

---

## 9. Юридические мелочи

- Реальные фото клиентов — только с письменным согласием, для детей — от
  родителя. Согласие храните, а не «держите в голове».
- Сгенерированные лица безопаснее по правам, но **не выдавайте их за работы
  клиентов** и не подписывайте «наши клиенты».
- Платный тариф Midjourney и Flux Pro дают коммерческие права; у бесплатных
  тарифов условия меняются — проверьте перед публикацией.
- Если появится реклама в РФ с реальными детьми — понадобится согласие
  законного представителя.

---

## 10. Что сделать с готовыми файлами

1. Переименовать по таблице раздела 1, положить в `img/`.
2. Прогнать `python scripts/check_images.py`.
3. Открыть `index.html` локально и посмотреть галерею — глазами, на телефоне.
4. Закоммитить и запушить:
   ```powershell
   git add img
   git commit -m "реальные кадры образов"
   git push
   ```
5. Через минуту проверить сайт на Pages и в Amvera, если он подключён.

---

## 11. Генерация через Ofox (как это устроено)

Ofox — OpenAI-совместимый шлюз: тот же ключ, что в боте
(`api.ofox.ai/v1`, модель `openai/gpt-image-2.6-flare`, размер `1024x1280` —
это ровно 4:5).

### Ключ

Один раз положите ключ в файл `.secrets/ofox.key` (папка в `.gitignore`,
в репозиторий не попадёт):

```
sk-...
```

Скрипт ищет ключ по порядку: `--key` → переменная `OFOX_API_KEY` →
`.secrets/ofox.key` → `~/.ofox/key`.

### Команды

```powershell
# 1. проверить ключ и увидеть модели (0 токенов)
python scripts/ofox_gen.py --check

# 2. план: что будет сгенерировано и сколько вызовов (0 токенов)
python scripts/ofox_gen.py --dry-run

# 3. один кадр (1 вызов)
python scripts/ofox_gen.py --only noch-u-okna --yes

# 4. всё, чего ещё нет (по 1 вызову на кадр)
python scripts/ofox_gen.py --yes

# 5. контактный лист для проверки глазами
python scripts/ofox_gen.py --sheet
```

### Правила экономии

- **Один образ = один вызов.** Повторных попыток и «на всякий случай ещё раз»
  нет: скрипт пропускает то, что уже сгенерировано.
- Перегенерировать можно только явно: `--only <имя> --force --yes`.
- Жёсткий предел — `--max-total` (по умолчанию 40 вызовов за всё время);
  при превышении скрипт останавливается, пока не поднимете лимит.
- Каждый вызов пишется в `img/_raw/_calls.jsonl`, счётчик — в `_calls.json`.
- `--yes` обязателен: случайно потратить токены нельзя.

### После проверки

```powershell
# перенести одобренные кадры на сайт: кроп 4:5, 900×1125, WebP q82
python scripts/promote.py len-i-shtory kashmir --yes

# затем проверить, что всё сходится
python scripts/check_images.py

# и отправить на хостинг
git add img && git commit -m "фото образов" && git push
```

`promote.py --all --yes` переносит всё, что есть в `img/_raw/`.
`promote.py --all --yes --push` заодно коммитит и пушит.

### План Б

Если модель откажется рисовать ребёнка в кадре — заменяем такие образы на
взрослые сценарии или на кадры «со спины / в объятиях, лицо ребёнка не видно»
(это честно и для рекламы безопаснее). Формулировка: `seen from behind,
over the shoulder`. Если `generations` для модели недоступен — пробуем
`google/gemini-nano-banana-2.1` или `volcengine/doubao-seedream-5.5`,
они есть в списке моделей Ofox.
