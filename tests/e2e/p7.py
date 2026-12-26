"""p7: layout audit. Every screen and sheet at 390 px and 360 px wide, with AJ-length names and real-looking data.
Flags anything wider than the screen (OVER), text cut off (CLIP) and a page that scrolls sideways (DOC). Saves a screenshot of each."""
import asyncio, json, os, sys
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(__file__))
from p6 import SETUP
O="/tmp/ajt/p7/"
EXTRA="""(()=>{
  const p=S.prog; p.splitName='Legs A / Push / Pull / Run / Legs B + priorities / Back, arms + delts / Run';
  p.exercises.salatrow={n:'Single-arm lat row (machine, seat high)',m:'Lats',lo:8,hi:12,eq:'machine',mu:{lats:1}};
  p.exercises.incabflypress={n:'Incline cable fly-press',m:'Upper chest',lo:8,hi:12,eq:'cable',mu:{chest:1}};
  const sat=p.days.find(d=>d.k==='sat'); sat.label='Back, arms + delts'; sat.variants.s180=[['ngpd',3],['salatrow',3],['cablat',5],['bayes',4],['incurl',4],['pdrope',3]];
  p.days.find(d=>d.k==='wed').variants.s180.unshift(['salatrow',3]);
  saveProg();
  const today=new Date(); for(let i=0;i<20;i++){ const d=new Date(today-i*864e5); S.weights=S.weights||[]; upsert('weights',{id:'w'+i,d:ymd(d),kg:86+Math.sin(i)*0.6}); }
  render(); return 'ok'; })()"""
DETECT="""(()=>{ const W=innerWidth, out=[];
  const desc=e=>e.tagName.toLowerCase()+(e.id?'#'+e.id:'')+(e.className&&typeof e.className==='string'?'.'+e.className.trim().split(/\\s+/).slice(0,2).join('.'):'');
  const vis=e=>{ if (e.closest('[hidden]')) return false; const r=e.getBoundingClientRect(), st=getComputedStyle(e); return r.width>0&&r.height>0&&st.visibility!=='hidden'&&st.display!=='none'&&+st.opacity!==0; };
  const scroller=e=>{ for(let p=e.parentElement;p;p=p.parentElement){ if (/(auto|scroll)/.test(getComputedStyle(p).overflowX)) return true; } return false; };
  document.querySelectorAll('body *').forEach(e=>{ if (!vis(e)||['svg','path','circle','g','line','polyline','rect','defs','use'].includes(e.tagName.toLowerCase())) return;
    const r=e.getBoundingClientRect();
    if ((r.right>W+1||r.left<-1)&&!scroller(e)) out.push('OVER '+desc(e)+' ['+Math.round(r.left)+','+Math.round(r.right)+'] "'+(e.textContent||'').trim().slice(0,30)+'"');
    if (e.children.length===0&&(e.textContent||'').trim()&&((e.scrollWidth>e.clientWidth+1)||(e.scrollHeight>e.clientHeight+2&&getComputedStyle(e).webkitLineClamp!=='none'))&&getComputedStyle(e).overflow!=='visible') out.push('CLIP '+desc(e)+' "'+e.textContent.trim().slice(0,50)+'"'); });
  return JSON.stringify({doc:document.documentElement.scrollWidth>W+1, out:[...new Set(out)].slice(0,25)}); })()"""
SCREENS=[
 ("home","go('home')"),("train","S.planView='today'; go('plan')"),("month","S.planView='month'; go('plan')"),
 ("train_sat","S.planView='today'; S.trSel=null; go('plan'); const b=[...document.querySelectorAll('[data-act=trDay]')].find(x=>x.getAttribute('aria-label')==='Saturday'); b&&b.click()"),
 ("workout_pick","S.planView='today'; go('train')"),("workouts","go('workouts')"),("food","go('food')"),
 ("add_search","S.addTab='search'; go('foodadd')"),("add_quick","S.addTab='quick'; go('foodadd')"),("add_mine","S.addTab='mine'; go('foodadd')"),
 ("add_meals","S.addTab='meals'; go('foodadd')"),("add_ai","S.addTab='ai'; S.aiPot=true; go('foodadd')"),
 ("progress_body","S.aiPot=false; go('progress','body')"),("progress_lifts","go('progress','lifts')"),("progress_cardio","go('progress','cardio')"),("progress_sessions","go('progress','sessions')"),
 ("energy","go('energy')"),("habits","go('habits')"),("cardio","go('cardio')"),("settings","go('settings')"),("homeedit","go('homeedit')"),("wbuild","go('wbuild')"),
 ("plus","go('home'); openActions()"),("start_sheet","closeActions(); openStart()"),
 ("typer","S.startSheet=null; renderStartSheet(); openTyper('new'); S.typer.text='Single-arm lat row machine seat high 60x12,10,9\\nIncline cable fly press 15x12,11,10\\nSomething unknown 10x10'; renderTyper()"),
 ("live","S.typer=null; renderTyper(); startSession(dayBy('sat'),'s180')"),
 ("live_menu","S.exMenu=S.active.open==null?0:S.active.open; render()"),
 ("live_addex","S.exMenu=null; S.addEx={to:'live',q:'',m:''}; renderAddEx()"),
 ("live_swap","S.addEx=null; renderAddEx(); S.swap={ei:0,reason:'busy',q:''}; renderSwap()"),
 ("summary_after","S.swap=null; renderSwap&&renderSwap(); S.active.ex.forEach(e=>e.sets.forEach(s=>{s.w=s.w||'20'; s.r=s.r||'10'; s.done=true;})); saveActive(true); render()"),
]
async def run(width):
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(viewport={"width":width,"height":844},device_scale_factor=2,service_workers="block")
        await ctx.route("**/config.js", lambda r: r.fulfill(body="window.AJ_CONFIG={};", content_type="application/javascript"))
        await ctx.route("**/fonts.googleapis.com/**", lambda r: r.abort())
        pg=await ctx.new_page(); errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://localhost:8765/"); await pg.wait_for_timeout(2500)
        if await pg.locator("[data-ob=close]").count(): await pg.click("[data-ob=close]")
        await pg.evaluate(SETUP); await pg.evaluate(EXTRA)
        bad=0
        for name,js in SCREENS:
            try: await pg.evaluate("(()=>{"+js+"})()")
            except Exception as e: print(width,name,"JS ERROR",str(e)[:160]); bad+=1; continue
            await pg.wait_for_timeout(450)
            r=json.loads(await pg.evaluate(DETECT))
            await pg.screenshot(path=O+f"{width}_{name}.png")
            if r["doc"] or r["out"]:
                bad+=1; print(width,name,("DOC-SCROLLS " if r["doc"] else "")+" | ".join(r["out"]))
        print(width,"screens with issues:",bad,"errors:",errs); await b.close()
async def m():
    os.makedirs(O,exist_ok=True)
    for w in (390,360): await run(w)
if __name__=="__main__": asyncio.run(m())
