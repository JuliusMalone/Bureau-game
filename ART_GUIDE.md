# Свой арт для «Бюро Правок»

## Куда класть
`Bureau\dist\assets\` — рядом с `Bureau.exe`. Форматы: png, jpg, webp. Перезапустите игру.
Чтобы вернуть мою графику, уберите файл из папки.

## Что можно заменить

| Имя файла | Что это | Размер |
|---|---|---|
| `lunin`, `graver`, `drozd`, `holm`, `sobol`, `agata`, `vers` | посетители по пояс | любой, лучше квадрат 1024×1024 |
| `desk` | стол, вид строго сверху | широкий, 16:6 (в игре 1280×458) |
| `wall` | стена конторы без окна и людей | очень широкий, около 5:1 (в игре 1280×264) |

Фон у портретов убирать не нужно, если он **ровный одноцветный**: игра вырежет его сама.
Просите ярко-зелёный фон: он не совпадает с цветами одежды.
Окно, часы, календарь, лампу и окошко приёма игра рисует поверх стены сама.

## Запросы для генератора картинок
Вставляйте **общий стиль** + строку персонажа. Для единого вида делайте всех в одном сервисе и одном чате.

**Общий стиль:**
```
detailed pixel art portrait, 1950s Eastern European city, muted warm palette, dramatic side light from a desk lamp, chest-up, facing the viewer, centered, plain solid bright green background, no text, no frame
```

**Персонажи:**
- `lunin`: `very old man, grey beard, deep wrinkles, worn brown felt hat, old brown coat, tired kind eyes`
- `graver`: `nervous young-looking man about thirty, dark slicked hair, round glasses, navy suit, red tie, smug thin smile`
- `drozd`: `rough man, stubble, scar on cheek, sweating, dark hat pulled low, dark worn jacket, hostile stare`
- `holm`: `young woman, long auburn hair, dark red coat, ochre scarf, hopeful nervous smile`
- `sobol`: `middle-aged man, tanned face, stubble, black cap, olive work jacket, evasive eyes`
- `agata`: `elderly widow, grey-brown hair, black mourning coat and dark shawl, red tired eyes`
- `vers`: `sharp young woman, black bob haircut, round glasses, teal coat and hat, calm searching gaze`

**Стол:**
```
detailed pixel art, top-down view of an old clerk's wooden desk with a large dark green blotter in the center, scratches and ink stains, no papers, no objects, warm lamp light, wide image
```

**Стена:**
```
detailed pixel art, front view of a 1950s government office wall, faded green patterned wallpaper, dark wooden wainscot at the bottom, no windows, no people, no text, very wide panorama
```

## Советы
- Если вокруг волос осталась зелёная кайма, уберите фон в любом редакторе фона и сохраните PNG.
- Проверьте условия сервиса, если захотите продавать игру: не все разрешают коммерческое использование.
- Художнику отдайте эту таблицу и кадр из игры.

## Музыка
Положите файл `music.ogg`, `music.mp3` или `music.wav` в `Bureau\dist\assets\` и перезапустите игру. Он будет играть по кругу, громкость - ползунок «МУЗЫКА» в настройках.
