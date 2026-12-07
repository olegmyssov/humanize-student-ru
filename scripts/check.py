#!/usr/bin/env python3
"""Счётная часть самопроверки скила humanize-student-ru.

  check.py ФАЙЛ               шлюз: следы чата, кавычки, тире, клише, ритм
  check.py --facts ДО ПОСЛЕ   сверка: числа, ссылки [..], цитаты «..»

Вместо ФАЙЛ можно «-» (stdin). Скрипт считает и находит кандидатов,
решение по каждому кандидату принимает агент. Python 3.8+, только stdlib.
"""
import argparse
import re
import sys
from collections import Counter

L = "A-Za-zА-Яа-яЁё"
WORD = re.compile(rf"\d+(?:[.,]\d+)*|[{L}]+(?:-[0-9{L}]+)*")
CIT = re.compile(r"\[[^\[\]]{1,60}\]")
ABBR = {"т", "е", "д", "п", "пп", "др", "г", "гг", "в", "вв", "с", "см", "ср",
        "рис", "табл", "им", "ст", "ч", "тыс", "руб", "млн", "млрд", "напр",
        "проф", "акад", "доц", "англ", "лат", "ок", "изд", "ред", "гл", "разд",
        "прим", "сост", "стр", "кв", "обл", "ул", "соч"}
END_ABBR = re.compile(r"(?:и\s+т\.\s?[дп]|и\s+др)\.$")
SENT_END = re.compile(r"[.!?…]+[»\"”)\]]*(?=\s|$)")
LIST_ITEM = re.compile(r"^\s*(?:\d+[.)]|[а-яa-z]\)|[-–—•·*+])\s")
CAPTION = re.compile(r"^\s*(?:Рисунок|Рис\.|Таблица|Табл\.)\s*[\dА-Я]")

# (метка, регулярка) — по тексту в нижнем регистре, «ё» заменена на «е»
G1 = [
    ("в современном … мире", r"в\s+современном\s+(?:[а-я-]+\s+){0,2}мире"),
    ("в эпоху цифровизации", r"в\s+эпоху\s+цифров"),
    ("не секрет", r"не\s+секрет"),
    ("трудно переоценить", r"(?:трудно|сложно|невозможно)\s+переоцени"),
    ("нельзя недооценивать", r"нельзя\s+недооцени"),
    ("играет … роль", r"игра[а-я]*\s+(?:[а-я]+\s+){0,2}(?:ключев|важн|решающ|немаловажн|"
                      r"значим|центральн|огромн|существенн|ведущ)[а-я]*\s+рол"),
    ("… роль играет", r"(?:ключев|важн|решающ|немаловажн)[а-я]*\s+рол[а-я]*\s+игра"),
    ("неотъемлемая часть", r"неотъемлем[а-я]*\s+част"),
    ("краеугольный камень", r"краеугольн"),
    ("служит фундаментом", r"служ[а-я]*\s+(?:[а-я]+\s+)?фундамент"),
    ("открывает возможности", r"открыва[а-я]*\s+(?:[а-я]+\s+){0,2}(?:возможност|горизонт|перспектив)"),
    ("свидетельствует о важности", r"свидетельств[а-я]*\s+о\s+(?:важност|значимост)"),
    ("знаменует", r"знаменует"),
    ("неизгладимый след", r"неизгладим"),
    ("вызовы (калька)", r"\bвызов(?:ы|ов|ами|ах|ам)\b"),
    ("ландшафт (если не термин)", r"ландшафт"),
    ("экосистема (если не термин)", r"экосистем"),
    ("адресовать проблему", r"адресова[а-я]*\s+(?:[а-я]+\s+)?(?:проблем|вопрос|задач)"),
    ("критически важный", r"критически\s+важн"),
    ("на ежедневной основе", r"на\s+ежедневной\s+основе"),
    ("погрузиться в", r"(?:погруз|углуб)[а-я]*\s+в\s+(?:тем|изучени|мир|вопрос|детал|анализ)"),
    ("ключевые выводы", r"ключевые\s+выводы"),
    ("многогранный", r"многогранн"),
    ("синергия", r"синерги"),
    ("бесшовный", r"бесшовн"),
    ("давайте …", r"\bдавайте\b"),
    ("рассмотрим подробнее", r"рассмотрим\s+(?:это\s+)?подробнее"),
    ("важно понимать", r"важно\s+понимать"),
    ("стоит помнить", r"стоит\s+помнить"),
    ("с уверенностью сказать", r"с\s+уверенностью\s+(?:сказать|утверждать|констатировать)"),
    ("подводя итог вышесказанному", r"подводя\s+итог\s+вышесказанн"),
    ("надеюсь", r"\bнадеюсь\b"),
    ("вот … текст", r"(?:^|\n)\s*вот\s+(?:переработанн|исправленн|обновленн|ваш|итогов)"),
    ("уникальный", r"\bуникальн"),
    ("инновационный", r"\bинновационн"),
    ("революционный", r"\bреволюционн"),
    ("беспрецедентный", r"\bбеспрецедентн"),
    ("колоссальный", r"\bколоссальн"),
    ("поистине", r"\bпоистине\b"),
    ("невероятно", r"\bневероятн"),
]
VAGUE = re.compile(
    r"(?:многие|ряд|некоторые|большинство)\s+(?:[а-я]+\s+)?(?:исследовател|учен|автор|эксперт|специалист)"
    r"|исследования\s+показ|эксперты\s+(?:отмечают|считают|полагают|утверждают)"
    r"|по\s+мнению\s+(?:многих\s+)?(?:экспертов|специалистов|исследователей|ученых)"
    r"|как\s+известно")
