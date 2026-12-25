import re
from reportlab.lib.pagesizes import A4
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics; from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
for n,f in [('D','DejaVuSans'),('DB','DejaVuSans-Bold'),('DM','DejaVuSansMono')]:
    pdfmetrics.registerFont(TTFont(n,f'/usr/share/fonts/truetype/dejavu/{f}.ttf'))
pdfmetrics.registerFontFamily('D',normal='D',bold='DB',italic='D',boldItalic='DB')
S=getSampleStyleSheet()
for k in ('Normal','Title','Heading1','Heading2','Bullet'): S[k].fontName='D' if k in('Normal','Bullet') else 'DB'
S['Normal'].fontSize=S['Bullet'].fontSize=9; S['Normal'].leading=S['Bullet'].leading=12.5
P=lambda t:Paragraph(t,S['Normal']); H=lambda t:Paragraph(t,S['Heading2']); B=lambda t:Paragraph(t,S['Bullet'],bulletText='•')
def T(rows,w=None):
    t=Table([[P(str(c)) for c in r] for r in rows],colWidths=w,repeatRows=1)
    t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8eaf6')),('VALIGN',(0,0),(-1,-1),'TOP')])); return t
s=[Paragraph('CFO memo: late-night delivery',S['Heading1']),
P('<b>Decision:</b> Nights lose money today. (1) End free night delivery now. (2) Keep nights in Bengaluru and Mumbai at the ₹25 fee. (3) Run a 4-week test in Gurugram and Hyderabad with 2 night stores each instead of 4; close nights there if they do not break even.'),
H('Evidence (28 Sep to 22 Nov, delivered orders)'),
B('<b>Each night order loses ₹21.52</b>, while a day order earns ₹97.17. Before the store cost a night order earns ₹48.71, but the ₹2,300 store-night adds ₹70.23 per order. Total night loss: ₹6.32 lakh.'),
B('<b>Free delivery deepens the loss.</b> Margin per night order is -₹32.91 free and -₹8.31 at ₹25. Over 8 weeks, total margin per assigned user (day and night, before unused store cost) fell by ₹14.16 (95% CI ₹7.93 to ₹20.39). It did not bring more users into nights (21.5% vs 21.2%, p = 0.38) or raise day orders (p = 0.28).'),
B('<b>The habit effect faded.</b> The lift in night orders per user was 36.6% in week 1 and 0.0% in week 8. Weeks 7–8 together: 3.7% (CI -2.3% to 9.6%).'),
H('What this would change'),
T([['City','Night orders per store-night','Actual 8-week margin','Estimate: everyone pays ₹25'],
['Bengaluru','45.0','-₹17,816','+₹72,585'],['Mumbai','40.1','-₹84,422','-₹9,080'],['Gurugram','23.4','-₹2,65,380','-₹2,22,490'],['Hyderabad','22.6','-₹2,63,896','-₹2,09,280']],[90,120,110,160]),
P('Break-even is about 36–38 orders per store-night at ₹25. With 2 stores, Gurugram breaks even if it keeps about 88% of its orders and Hyderabad about 84%. The estimate applies the control group’s order rate and unit margin to all users.'),
H('Risks'),
B('Only ₹25 against ₹0 was tested at night. It does not show what a different fee would do.'),
B('Fewer night stores may mean longer delivery, lost orders or areas left uncovered. The test must measure this.'),
B('Refunds are outside the cost-sheet margin. Deducting them in full makes the night figure -₹34.44.'),
B('Eight weeks of data: seasonality and longer-term retention are unknown. Night users do repeat (85.7%) and night orders are on time more often (80.3% vs 66.6%).'),
PageBreak(),Paragraph('1. Data quality',S['Heading1']),
T([['Issue','Rows affected','Fix'],['Timestamps in UTC (legacy_pos) mixed with IST (app)','102,224 raw rows','Added 5h30m to Z-stamped rows before any date or night logic'],
['City spellings (13 variants)','102,359 raw rows not in standard form','Trim, lower-case, map to 4 cities; all match the store’s city'],
['Duplicate order_id rows (copies identical after the two fixes above)','3,702','Kept one per order_id'],
['Test orders (C_TEST_QA, GMV ₹1)','917 raw; 900 after de-duplication','Removed'],
['Refunds as negative rows (-R ids, stamped 6h after the order)','10,128 raw; 10,005 unique','Summed per parent order; parent’s time decides night/day'],
['Cancelled orders','8,793 raw; 8,661 after cleaning','Excluded'],['Blank delivered_minutes','18,921 (all cancelled or refund rows)','No action needed']],[200,120,160]),
Spacer(1,8),P('<b>Before and after:</b> 340,249 raw → 336,547 de-duplicated → minus 900 test, 8,661 cancelled, 10,005 refund rows → <b>316,981 delivered orders</b>.'),
H('2. Unit economics (per order, since launch)'),
T([['','Night','Day'],['GMV','475.08','575.30'],['Discount','10.84','11.73'],['Net revenue (22% × (GMV − discount) + fee)','113.71','138.99'],['Rider','58.00','34.81'],['Packaging','7.00','7.00'],['Night store cost','70.23','0'],['<b>Contribution margin (₹)</b>','<b>-21.52</b>','<b>97.17</b>']],[260,100,100]),
Spacer(1,6),P('All 896 store-nights (16 stores × 56 nights) had at least 10 orders, so no empty store-night cost arose. Sensitivity for night margin: -₹24.36 if 22% of refunds is deducted, -₹34.44 if the full refund is.'),
Spacer(1,6),T([['Hour band (margin ₹/order)','Bengaluru','Mumbai','Gurugram','Hyderabad'],['00–04','-1.77','-9.41','-50.65','-52.14'],['04–06 and 06–22','97.91','97.91','98.46','97.78'],['22–24','88.85','90.41','90.26','91.37']],[160,80,80,80,80]),
P('No delivered orders fall in 04–06, so that row reflects 06–22 only.'),
H('3. Experiment readout'),
P('42,000 users: 21,098 free delivery, 20,902 control. Sample ratio test p = 0.34, city mix p = 0.49, pre-launch orders 3.41 vs 3.41 (p = 0.83): randomisation looks sound. All assigned users are counted, including those with no orders. Welch 95% intervals.'),
T([['Per user unless stated','Free','Control','Difference (95% CI)','p'],['Converted to night (%)','21.53','21.18','0.35 (-0.43 to 1.14)','0.38'],['Night orders','0.747','0.650','0.097 (0.067 to 0.126)','<0.001'],['Night AOV ₹ (buyers)','473.89','474.34','-0.45 (-6.45 to 5.56)','0.88'],['Margin per night order ₹ (buyer average)','-33.00','-8.33','-24.68 (-26.33 to -23.03)','<0.001'],['Day orders','3.454','3.421','0.033 (-0.026 to 0.091)','0.28'],['All orders','4.201','4.071','0.129 (0.064 to 0.195)','<0.001'],['Total margin ₹','311.97','326.13','-14.16 (-20.39 to -7.93)','<0.001']],[165,52,52,148,58]),
Spacer(1,6),P('Frequency lift is 14.85% (about 10% to 19%). <b>Novelty:</b> weekly lift was 36.6, 27.2, 12.0, 14.4, 10.2, 12.5, 7.5, 0.0%. Weeks 1–4: 22.4%; weeks 5–8: 7.5% (CI 2.4 to 12.5). The 8-week average overstates the lasting effect.'),
P('<b>Why the result could be wrong:</b> week 8 is one noisy week; both groups share stores and riders, so one group can affect the other’s delivery times and store cost per order; the control fee (₹25) differs from the day fee (₹15); margin per night order compares buyers only, who are no longer randomised groups.'),
H('4. Bonus'),
P('<b>Do night users order more by day?</b> No: after launch, 3.44 day orders per night user and 3.44 per other user. Before launch: 3.45 and 3.40.'),
P('<b>4-week night forecast:</b> about 3,550 orders a week (recent 2-week level with day-of-week pattern; 14-day backtest MAPE 3.3%). It assumes no change in fees or stores. Actual weekly orders went from 3,946 in week 1 to 3,538 in week 8.'),
H('5. AI judgment'),
P('<b>Where AI helped:</b> Claude (Anthropic) profiled the data, wrote the cleaning and question SQL, the experiment code and the dashboard, and drafted this report.'),
P('<b>Checks:</b> the row funnel adds up; delivered, night-order and UTC counts matched a separate pandas pass; night margin equals total margin divided by night orders; dashboard headline figures for night orders match this report.'),
P('<b>Where it was wrong:</b> before seeing the data, it warned that store-nights without orders would need to be added to the night cost. The data had none (896 of 896 had orders). Its first SQL also used <i>week</i> as a bare column alias, which failed to run.'),
PageBreak(),Paragraph('6. The 12 questions: answers and queries',S['Heading1']),
P('Queries run after sql/01_clean.sql (DuckDB). Money in ₹.')]
ans=['316,981','1. Bengaluru 3,21,23,772 · 2. Mumbai 2,91,64,027 · 3. Gurugram 1,70,17,373 · 4. Hyderabad 1,68,15,853','16.89% (29,343 of 173,726)','Night 475.08 · Day 575.30','Night 80.31% · Day 66.58%','Night -21.52 · Day 97.17','Hyderabad (-52.14)','85.72% (7,687 of 8,968)','Night 2.72% · Day 1.81%','3,702','102,224','Free 0.747 · Control 0.650 · lift 14.85%']
qs=[q for q in re.split(r'(?=^-- Q\d)',open('sql/02_questions.sql').read(),flags=re.M) if q.strip()]
M=S['Code']; M.fontName='DM'; M.fontSize=7; M.leading=8.5; M.leftIndent=0
for i,(a,q) in enumerate(zip(ans,qs),1):
    body='\n'.join(l for l in q.splitlines() if not l.startswith('--'))
    s.append(KeepTogether([H(f'Q{i}: {a}'),XPreformatted(body.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;'),M)]))
SimpleDocTemplate('report.pdf',pagesize=A4,leftMargin=45,rightMargin=45,topMargin=40,bottomMargin=40).build(s)
