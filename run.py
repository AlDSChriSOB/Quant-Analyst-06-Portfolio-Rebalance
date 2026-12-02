"""Hypothetical policy benchmark using source returns without republishing them."""
import json
from argparse import ArgumentParser
from csv import DictWriter, reader
from hashlib import sha256
from io import BytesIO
from math import isclose,prod
from pathlib import Path
from statistics import stdev
from urllib.request import urlopen
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parent
LIB="https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html"
FTP="https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
URLS={"us":FTP+"F-F_Research_Data_Factors_CSV.zip","ex":FTP+"Developed_ex_US_3_Factors_CSV.zip"}
W=(0.55,0.30,0.15)
SLEEVES=("US research market","Developed ex-US research market","US risk-free proxy")
SCENARIOS=((0,0.035),(10,0.035),(25,0.035),(10,0.05),(10,0.08))
START,END="200001","202512"
CAP=.15

def acquire(url,p):
    if p:return p.read_bytes()
    with urlopen(url,timeout=40) as f:return f.read()
def parse(raw):
    with ZipFile(BytesIO(raw)) as z:
        names=[n for n in z.namelist() if n.lower().endswith(".csv")]
        if len(names)!=1:raise ValueError("expected one CSV")
        lines=z.read(names[0]).decode("latin-1").splitlines()
    seen=set(); rows={}
    for x in reader(lines):
        if len(x)!=5 or len(x[0].strip())!=6 or not x[0].strip().isdigit():continue
        month=x[0].strip()
        if not START<=month<=END:continue
        if month in seen or not 1<=int(month[4:])<=12:raise ValueError("duplicate or invalid month")
        seen.add(month)
        vals=[float(v)/100 for v in x[1:]]
        if any(v<=-.9 or abs(v)>1 for v in vals):raise ValueError("invalid or missing research return")
        rows[month]=vals
    return rows,lines[0].strip()
def join(us,ex):
    months=[f"{y}{m:02}" for y in range(2000,2026) for m in range(1,13)]
    if set(months)!=set(us) or set(months)!=set(ex):raise ValueError("missing monthly sources")
    if any(abs(us[k][-1]-ex[k][-1])>0.0015 for k in months):raise ValueError("unexpected risk-free series divergence")
    return [(k,(us[k][0]+us[k][-1],ex[k][0]+ex[k][-1],us[k][-1])) for k in months]
def turnover(a,b):return sum(abs(x-y) for x,y in zip(a,b,strict=True))/2
def valid(w):return isclose(sum(w),1,abs_tol=1e-9) and min(w)>=0 and w[2]>=.05 and w[0]<=.8 and w[1]<=.7
def move(w,target,band,cap):
    drift=max(abs(x-y) for x,y in zip(w,target,strict=True))
    if drift<=band and valid(w):return w,0,"none"
    t=turnover(w,target)
    f=min(1,cap/t) if t else 0
    proposed=tuple(x+f*(y-x) for x,y in zip(w,target,strict=True))
    if not valid(proposed):return w,0,"manual review"
    return proposed, turnover(w,proposed),"rebalance"
def simulation(pairs,cost,band,hold=False):
    rebalance=0; blocked=0; equity=peak=1.; turns=[]; returns=[]; drawdowns=[]; annual={}
    nav_start=equity
    w=W
    for m,r in pairs:
        prior_nav=equity
        if hold: start,turn,mode=w,0,"none"
        else: start,turn,mode=move(w,W,band,CAP)
        if mode=="rebalance":rebalance+=1
        if mode=="manual review":blocked+=1
        turns.append(turn)
        months_growth=sum(t*(1+x) for t,x in zip(start,r,strict=True))
        equity*=months_growth*(1-turn*cost/10000)
        w=tuple(t*(1+x)/months_growth for t,x in zip(start,r,strict=True))
        returns.append(equity/prior_nav-1)
        peak=max(peak,equity)
        drawdowns.append(equity/peak-1)
        if m[4:]=="12":
            annual[m[:4]]=round((equity/nav_start-1)*100,4)
            nav_start=equity
    return dict(cost_bps=cost,band_pp=round(band*100,4),name="Static initial weights; no trades" if hold else f"{cost} bp cost / {band*100:g} pp band",
                months=len(pairs),rebalances=rebalance,manual_reviews=blocked,one_way_turnover_pct=round(sum(turns)*100,4),
                cagr_pct=round((equity**(12/len(pairs))-1)*100,4),annualized_vol_pct=round(stdev(returns)*(12**.5)*100,4),
                maximum_drawdown_pct=round(min(drawdowns)*100,4),terminal_multiple=round(equity,5),annual_model_returns_pct=annual)