ADJ = r"(?:ый|ий|ая|яя|ое|ее|ые|ие|ого|его|ой|ей|ому|ему|ым|им|ыми|ими|ых|их|ую|юю)\b"
# (метка, регулярка, лимит на 1000 слов; None — лимит 1 на весь текст)
G2 = [
    ("таким образом", r"таким\s+образом", 1),
    ("следует/важно отметить", r"(?:следует|стоит|важно|необходимо|нужно)\s+(?:также\s+)?(?:отметить|подчеркнуть)", 1),
    ("не только…, но и", r"не\s+только\b[^.!?]{1,150}?\bно\s+и\b", 1),
    ("кроме того", r"кроме\s+того", 1),
    ("более того", r"более\s+того", 1),
    ("помимо этого", r"помимо\s+(?:этого|того)", 1),
    ("вместе с тем", r"вместе\s+с\s+тем", 1),
    ("в свою очередь", r"в\s+свою\s+очередь", 1),
    ("при этом", r"при\s+этом", 1),
    ("позволяет", r"\bпозволя", 2),
    ("способствует", r"\bспособству", 2),
    ("обеспечивает", r"\bобеспечива", 2),
    ("в рамках", r"в\s+рамках", 2),
    ("в контексте", r"в\s+контексте", 2),
    ("ключевой", r"\bключев" + ADJ, 2),
    ("значительный", r"\bзначительн" + ADJ, 2),
    ("эффективный", r"\bэффективн" + ADJ, 2),
    ("комплексный", r"\bкомплексн" + ADJ, 2),
    ("современный", r"\bсовременн" + ADJ, 2),
    ("приобретает всё большую актуальность", r"приобрета[а-я]*\s+(?:все\s+)?(?:большую|особую)\s+актуальн", None),
    ("в заключение / подводя итог", r"в\s+заключение|подводя\s+итог", None),
]
OPENERS = re.compile(r"(?:таким\s+образом|кроме\s+того|более\s+того|помимо\s+(?:этого|того)|вместе\s+с\s+тем|"
                     r"в\s+свою\s+очередь|при\s+этом|(?:следует|стоит|важно|необходимо)\s+отметить)")
NOT_BUT = [
    ("не X, а Y", r"\bне\s+[^.,;:!?«»]{1,60}?,\s*а\s"),
    ("не просто", r"\bне\s+просто\b"),
    ("это не …, это", r"\bэто\s+не\s+[^.;:!?]{1,60}?[,—–]\s*это\b"),
    ("речь идет не о", r"речь\s+ид[её]т\s+не\s+о"),
]
COLON_REVEAL = re.compile(r"(?:ответ|вывод|причина|суть|проблема|решение|секрет|итог)\s+"
                          r"(?:прост|очевид|таков|один|одна|в\s+том)[а-я]*\s*:")
MARKDOWN = [
    ("**жирный**", r"\*\*[^*\n]+\*\*|__[^_\n]+__"),
    ("# заголовок", r"(?m)^\s{0,3}#{1,6}\s"),
    ("* или + в начале строки", r"(?m)^\s*[*+]\s"),
    ("обратные кавычки", r"`"),
    ("эмодзи", "[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u2705]"),
]


def read(path):
    if path == "-":
        return sys.stdin.read()
    with open(path, encoding="utf-8") as f:
        return f.read()


def norm(text):
    """Нижний регистр и «ё»→«е» без сдвига позиций."""
    return "".join(c.lower() if len(c.lower()) == 1 else c for c in text).replace("ё", "е")


def paragraphs(text):
    """Абзац — строка; строку, перенесённую посреди фразы, склеить со следующей."""
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    out = []
    for line in (x.strip() for x in text.split("\n")):
        prev = out[-1] if out else ""
        if line and prev and line[0].islower() and not LIST_ITEM.match(line) \
                and not re.search(r"[.!?:;…»)\]]$", prev):
            out[-1] = prev + " " + line
        else:
            out.append(line)
    return [x for x in out if x]


