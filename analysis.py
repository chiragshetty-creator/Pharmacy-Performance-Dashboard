import pandas as pd, openpyxl

df = pd.read_csv('data/pharmacy_sales_monthly.csv')
products = pd.read_csv('data/product_master.csv')

# 1. checks
high_cost = df.unit_cost_inr > df.selling_price_inr
negative = df.units_sold < 0
blank = df.category.isna()
wrong_rev = (df.revenue_inr - df.units_sold * df.selling_price_inr).abs() > 1
bad_month = ~df.month.between('2025-09', '2026-10')
duplicate = df.duplicated(['month', 'branch_id', 'product_id'])

# 2. fixes
df['category'] = df.category.fillna(df.product_id.map(products.set_index('product_id').category))
df.loc[wrong_rev, 'revenue_inr'] = (df.units_sold * df.selling_price_inr).round(2)
df = df[~negative & ~high_cost].copy()
df['margin'] = df.revenue_inr - df.units_sold * df.unit_cost_inr
df.to_csv('data/sales_clean.csv', index=False)

# 3. KPIs
def summary(col):
    t = df.groupby(col)[['units_sold', 'revenue_inr', 'margin']].sum()
    t['margin_pct'] = t.margin / t.revenue_inr * 100
    t['stockout_days'] = df.groupby(col).stockout_days.sum()
    month = df.pivot_table(index=col, columns='month', values='revenue_inr', aggfunc='sum')
    t['growth_pct'] = (month['2026-10'] / month['2025-10'] - 1) * 100
    return t

branch, kind, product = summary('branch'), summary('type'), summary('product')
revenue = df.revenue_inr.sum()
margin = df.margin.sum() / revenue * 100
oct_ = df.groupby('month').revenue_inr.sum()
growth = (oct_['2026-10'] / oct_['2025-10'] - 1) * 100
generic = kind.units_sold['Generic'] / df.units_sold.sum() * 100
top10 = product.revenue_inr.nlargest(10).sum() / revenue * 100
stockout = df.stockout_days.mean()
priority = product.sort_values(['stockout_days', 'units_sold'], ascending=False).head(3)

# 4. fill the KPI workbook
wb = openpyxl.load_workbook('pharmacy_kpi_workbook.xlsx')
ws = wb['Validation']
checks = [(high_cost, 'Row excluded: true cost unknown'), (negative, 'Row excluded: possible return or booking error'),
          (blank, 'Filled from product master'), (wrong_rev, 'Revenue recalculated as units x price'),
          (bad_month, 'None needed'), (duplicate, 'None needed')]
for r, (mask, text) in enumerate(checks, 2):
    ws.cell(r, 2, int(mask.sum())); ws.cell(r, 3, text)

def stockout_mean(col): return df.groupby(col).stockout_days.mean()
def top_share(g): return g.groupby('product').revenue_inr.sum().nlargest(10).sum() / g.revenue_inr.sum() * 100
def gen_share(g): return g[g.type == 'Generic'].units_sold.sum() / g.units_sold.sum() * 100
ws = wb['KPIs']
rows = [(f'Rs {revenue:,.0f}', branch.revenue_inr), (f'{margin:.1f}%', branch.margin_pct), (f'{growth:.1f}%', branch.growth_pct),
        (f'{generic:.1f}%', df.groupby('branch').apply(gen_share)), (f'{top10:.1f}%', df.groupby('branch').apply(top_share)),
        (f'{stockout:.2f}', stockout_mean('branch'))]
for r, (value, s) in enumerate(rows, 2):
    low_is_good = r == 7
    ws.cell(r, 3, value)
    ws.cell(r, 4, s.idxmin() if low_is_good else s.idxmax())
    ws.cell(r, 5, s.idxmax() if low_is_good else s.idxmin())
ws['F5'] = ws['F6'] = 'Best/worst here means highest/lowest share'
ws['C8'] = f"Generic {kind.margin_pct['Generic']:.1f}%, Branded {kind.margin_pct['Branded']:.1f}%"
bt = df[df.type == 'Branded'].groupby('branch')[['margin', 'revenue_inr']].sum()
ws['D8'], ws['E8'] = (bt.margin / bt.revenue_inr).idxmax(), (bt.margin / bt.revenue_inr).idxmin()
ws['F8'] = 'Best/worst by branded margin %'
wb.save('pharmacy_kpi_workbook.xlsx')

print(f'revenue {revenue:,.0f} margin {margin:.1f} growth {growth:.1f} generic {generic:.1f} top10 {top10:.1f}')
print(branch.round(1).to_string()); print(kind.round(1).to_string())
print(product.sort_values('stockout_days', ascending=False).head(6).round(1).to_string())
print(product[product.index.str.contains('Kymzora')].round(1).to_string())