def render(report):
    table="".join(f'<tr><th scope=row>{r["name"]}</th><td>{r["rebalances"]}</td><td>{r["manual_reviews"]}</td><td>{r["one_way_turnover_pct"]:.1f}%</td><td>{r["cagr_pct"]:.2f}%</td><td>{r["maximum_drawdown_pct"]:.2f}%</td></tr>' for r in report["scenarios"])
    options="".join(f'<option value="{i}">{r["name"]}</option>' for i,r in enumerate(report["scenarios"]))
    js=json.dumps([r["annual_model_returns_pct"] for r in report["scenarios"]],separators=(",",":"))
    return f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Portfolio rebalance workbench</title>
<style>body{{background:#edf5f0;color:#183128;font:16px system-ui;margin:0}}main{{max-width:1050px;margin:auto;padding:20px}}section{{background:white;border-radius:14px;padding:17px;margin:16px 0}}th,td{{text-align:left;padding:8px;border-bottom:1px solid #d2dfd6}}table{{min-width:620px}}.scroll{{overflow:auto}}#annual{{display:grid;grid-template-columns:repeat(auto-fit,minmax(92px,1fr));gap:8px;margin-top:12px}}#annual div{{border-radius:7px;padding:8px;background:#edf5f0}}</style>
<main><a href="README.md">Project methods</a><h1>Portfolio rebalance workbench</h1><p>2000–2025 · observed research sleeve returns; hypothetical weights, policy execution and costs</p>
<section><h2>Policy under review</h2><p>55% US research market, 30% developed ex-US research market, 15% US risk-free proxy. Rebalance if a sleeve deviates from target by more than the tested drift band. Long-only; one-way turnover max 15% per month; proposed cash minimum 5%, US maximum 80%, ex-US maximum 70%. Unresolvable limits trigger manual review, not a forced trade.</p></section>
<section class=scroll><h2>Net cost and tolerance scenarios</h2><table><thead><tr><th>Scenario</th><th>Rebalances</th><th>Review only</th><th>Total turnover</th><th>Net CAGR</th><th>Max month-end drawdown</th></tr></thead><tbody>{table}</tbody></table></section>
<section><h2>Inspect annual net model returns</h2><label for=s>Scenario</label> <select id=s>{options}</select><div id=annual aria-live=polite></div><noscript><p>Annual model returns are in the report JSON.</p></noscript></section>
<section><h2>Review limits before interpretation</h2><p>Allowed turnover and cost are model assumptions. Sleeves are non-tradable research references and financing cash is a proxy. The report does not model market impact, taxes, subscriptions, FX conversion or execution delay. Decision weights are formed without the coming month's returns; publication vintages are not modelled. No assets or instructions to trade are provided.</p><p><a href="scenarios.csv">Scenario CSV</a> · <a href="report.json">Evidence and inputs</a> · <a href="{LIB}">French Data Library</a></p></section></main>
<script>const data={js}; const sel=document.querySelector('#s'), out=document.querySelector('#annual');function update(){{out.replaceChildren(...Object.entries(data[Number(sel.value)]).map(([k,v])=>{{const el=document.createElement('div');el.textContent=k+': '+v.toFixed(2)+'%';return el;}}));}}sel.addEventListener('change',update);update();</script></html>"""
def main():
    p=ArgumentParser();p.add_argument("--cache",type=Path);args=p.parse_args()
    raw={k:acquire(u,args.cache/f"{k}.zip" if args.cache else None) for k,u in URLS.items()}
    data={k:parse(v) for k,v in raw.items()};pairs=join(data["us"][0],data["ex"][0])
    scenarios=[simulation(pairs,k,b) for k,b in SCENARIOS]+[simulation(pairs,0,0,hold=True)]
    result={"sample":[START,END],"sleeves":SLEEVES,"initial_demo_target":W,"scenarios":scenarios,
            "sources":{k:{"url":URLS[k],"sha256":sha256(v).hexdigest(),"description":data[k][1]} for k,v in raw.items()}}
    (ROOT/"report.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    (ROOT/"index.html").write_text(render(result),encoding="utf-8")
    with (ROOT/"scenarios.csv").open("w",encoding="utf-8",newline="") as f:
        rows=[{k:v for k,v in r.items() if k!="annual_model_returns_pct"} for r in scenarios]
        w=DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
if __name__=="__main__":main()
