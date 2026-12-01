"""Схема каждого недельного слоя: общие магазины повторены для читаемости."""
from html import escape


def draw_week(data, arcs, flow, week, path):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="318" viewBox="0 0 1120 318">',
             '<title>Базовый поток, неделя %d</title>' % (week + 1),
             '<rect width="100%" height="100%" fill="white"/>',
             '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#546875"/></marker></defs>']

    def label(x, y, value, size=14, color="#213343", bold=False):
        parts.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{size}" '
                     f'fill="{color}" font-weight="{700 if bold else 400}">{escape(str(value))}</text>')

    label(16, 25, f"Неделя {week + 1}    ·    Базовый план", 20, bold=True)
    label(16, 49, "На каждой дуге: поток / ёмкость, т. Цветом показаны положительные потоки.")
    for i, received in enumerate(data["receipts"][week]):
        left = 16 + 369*i
        node = f"С{i+1}.{week+1}"
        label(left, 81, f"Склад {i+1}    ·    поступило {received} т", 15, bold=True)
        parts.append(f'<rect x="{left}" y="184" width="53" height="29" rx="5" fill="#e5eef1"/>')
        label(left+8, 204, node)
        outgoing = [(a, x) for a, x in zip(arcs, flow, strict=True) if a.tail == node]
        for j, (a, value) in enumerate(outgoing):
            y = 108 + j*44
            color = "#216454" if value > 1e-7 else "#a6b0b4"
            parts.append(f'<line x1="{left+54}" y1="199" x2="{left+191}" y2="{y}" '
                         f'stroke="{color}" stroke-width="{2.5 if value > 1e-7 else 1}" marker-end="url(#arrow)"/>')
            label(left+197, y+5, a.head, 14, color, True)
            label(left+267, y+5, f"{value:g} / {a.capacity:g}", 14, color)
    label(16, 309, "Магазин с одним и тем же номером и неделей — одна вершина. Нижняя дуга ведёт к следующей неделе или в конечный запас.", 13)
    path.write_text("\n".join(parts + ["</svg>"]) + "\n", encoding="utf-8")
