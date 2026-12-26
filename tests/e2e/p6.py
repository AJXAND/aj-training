"""p6: start anything, live editing, typed workouts, shared pots, sync chip. Prints checks and `errors: []` when clean."""
import asyncio, json
from playwright.async_api import async_playwright
O="/tmp/ajt/p6/"
SETUP="""(()=>{
  const V=(g,m)=>({garage:g, s180:m, shd:m});
  S.profile={...S.profile, gyms:[{id:'garage',name:'Garage gym',type:'garage',kit:['bb','landmine','rack','bench','db','dip','adjdb','cable_mid','cable_hi','cable_low','bands','flatbench']},
    {id:'s180',name:'Soho House 180',type:'commercial',kit:AJOnboard.KIT_DEFAULT.shwc.slice()},{id:'shd',name:'Shoreditch House',type:'commercial',kit:AJOnboard.KIT_DEFAULT.shwc.slice()}]};
  saveProfile();
  const p=S.prog; p.placeholder=false;
  p.exercises={...(p.exercises||{}), sulek:{n:'Single-arm Sam Sulek pulldown',m:'Lats',lo:8,hi:12,eq:'cable',mu:{lats:1}}, sacabrow:{n:'Bench-supported single-arm cable row',m:'Upper back',lo:8,hi:12,eq:'cable',mu:{upback:1}},
    pdrope:{n:'Rope pushdown',m:'Triceps',lo:10,hi:15,eq:'cable',mu:{triceps:1}}, machrdl:{n:'RDL (deadlift machine)',m:'Hamstrings',lo:6,hi:10,eq:'machine',mu:{hams:1}}};
  p.days=[{k:'mon',wd:1,label:'Legs A',tpl:'legs',focus:'Legs',gym:'s180',variants:{garage:[['lmhack',5],['nordic',5],['rdl',3],['dblegcurl',3]], s180:[['hack',5],['legext',5],['rdl',3],['seatedcurl',3],['standcalf',3]]}},
    {k:'tue',wd:2,label:'Push',tpl:'push',focus:'Push',gym:'garage',variants:V([['bench',3],['incbench',4],['cablat',6],['pdrope',3]],[['bench',3],['incmachine',4],['pecdeck',4],['cablat',6],['pdrope',3]])},
    {k:'wed',wd:3,label:'Pull',tpl:'pull',focus:'Pull',gym:'garage',variants:V([['sulek',4],['vbar',3],['sacabrow',2],['revfly',3],['cabcurl',5]],[['latpd',4],['csrow',3],['cabrow',2],['revpec',3],['bayes',5]])},
    {k:'thu',wd:4,label:'Hard run',rest:true},
    {k:'fri',wd:5,label:'Legs B + priorities',tpl:'legs',focus:'x',gym:'garage',variants:{garage:[['lmhack',3],['incdb',5],['dblat',5],['cabcurl',3,'A'],['pdrope',3,'A']]}},
    {k:'sat',wd:6,label:'Back + arms + delts',tpl:'upper',focus:'x',gym:'garage',variants:V([['vbar',3],['sulek',3],['cablat',6]],[['tbarrow',3],['ngpd',3],['cablat',6]])},
    {k:'sun',wd:0,label:'Easy run',rest:true}];
  p.startDate=ymd(weekStart(new Date())); p.noDeload=true; saveProg();
  S.sessions.length=0;
  [['cabcurl',[[15,18]]],['sacabrow',[[17.5,12]]],['revfly',[[5,11]]],['vbar',[[15,11]]],['incsmith',[[90,6]]],['smith',[[60,10]]],['standcurlm',[[20,8]]],['dblegcurl',[[10,11]]]].forEach(([k,ss],i)=>{
    const doc={id:'h'+i,ts:Date.now()-(i+2)*864e5,date:ymd(new Date(Date.now()-(i+2)*864e5)),dayKey:'wed',gym:'garage',ex:[{k,n:exDef(k).n,m:exDef(k).m,sets:ss.map(([w,r])=>({w,r,drops:[]}))}]}; upsert('sessions',doc); });
  render(); return 'ok'; })()"""