def is_heading(p):
    """Заголовок или вводная строка списка («Задачи исследования:»)."""
    return len(WORD.findall(p)) <= 12 and (p.endswith(":") or not re.search(r"[.!?;…»)\]]$", p))


def nwords(s):
    """Слова предложения без ссылок [N, с. X]; десятичное число — одно слово."""
    return len(WORD.findall(CIT.sub("", s)))


def split_sentences(par):
    out, start = [], 0
    for m in SENT_END.finditer(par):
        chunk = par[start:m.end()]
        tail = par[m.end():].lstrip()
        if tail and not (tail[0].isupper() or tail[0].isdigit() or tail[0] in "«\"„(–—-"):
            continue
        if m.group()[0] == "." and not END_ABBR.search(chunk.rstrip("»\"”)]")):
            last = re.search(rf"([{L}]+)\.$", par[start:m.start() + 1])
            if last:
                w = last.group(1)
                if w.lower() in ABBR or (len(w) == 1 and w.isupper()):
                    continue
        out.append(chunk.strip())
        start = m.end()
    if par[start:].strip():
        out.append(par[start:].strip())
    return [s for s in out if WORD.search(s)]


def ctx(text, a, b, pad=35):
    s = text[max(0, a - pad):b + pad].replace("\n", " ")
    return ("…" if a > pad else "") + s + ("…" if b + pad < len(text) else "")


def show(title, hits, limit=None, cap=12):
    n = len(hits)
    flag = "" if limit is None else (f"  (лимит {limit}) ← превышен" if n > limit else f"  (лимит {limit})")
    print(f"{title}: {n}{flag}")
    for h in hits[:cap]:
        print(f"    · {h}")
    if n > cap:
        print(f"    · … ещё {n - cap}")


def gate(text):
    pars = paragraphs(text)
    body = [p for p in pars if not (is_heading(p) or LIST_ITEM.match(p) or CAPTION.match(p))]
    total = len(WORD.findall(text))
    low = norm(text)
    print(f"слов: {total}, абзацев: {len(pars)} (из них текстовых {len(body)})\n")

    print("— следы чата и типографика —")
    for label, rx in MARKDOWN:
        show(label, [ctx(text, m.start(), m.end()) for m in re.finditer(rx, text)])
    lists = [p[:60] for p in pars if LIST_ITEM.match(p)]
    print(f"строк-пунктов списка: {len(lists)} (норма для задач и этапов; много — признак D)")
    labels = [p[:60] for p in body if re.match(r"^[А-ЯЁA-Z][^.:!?]{2,40}:\s+\S", p)]
    show("абзацы с ярлыком-двоеточием", labels)
    q = Counter(c for c in text if c in "«»„“”\"")
    bad_q = []
    if q['"']:
        bad_q.append(f'прямых кавычек " : {q[chr(34)]}')
    if q["”"] or q["“"] > q["„"]:
        bad_q.append(f"английских “ ”: {q['“'] - q['„'] + q['”']}")
    if q["«"] != q["»"]:
        bad_q.append(f"«ёлочки» без пары: « {q['«']}, » {q['»']}")
    show("кавычки не по норме", bad_q)
    dashes = [ctx(p, m.start(), m.end(), 30) for p in body for m in re.finditer(r"\s[—–]\s", p)]
    show("тире с пробелами — классифицировать: грамматическое / интонационное", dashes, cap=30)
    show("тире без пробелов между словами", [ctx(text, m.start(), m.end())
                                            for m in re.finditer(rf"[{L}]—[{L}]", text)])
    show("двоеточие-«раскрытие»", [ctx(text, m.start(), m.end()) for m in COLON_REVEAL.finditer(low)])

    print("\n— «не X, а Y» —")
    for label, rx in NOT_BUT:
        show(label, [ctx(text, m.start(), m.end()) for m in re.finditer(rx, low)])

    print("\n— клише, группа 1 (норма 0; «ландшафт», «экосистема» — снять, если термин) —")
    g1 = [(label, m) for label, rx in G1 for m in re.finditer(rx, low)]
    show("всего", [f"[{label}] {ctx(text, m.start(), m.end())}" for label, m in g1], cap=40)
    sents_all = [s for p in pars for s in split_sentences(p)]
    vague = [s[:120] for s in sents_all if VAGUE.search(norm(s)) and "[" not in s]
    show("расплывчатые ссылки без [N] в предложении", vague)

    print(f"\n— клише, группа 2 (лимит на 1000 слов; при {total} словах) —")
    over = 0
    for label, rx, per in G2:
        hits = [ctx(text, m.start(), m.end()) for m in re.finditer(rx, low)]
        if not hits:
            continue
        limit = 1 if per is None else max(1, int(per * total / 1000 + 0.5))
        over += len(hits) > limit
        show(label, hits, limit, cap=6)
    starts = []
    for p in body:
        m = OPENERS.match(norm(p))
        starts.append(re.sub(r"\s+", " ", m.group()) if m else None)
    rep = [f"абзацы {i + 1}–{i + 2}: «{a}»" for i, (a, b) in enumerate(zip(starts, starts[1:])) if a and a == b]
    show("одна связка открывает два абзаца подряд", rep)

    print("\n— риторические вопросы —")
    show("предложений с «?»", [s[:120] for s in sents_all if s.rstrip("»\"”)").endswith("?")])

    print("\n— ритм —")
    per_par = [[nwords(s) for s in split_sentences(p)] for p in body]
    lens = [x for pp in per_par for x in pp]
    words = sum(lens)
    print("длины по абзацам: " + " | ".join(" ".join(map(str, pp)) for pp in per_par))
    fails = []
    if words < 120 or len(lens) < 4:
        print("текст короче 120 слов или 4 предложений — условия ритма не проверяются")
    else:
        n = len(lens)
        rng = max(lens) - min(lens)
        band, x0 = max((sum(1 for y in lens if x <= y <= x + 9), x) for x in lens)
        triples = [i + 1 for i in range(n - 2) if max(lens[i:i + 3]) - min(lens[i:i + 3]) <= 4]
        need = max(1, round(words / 200))
        short = sum(1 for x in lens if x <= 8)
        checks = [
            (rng >= 20, f"1) размах {min(lens)}–{max(lens)} = {rng} (нужно ≥ 20)"),
            (band * 2 < n, f"2) в самой плотной полосе {x0}–{x0 + 9}: {band} из {n} (нужно < половины)"),
            (not triples, "3) тройки подряд с разницей ≤ 4: " + (", ".join(f"с предл. {i}" for i in triples) or "нет")),
            (short >= need, f"4) предложений до 8 слов: {short} (нужно ≥ {need})"),
        ]
        for ok, line in checks:
            print(("  ок   " if ok else "  НЕТ  ") + line)
            if not ok:
                fails.append(line[:2])
    plens = [len(pp) for pp in per_par if pp]
    if len(plens) >= 3:
        ok = max(plens) >= 2 * min(plens)
        print(("  ок   " if ok else "  НЕТ  ") + f"абзацы в предложениях: {plens} (самый длинный ≥ 2× самого короткого)")
        if not ok:
            fails.append("абзацы")
    print(f"\nитог механики: клише гр. 1 — {len(g1)}, расплывчатых ссылок — {len(vague)}, "
          f"превышений гр. 2 — {over}, условий ритма не выполнено — {len(fails)}")


