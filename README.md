# Kobza Mono

Моноширинний шрифт для коду й терміналу з повною українською абеткою.

![Kobza Mono у терміналі](specimen/hero.png)

## Що це

Kobza Mono виріс з [Envy Code R](https://github.com/damieng/envy-code-r) Деміена Ґарда: улюбленого багатьма
шрифту для програмування, у якому ніколи не було кирилиці. Латиниця, цифри й символи взяті з оригіналу без
змін, а кирилицю намальовано в тій самій конструкції: ті самі штрихи, пропорції й ширина знака.

- Повна українська абетка: Ґ Є І Ї, апостроф ʼ, знак №, лапки «», тире.
- Решта базової кирилиці (U+0400–U+045F), щоб інші мови не підставлялися з чужого шрифту.
- Звичайний, жирний і курсив, з курсивними формами кириличних літер (д, т, и в курсиві пишуться від руки).
- Хінтинг для чітких літер на малих розмірах у Windows і Linux.

![Три накреслення](specimen/styles.png)

На 14 px, як зазвичай у терміналі:

![14 px](specimen/small.png)

## Встановлення

Файли лежать у `fonts/ttf/` (для системи), `fonts/nerd/` (з піктограмами Nerd Fonts для терміналу) і
`fonts/webfonts/` (woff2 для сайтів).

- **macOS:** відкрийте `.ttf` і натисніть «Встановити», або скопіюйте файли в `~/Library/Fonts/`.
- **Linux:** скопіюйте в `~/.local/share/fonts/` і виконайте `fc-cache -f`.
- **Windows:** правою кнопкою по файлу, «Встановити для всіх користувачів».

Ghostty, з піктограмами для prompt і файлових менеджерів (версія з `fonts/nerd/`):

```
font-family = KobzaMono Nerd Font Mono
```

Без піктограм: `font-family = Kobza Mono`. Якщо ви вже користуєтеся Envy Code R з піктограмами Nerd Fonts,
Kobza Mono можна додати другим рядком: Ghostty візьме з нього лише кириличні літери, яких бракує в першому шрифті.

```
font-family = EnvyCodeR Nerd Font
font-family = Kobza Mono
```

VS Code: `"editor.fontFamily": "Kobza Mono"`. На сайті:

```css
@font-face { font-family: "Kobza Mono"; src: url("KobzaMono-Regular.woff2") format("woff2"); }
```

## Збірка з джерел

```
scripts/build.sh
```

Скрипт створює віртуальне середовище Python у `.venv`, збирає шрифти з `sources/*.ufo` у `fonts/`, перевіряє,
що всі знаки на місці й однакової ширини (`scripts/check.py`), і малює зразки (`scripts/specimen.py`). Кирилиця
описана кодом у `scripts/cyrillic.py`: кожна літера складається з тих самих штрихів, що й латиниця оригіналу.
Версія з піктограмами Nerd Fonts збирається, якщо встановлено `fontforge` (`brew install fontforge`):
скрипт завантажує [font-patcher](https://github.com/ryanoasis/nerd-fonts) і додає всі набори піктограм
однієї ширини зі знаком. Піктограми мають власні вільні ліцензії, перелічені в репозиторії Nerd Fonts.

## Ліцензія

[SIL Open Font License 1.1](OFL.txt). Шрифт можна вільно використовувати, змінювати, вбудовувати й поширювати,
зокрема в комерційних продуктах; продавати сам шрифт окремо не можна. Kobza Mono є зміненою версією Envy Code R;
назва «Envy Code R» зарезервована за оригіналом і тут не використовується. Історія змін: [FONTLOG.txt](FONTLOG.txt).

---

## English

Kobza Mono is a monospaced coding and terminal font with full Ukrainian Cyrillic. It is a Modified Version of
[Envy Code R](https://github.com/damieng/envy-code-r) by Damien Guard, which never had Cyrillic. The Latin,
digits and symbols are the original's; the Cyrillic (Ukrainian plus the rest of U+0400–U+045F) is drawn in the
same construction. Regular, Bold and Italic with true italic Cyrillic forms; TTF in `fonts/ttf/`, Nerd Font
Mono variants with icons in `fonts/nerd/`, WOFF2 in `fonts/webfonts/`. Build from source with `scripts/build.sh`.

Licensed under the [SIL Open Font License 1.1](OFL.txt). "Envy Code R" is a Reserved Font Name of the original
and is not used by this font. Thanks to Damien Guard for releasing Envy Code R's sources under the OFL.