CASES=[
 ("Incline smith 100x8,5 80x9","incsmith","100×8, 100×5, 80×9"),
 ("Cable lat raise 3.75x14, 10, 8","cablat","3.75×14, 3.75×10, 3.75×8"),
 ("Rope pull down: 20x10, 7 17.5x7 15x6, 5","pdrope","20×10, 20×7, 17.5×7, 15×6, 15×5"),
 ("Db shoulder press 28x6, 24x7","ohp","28×6, 24×7"),
 ("Db lat raise 8x12, 8","dblat","8×12, 8×8"),
 ("Pec deck 30x8, 6 25x7","pecdeck","30×8, 30×6, 25×7"),
 ("RDL on deadlift machine 120x10,9","machrdl","120×10, 120×9"),
 ("Standing leg curl 20x10,8,7 drop set 10x4","standcurlm","20×10, 20×8, 20×7 ↘ 10×4"),
 ("Leg ext 35x12,12,12,12,12","legext","35×12, 35×12, 35×12, 35×12, 35×12"),
 ("Smith squat heal elevated: 60x10,9,8","smith","60×10, 60×9, 60×8"),
 ("Reverse nordics 11,7,6,6","nordic","11, 7, 6, 6"),
 ("Db ham curls 10x11,10,8","dblegcurl","10×11, 10×10, 10×8"),
 ("Landmine v bar 15x12,10,7","vbar","15×12, 15×10, 15×7"),
 ("Cable row 20x10,8,7","sacabrow","20×10, 20×8, 20×7"),
 ("RF 5x12,10,8","revfly","5×12, 5×10, 5×8"),
 ("Sulek 15x10,8,7","sulek","15×10, 15×8, 15×7"),
 ("Curl 20x15,10,8","cabcurl","20×15, 20×10, 20×8"),
 ("Standing leg curls: 15kg x11, 10, 8, 12.5 x10,9","standcurlm","15×11, 15×10, 15×8, 12.5×10, 12.5×9"),
 ("Leg extension 40x7 / 35 x9, 9, 8,8","legext","40×7, 35×9, 35×9, 35×8, 35×8"),
 ("Smith machine rdls 120x7,7","smithrdl","120×7, 120×7"),
 ("1. Flat bench 100x10","bench","100×10"),
 ("Incline DB press 3x10 @ 32.5","incdb","32.5×10, 32.5×10, 32.5×10"),
 ("Lat pulldown 60x12 10 felt easy","latpd","60×12, 60×10"),
]
async def m():
    import os; os.makedirs(O,exist_ok=True)
    async with async_playwright() as p:
        b=await p.chromium.launch(); ctx=await b.new_context(viewport={"width":390,"height":844},device_scale_factor=2,service_workers="block")
        await ctx.route("**/config.js", lambda r: r.fulfill(body="window.AJ_CONFIG={};", content_type="application/javascript"))
        await ctx.route("**/fonts.googleapis.com/**", lambda r: r.abort())
        pg=await ctx.new_page(); errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto("http://localhost:8765/"); await pg.wait_for_timeout(2500)
        if await pg.locator("[data-ob=close]").count(): await pg.click("[data-ob=close]")
        print("setup", await pg.evaluate(SETUP))
        n=[0]
        async def shot(name, full=False):
            n[0]+=1; await pg.wait_for_timeout(350); await pg.screenshot(path=O+f"{n[0]:02d}_{name}.png", full_page=full)
        bad=[]
        # 1. parser
        for line,k,sets in CASES:
            r=json.loads(await pg.evaluate("t=>JSON.stringify(parseWorkoutText(t,{}).map(r=>({k:r.k,s:tySetText(r.sets),c:r.cands.slice(0,3).map(c=>c.k+':'+c.s.toFixed(2))})))", line))
            got=r[0] if r else {"k":"","s":""}
            ok=(not k or got["k"]==k) and (not sets or got["s"]==sets)
            print(("OK  " if ok else "BAD ")+line+"  ->  "+got["k"]+" | "+got["s"]+("" if ok else "   cands "+",".join(got.get("c",[]))))
            if not ok: bad.append(line)
        # multi-line with continuation
        r=await pg.evaluate("JSON.stringify(parseWorkoutText('Leg ext 40x7\\n35x9,9,8\\nPec deck 30x8',{}).map(r=>[r.k,tySetText(r.sets)]))"); print("continuation", r)
        # 2. start sheet from home on a rest-ish day: open and start Pull at Shoreditch
        await pg.evaluate("go('home')"); await pg.wait_for_timeout(300)
        await pg.evaluate("openStart()"); await shot("start_sheet")
        await pg.select_option("#ssGym","shd"); await pg.wait_for_timeout(200); await shot("start_sheet_shd")
        await pg.click("#startSheet [data-st=day][data-k=wed]"); await pg.wait_for_timeout(500)
        print("started", await pg.evaluate("JSON.stringify({gym:S.active.gym, ex:S.active.ex.map(e=>e.k), today:gymToday()})"))
        await shot("live_pull_shd", True)
        # 3. exercise menu: move down, remove a set, remove exercise with undo
        await pg.click(".excard.open [data-act=exMenu]"); await shot("exmenu")
        await pg.click(".excard.open [data-act=exMove][data-d='1']"); await pg.wait_for_timeout(200)
        print("moved", await pg.evaluate("JSON.stringify({order:S.active.ex.map(e=>e.k), open:S.active.open})"))
        await pg.click(".excard.open [data-act=setRm]"); await pg.wait_for_timeout(200)
        print("sets after remove", await pg.evaluate("S.active.ex[S.active.open].sets.length"))
        await pg.click(".excard.open [data-act=exRm]"); await pg.click(".excard.open [data-act=exRm]"); await pg.wait_for_timeout(200)
        print("after remove", await pg.evaluate("JSON.stringify(S.active.ex.map(e=>e.k))"))
        # 4. type sets in during the live session
        await pg.click("[data-act=typeOpen]"); await pg.wait_for_timeout(200)
        await pg.type("#tyText","Lat pulldown 60x12,10\nCurl 20x15,10,8\nFC 25x13,10", delay=5); await shot("typer_live")
        print("typer rows", await pg.evaluate("JSON.stringify(parseWorkoutText(S.typer.text,S.typer.picks).map(r=>[r.name,r.k]))"))
        await pg.select_option("#typeSheet select >> nth=2", "revcurl"); await pg.wait_for_timeout(150)
        await pg.click("[data-ty=go]"); await pg.wait_for_timeout(300)
        print("after typed", await pg.evaluate("JSON.stringify(S.active.ex.map(e=>e.k+':'+e.sets.filter(s=>s.done).length+'/'+e.sets.length))"))
        await shot("live_after_typed", True)
        await pg.click("[data-act=finish]"); await pg.click("[data-act=finish]"); await pg.wait_for_timeout(500)
        print("saved", await pg.evaluate("JSON.stringify(S.sessions[0].ex.map(e=>e.k+' '+e.sets.map(s=>s.w+'x'+s.r).join(',')))"))
        # 5. type a whole past workout from the start sheet
        await pg.evaluate("go('home')"); await pg.evaluate("openStart()"); await pg.wait_for_timeout(200)
        await pg.click("#startSheet [data-st=type]"); await pg.wait_for_timeout(200)
        await pg.fill("#tyText","Incline smith 100x8,5 80x9\nCable lat raise 3.75x14, 10, 8\nRope pull down: 20x10, 7 17.5x7 15x6, 5\nDb shoulder press 28x6, 24x7\nDb lat raise 8x12, 8\nPec deck 30x8, 6 25x7")
        await pg.evaluate("document.querySelector('#tyText').dispatchEvent(new Event('input',{bubbles:true}))")
        await pg.fill("#tyDate", (await pg.evaluate("ymd(new Date(Date.now()-864e5))"))); await pg.evaluate("document.querySelector('#tyDate').dispatchEvent(new Event('change',{bubbles:true}))")
        await pg.select_option("#tyGym","s180"); await pg.select_option("#tyDay","tue"); await pg.wait_for_timeout(200); await shot("typer_new", True)
        await pg.click("[data-ty=go]"); await pg.wait_for_timeout(400); await shot("typed_review", True)
        await pg.click("[data-act=finish]"); await pg.click("[data-act=finish]"); await pg.wait_for_timeout(500)
        print("past saved", await pg.evaluate("JSON.stringify((({date,dayKey,gym,mins,ex})=>({date,dayKey,gym,mins,n:ex.length}))(S.sessions.find(s=>s.dayKey==='tue')))"))
        # 6. blank workout + add exercise
        await pg.evaluate("go('home')"); await pg.evaluate("openStart()"); await pg.click("#startSheet [data-st=blank]"); await pg.wait_for_timeout(300)
        print("blank", await pg.evaluate("JSON.stringify({label:S.active.label, n:S.active.ex.length, gym:S.active.gym})"))
        await shot("blank")
        await pg.click("[data-act=discard]"); await pg.click("[data-act=discard]"); await pg.wait_for_timeout(300)
        # 7. day with no version for the chosen gym borrows one
        print("borrow fri@shd", await pg.evaluate("JSON.stringify(listFor(dayBy('fri'),'shd').map(x=>x[0]))"), "mon@shd", await pg.evaluate("JSON.stringify(listFor(dayBy('mon'),'shd').map(x=>x[0]))"))
        # 8. train page + today card buttons
        await pg.evaluate("go('train')"); await shot("train_page", True)
        await pg.evaluate("go('plan')"); await shot("plan_page", True)
        await pg.evaluate("openActions()"); await shot("plus_sheet"); await pg.evaluate("closeActions()")
        # 9. shared pot in Describe (no AI here: check UI), and a saved pot meal
        await pg.evaluate("S.addTab='ai'; go('foodadd')"); await pg.click("[data-act=aiPot]"); await pg.wait_for_timeout(200); await shot("pot_describe")
        await pg.click("[data-act=aiShare][data-k=g]"); await pg.wait_for_timeout(200); await pg.fill("#potG","2400"); await pg.type("#myG","650"); await pg.wait_for_timeout(150)
        print("pot calc", await pg.evaluate("document.querySelector('#potCalc').textContent"), await pg.evaluate("potFracAI().toFixed(3)"))
        await shot("pot_describe_weight")
        await pg.evaluate("""(()=>{ const m=saveMealFrom('Bolognese',[{name:'Beef mince 5%',amount:500,unit:'g',grams:500,kcal:680,p:105,c:0,f:28},{name:'Spaghetti dry',amount:300,unit:'g',grams:300,kcal:1070,p:37,c:215,f:5},{name:'Chopped tomatoes',amount:800,unit:'g',grams:800,kcal:170,p:9,c:30,f:1}]); mealPatch(m.id,{pot:true}); S.addTab='meals'; go('foodadd'); mealOpen(m.id); })()""")
        await pg.wait_for_timeout(300); await shot("pot_meal")
        await pg.click("#foodSheet [data-fs=mvShare][data-k='0.3333333333333333']"); await pg.wait_for_timeout(150)
        await pg.click("#foodSheet [data-fs=mvTray]"); await pg.wait_for_timeout(300)
        print("pot tray kcal", await pg.evaluate("Math.round((S.tray||[]).reduce((a,x)=>a+x.kcal,0))"), "expect", round((680+1070+170)/3))
        await pg.evaluate("S.tray=[]; render()")
        # by weight in meal sheet
        await pg.evaluate("mealOpen(savedMeals()[0].id)"); await pg.wait_for_timeout(200)
        await pg.click("#foodSheet [data-fs=mvShare][data-k=g]"); await pg.wait_for_timeout(150)
        await pg.fill("#foodSheet #potG","2400"); await pg.type("#foodSheet #myG","600"); await pg.wait_for_timeout(100)
        print("meal pot calc", await pg.evaluate("document.querySelector('#potCalc').textContent"))
        await pg.click("#foodSheet [data-fs=mvTray]"); await pg.wait_for_timeout(300)
        print("pot tray kcal by weight", await pg.evaluate("Math.round((S.tray||[]).reduce((a,x)=>a+x.kcal,0))"), "expect", round(1920*600/2400))
        await pg.evaluate("S.tray=[]; S.foodAdd=null; renderFoodSheet(); render()")
        # 10. sync chip: fake a stuck upload
        await pg.evaluate("window.AJP=window.AJP||{}; AJP.status={pending:3, sync:'error', dirtySince:Date.now()-60000}; AJP.syncNow=async()=>{}; syncChip()"); await shot("sync_chip")
        print("chip", await pg.evaluate("(document.querySelector('#syncChip')||{}).textContent"))
        await pg.evaluate("AJP.status={pending:0,sync:'synced',dirtySince:null}; syncChip()")
        print("chip gone", await pg.evaluate("!document.querySelector('#syncChip')"))
        print("parser misses:", bad)
        print("errors:", errs); await b.close()
if __name__=="__main__": asyncio.run(m())