NUM = re.compile(r"\d+(?:[.,]\d+)*(?:\s?%)?")
QUO = re.compile(r"«[^«»]{1,300}»")


def facts_of(text):
    c = Counter()
    for kind, rx in (("число", NUM), ("ссылка", CIT), ("цитата", QUO)):
        for m in rx.finditer(text.replace("\u00a0", " ")):
            v = re.sub(r"\s+", " ", m.group())
            if kind == "ссылка" and v.endswith("?]"):
                continue
            c[(kind, v)] += 1
    return c


def facts(before, after):
    a, b = facts_of(before), facts_of(after)
    for kind in ("число", "ссылка", "цитата"):
        na = sum(v for (k, _), v in a.items() if k == kind)
        nb = sum(v for (k, _), v in b.items() if k == kind)
        print(f"{kind}: было {na}, стало {nb}")
    lost, new = a - b, b - a
    show("пропали", [f"{k}: {v}" + (f" ×{n}" if n > 1 else "") for (k, v), n in sorted(lost.items())], cap=50)
    show("появились", [f"{k}: {v}" + (f" ×{n}" if n > 1 else "") for (k, v), n in sorted(new.items())], cap=50)
    marks = re.findall(r"\[[^\[\]]*\?\]", after)
    print(f"меток для автора: {len(marks)}" + (f" ({', '.join(sorted(set(marks)))})" if marks else ""))
    print("\nитог сверки: " + ("расхождений нет" if not lost and not new else "есть расхождения — проверить каждое"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", help="ФАЙЛ, или ДО ПОСЛЕ с --facts")
    ap.add_argument("--facts", action="store_true", help="сверить числа, ссылки и цитаты двух текстов")
    args = ap.parse_args()
    if args.facts:
        if len(args.files) != 2:
            ap.error("--facts принимает два файла: ДО ПОСЛЕ")
        facts(read(args.files[0]), read(args.files[1]))
    else:
        if len(args.files) != 1:
            ap.error("без --facts — один файл")
        gate(read(args.files[0]))


if __name__ == "__main__":
    main()
