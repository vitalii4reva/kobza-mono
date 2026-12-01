# Kobza Mono

Моноширинний шрифт для коду й терміналу з повною українською абеткою.

```
let пісня = "Світанок";   // ґ є і ї ʼ №
Чуєш їх, доцю, га? Кумедна ж ти, прощайся без ґольфів!
```

> **Стан:** у роботі. Перші збірки й зразки з'являться в цьому репозиторії найближчим часом.

## Що це

Kobza Mono виріс з [Envy Code R](https://github.com/damieng/envy-code-r) Деміена Ґарда: улюбленого багатьма
шрифту для програмування, у якому ніколи не було кирилиці. Латиниця, цифри й символи взяті з оригіналу без
змін, а кирилицю намальовано в тій самій конструкції: ті самі штрихи, пропорції й ширина знака.

- Повна українська абетка: Ґ Є І Ї, апостроф ʼ, знак №.
- Решта базової кирилиці (U+0400–U+045F), щоб інші мови не підставлялися з чужого шрифту.
- Звичайний, жирний і курсив, з традиційними курсивними формами кириличних літер.
- Версія з піктограмами [Nerd Fonts](https://www.nerdfonts.com/) для терміналу.

## Встановлення

Готові файли лежатимуть у `fonts/ttf/`. На macOS відкрийте `.ttf` і натисніть «Встановити», або скопіюйте файли
в `~/Library/Fonts/`. У Ghostty:

```
font-family = Kobza Mono
```

Для сайтів є `fonts/webfonts/*.woff2`.

## Збірка з джерел

```
scripts/build.sh
```

Скрипт створює віртуальне середовище Python у `.venv`, збирає шрифти з `sources/*.ufo` у `fonts/` і перевіряє,
що всі знаки на місці й однакової ширини (`scripts/check.py`).

## Ліцензія

[SIL Open Font License 1.1](OFL.txt). Шрифт можна вільно використовувати, змінювати, вбудовувати й поширювати,
зокрема в комерційних продуктах; продавати сам шрифт окремо не можна. Kobza Mono є зміненою версією Envy Code R;
назва «Envy Code R» зарезервована за оригіналом і тут не використовується. Історія змін: [FONTLOG.txt](FONTLOG.txt).

---

## English

Kobza Mono is a monospaced coding and terminal font with full Ukrainian Cyrillic. It is a Modified Version of
[Envy Code R](https://github.com/damieng/envy-code-r) by Damien Guard, which never had Cyrillic. The Latin,
digits and symbols are the original's; the Cyrillic is drawn in the same construction. Regular, Bold and Italic,
plus a Nerd Fonts build for terminals. Status: work in progress.

Licensed under the [SIL Open Font License 1.1](OFL.txt). "Envy Code R" is a Reserved Font Name of the original
and is not used by this font. Thanks to Damien Guard for releasing Envy Code R's sources under the OFL.
