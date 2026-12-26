import pandas as pd
from docx import Document
from analysis import *

doc = Document('performance_summary_template.docx')
k = product.loc[[i for i in product.index if 'Kymzora' in i][0]]
rest = df[~df['product'].str.contains('Kymzora')].groupby('month').revenue_inr.sum()
rest_growth = (rest['2026-10'] / rest['2025-10'] - 1) * 100
g, b = kind.loc['Generic'], kind.loc['Branded']

boxes = [
 f"Revenue was Rs {revenue:,.0f} over 14 months. Gross margin was {margin:.1f}%. October 2026 revenue was {growth:.1f}% above October 2025 ({rest_growth:.1f}% without Kymzora, a new product growing from a small base).",
 f"Generic: {g.units_sold:,.0f} units, Rs {g.revenue_inr:,.0f} revenue, Rs {g.margin:,.0f} margin ({g.margin_pct:.1f}%). Branded: {b.units_sold:,.0f} units, Rs {b.revenue_inr:,.0f} revenue, Rs {b.margin:,.0f} margin ({b.margin_pct:.1f}%). Keep generics well stocked and explain the generic option to customers where a pharmacist confirms it is suitable.",
 " ".join(f"{n}) {name}: {r.stockout_days:.0f} stockout days, {r.units_sold:,.0f} units sold." for n, (name, r) in enumerate(priority.iterrows(), 1)) + " Ranked by stockout days, then units. Also review Rajarampuri, which had the most stockout days.",
 "Excluded 6 rows with negative units and 9 with cost above price. Recalculated revenue on 8 rows. Filled 12 blank categories from the product master. No duplicates or out-of-range months."]
for table, text in zip([doc.tables[0], doc.tables[2], doc.tables[3], doc.tables[4]], boxes):
    table.cell(0, 0).text = text

for row in doc.tables[1].rows[1:]:
    name = next(i for i in branch.index if i.startswith(row.cells[0].text.strip()))
    r = branch.loc[name]
    comment = 'Most stockouts' if r.stockout_days == branch.stockout_days.max() else 'Fastest growth' if r.growth_pct == branch.growth_pct.max() else 'Slowest growth' if r.growth_pct == branch.growth_pct.min() else ''
    for cell, value in zip(row.cells[1:], [f'Rs {r.revenue_inr:,.0f}', f'{r.margin_pct:.1f}%', f'{r.growth_pct:.1f}%', f'{r.stockout_days:.0f}', comment]):
        cell.text = value

# remove the grey instruction lines
for p in list(doc.paragraphs):
    if p.text.startswith(('Three sentences', 'One row per', 'Units, revenue', 'Three products', 'What you excluded')):
        p._element.getparent().remove(p._element)
doc.save('performance_summary.docx')

# keep it to one page
from docx.shared import Pt, Inches
for s in doc.sections:
    s.top_margin = s.bottom_margin = s.left_margin = s.right_margin = Inches(0.75)
# the template repeats each heading as a bold label: remove the labels
for p in list(doc.paragraphs):
    if p.text in ('Headline', 'Generic and branded', 'Stock priorities', 'Data notes') and p.style.name.startswith('Normal'):
        p._element.getparent().remove(p._element)
for t in doc.tables:
    for row in t.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.space_after = 0
                for run in p.runs:
                    run.font.size = Pt(10)
doc.save('performance_summary.docx')
