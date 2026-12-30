const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {chromium}=require('playwright');
const save=require('../src/Metadata/save.js');
const root=path.resolve(__dirname,'../artifacts');
const file=(game,token)=>path.join(root,'companions',game,token+'.html');
const read=p=>JSON.parse(fs.readFileSync(p,'utf8').replace(/^\uFEFF/,''));
const routes=['KM','WOTR1','WOTR2'];
let count=0;
for(const group of routes){
 const game=group==='KM'?'KM':'WOTR';
 const pairs=read(path.resolve(__dirname,'../src/Metadata/decisions_'+group+'.json'));
 assert.equal(Object.keys(pairs).length,game==='KM'?8:4);
 for(const [token,rows] of Object.entries(pairs)){
  assert(rows.length,token);
  const page=fs.readFileSync(file(game,token),'utf8');
  const data=JSON.parse(page.split('const data=')[1].split(/;\r?\n/)[0]);
  assert.deepEqual(data.decisions,rows);
  for(const pair of rows){
   const {bad,good}=pair;
   const a=data.records[bad],b=data.records[good];
   assert(a.before.some(x=>b.before.includes(x))&&a.texts.length&&b.texts.length);
   const state={game,chapter:3,gameId:'test',answers:{},flags:{},etudes:{},quests:{},objectives:{}};
   const result=answers=>save.decision(pair,data.records,{...state,answers},state);
   assert.equal(result({[bad]:true}).now,'bad');
   assert.equal(result({[good]:true}).now,'good');
   assert.equal(result({[good]:true,[bad]:true}).now,'both');
   assert.equal(result(null).now,'unknown');
   assert.equal(result({}).now,'unseen');
   assert(!save.decision(pair,data.records,{...state,answers:{[bad]:true}},{...state,gameId:'another'}).candidate);
   assert(!save.decision(pair,data.records,{...state,answers:{[bad]:true}},{...state,chapter:4}).candidate);
   count++;
  }
 }
}
assert(count);
{
 const meta={campaign:'Varnhold',counter:'score',dlcEnding:'end'};
 const main={game:'KM',campaign:'None',imports:['Varnhold'],flags:{score:100}};
 assert.equal(save.campaignStatus(meta,main),'Нужна копия кампании Варна');
 assert.equal(save.campaignStatus(meta,{...main,flags:{score:100,end:2}}),'Финал DLC · 2 · симпатия 100');
 assert.equal(save.campaignStatus(meta,{...main,campaign:'Varnhold'}),'');
 assert.equal(save.campaignStatus({campaign:'None'},{...main,campaign:'Varnhold'}),'Нужна основная кампания');
}
{
 const state={answers:{a:true},cues:{line:true}}, meta={counterId:'bond'};
 const action=['bond','action','$.OnShow.Actions[0].Flag','RomanceLock'];
 const records={a:{kind:'Answer'},line:{before:['a'],links:[action]}};
 assert.deepEqual(save.closures(records,meta,state),[{id:'line',answer:'a',when:'OnShow',dst:'bond'}]);
 assert.deepEqual(save.closures(records,meta,{answers:state.answers}),[]);
 records.line.before.push('b');
 assert.equal(save.closures(records,meta,state)[0].answer,null);
 records.b={kind:'Answer'};
 const risk={bad:'a',warningCue:'warning',stopCue:'line'};
 assert.equal(save.closures(records,meta,state)[0].answer,'a');
 assert(save.confirmedReply(risk,records,state));
 for(const s of [{...state,answers:{a:true,b:true}},{...state,cues:{warning:true}},{...state,cues:{warning:true,line:true}}]){
  assert(!save.confirmedReply(risk,records,s));
  assert(!save.decision(risk,records,s,{}).candidate);
 }
 action[2]='$.OnShow.Actions[0].IfTrue.Actions[0].Flag';
 assert.deepEqual(save.closures(records,meta,state),[]);
 action.splice(0,4,'r','action','$.Data.OnStop.Actions[0].Etude','CompleteEtude');
 assert.equal(save.closures(records,{start:'r'},state)[0].when,'OnStop');
 const steps=[{entry:'a',alternatives:{x:'y'}},{entry:'b',alternatives:{x:'z'}}];
 assert.equal(save.branches({guide:[...steps,...steps]}).length,2);
}
const flag='1'.repeat(32);
{
 const km=(type,fields={})=>({$type:'Conditions.'+type+', Assembly-CSharp',...fields});
 const w=(type,fields={})=>({$type:flag+', '+type,...fields});
 const ref='Blueprint:'+flag+':Bond';
 const range=km('FlagInRange',{Flag:ref,MinValue:0,MaxValue:2});
 const open=km('FlagUnlocked',{ConditionFlag:ref,SpecifiedValues:[0],ExceptSpecifiedValues:true});
 const less=km('LessThan',{Value:km('FlagValue',{Flag:ref}),MaxValue:km('IntConstant',{Value:1})});
 const yes=(c,flags)=>save.test(c,{game:'KM',flags}).yes;
 assert.equal(yes(range,{}),false);
 assert.equal(yes(range,{[flag]:0}),true);
 assert.equal(yes(open,{[flag]:0}),false);
 assert.equal(yes(open,{[flag]:-1}),true);
 assert.equal(yes(less,{}),true);
 assert.equal(yes(less,{[flag]:-1}),true);
 assert.equal(yes({...less,Not:true},{[flag]:1}),true);
 assert.equal(yes({...less,FloatValues:true},{}),null);
 for(const check of [range,open,less])assert.equal(yes(check,undefined),null);
 const group=(Operation,...Conditions)=>km('OrAndLogic',{ConditionsChecker:{Operation,Conditions}});
 const unknown=km('Unknown',{Not:true});
 assert.equal(yes(group('Or',unknown,range),{}),null);
 assert.equal(yes(group('And',unknown,range),{}),false);
 assert.equal(yes(group('Or',unknown,range),{[flag]:0}),true);
 assert.equal(yes({...group('And',less,range),Not:true},{[flag]:0}),false);
 const stage=w('EtudeStatus',{m_Etude:'!bp_'+flag,Playing:true});
 const has=(c,etudes)=>save.test(c,{game:'WOTR',etudes}).yes;
 assert.equal(has(stage,{[flag]:'Started'}),false);
 assert.equal(has(stage,{[flag]:'Playing'}),true);
 assert.equal(has({...stage,Completed:true},{[flag]:'PreCompleted'}),true);
 assert.equal(has({...stage,NotStarted:true},undefined),null);
 assert.equal(save.availability({logic:{RequireValidCue:true}},{game:'KM'}),null);
}
const record={logic:{ShowConditions:{Conditions:[{$type:'Conditions.FlagInRange, Assembly-CSharp',Flag:'Blueprint:'+flag+':Test',MinValue:2,MaxValue:5}]}}};
assert.equal(save.availability(record,{game:'KM',flags:{[flag]:1}}),false);
assert.equal(save.availability(record,{game:'KM',flags:{[flag]:2}}),true);
assert.equal(save.availability({logic:{ShowOnceCurrentDialog:true}},{}),null);
assert.equal(save.availability({unverified:true},{}),null);
assert.equal(save.availability({logic:{ShowOnce:true}},{answers:{used:true}},'used'),false);
{
 const pair={bad:'no',good:'yes'},answer={before:['list']};
 const records={no:answer,yes:answer,list:{kind:'AnswersList'}};
 const current={game:'KM',campaign:'None',version:1,chapter:21,gameId:'same',gameTime:'59.01:00:00.0000001',
  answers:{no:true},answerLists:{list:true},flags:{},etudes:{}};
 const prior={...current,gameTime:'59.01:00:00',answers:{},answerLists:{}};
 const test=changes=>save.decision(pair,records,current,{...prior,...changes});
 const cue={...records,list:{kind:'Cue',logic:{ShowOnce:true}}};
 const assessCue=cues=>save.decision(pair,cue,{...current,cues:{list:true}},{...prior,cues});
 assert(assessCue({}).candidate);
 assert(!assessCue(null).candidate);
 assert(!assessCue({list:true}).candidate);
 assert(!save.decision({...pair,optional:true},records,current,prior).candidate);
 const seen={...prior,answerLists:{list:true}};
 assert(save.decision({...pair,repeatable:true},records,current,seen).candidate);
 assert(!save.decision({...pair,repeatable:true},records,{...current,etudes:{bond:'Playing'}},seen,{active:'bond'}).candidate);
 assert(!save.decision({...pair,repeatable:true},records,{...current,etudes:{end:'Completed'}},seen,{final:['end']}).candidate);
 assert.equal(test({}).gap,'0 д. 00:00:00,0000001');
 for(const change of [{game:'WOTR'},{campaign:'Varnhold'},{gameTime:current.gameTime},
    {gameTime:'59.01:00:00.0000002'},{gameTime:null},{gameTime:'12:78:19'},{answerLists:null},
    {answers:null},{answerLists:{list:true}},{answers:{yes:true}},{version:2}]){
  assert.equal(test(change).candidate,false,JSON.stringify(change));
 }
 const tied=['b','a'].map(hash=>({...test({}),hash,gameTime:prior.gameTime}));
 assert.deepEqual(save.rank(tied).nearest.map(x=>x.hash),['a','b']);
 assert.equal(save.rank([]).nearest.length,0);
 const alt={...records,no:{before:['start','list']},enter:{before:['start']},start:{kind:'AnswersList'}};
 const assess=state=>save.decision({...pair,entry:'enter'},alt,{...current,answerLists:{start:true}},state);
 assert(assess(prior).candidate);
 assert(!assess({...prior,answerLists:{start:true}}).candidate);
}
async function labBrowser(page,visit,runs){
 assert(runs.length,'Pass the local lab IDs');
 const covered=new Set();
 for(const run of runs){
  assert.match(run,/^[0-9a-f]{32}$/);
  const home=game=>path.join(root,game==='KM'?'kingmaker':'','story','lab-'+run);
  const game=fs.existsSync(home('KM'))?'KM':'WOTR',dir=home(game);
  const report=read(path.join(dir,'verified.json'));
  assert(report.technical);
  const files=['good','bad'].map(side=>{
   const id=report[side].result;
   assert.match(id,/^[A-F0-9]{64}$/);
   return path.join(dir,'copies',id+'.zks');
  });
  for(const [i,choice] of report.bad.choices.entries()){
   const bad=choice.answer,good=report.good.choices[i].answer;
   for(const token of choice.routes){
    const key=token+':'+bad.slice(0,6);
    await visit(game,token);
    await page.locator('#savePanel input').setInputFiles(files);
    await page.waitForFunction(hash=>current?.hash===hash,report.bad.result.toLowerCase());
    const hit=page.locator('.reading .decision[data-bad="'+bad+'"][data-good="'+good+'"]');
    assert.equal(await hit.count(),1,key);
    assert(await page.evaluate(([a,b])=>current.answers[a]&&!current.answers[b]&&
     previous.answers[b]&&!previous.answers[a],[bad,good]),key);
    if(!await hit.evaluate(e=>e.open))await hit.locator('summary').click();
    await hit.locator('.jump').first().click();
    await page.locator('.returnStep').click();
    assert(await hit.evaluate(e=>e.open),key);
    await page.locator('#reverse').click();
    assert.equal(await page.locator('.reading .rollback').count(),0,key+' spurious rollback');
    assert.equal(await page.locator('.reading .decision[open]').count(),0,key+' spurious refusal');
    await page.getByText('Сбросить',{exact:true}).click();
    assert.equal(await page.locator('.reading').count(),0);
    covered.add(key);
   }
  }
 }
 console.log('PASS browser controls',covered.size,[...covered].join(' '));
}
async function browserTest(){
 const run=fs.readdirSync(path.join(root,'story')).filter(x=>x.startsWith('live-'))
  .map(x=>path.join(root,'story',x,'report.json')).filter(x=>fs.existsSync(x)).map(read)
  .find(x=>x.status==='passed'&&x.targetAnswerGuid==='110f4150cd4aeba469b20663a386d581');
 assert(run);
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
  const page=await browser.newPage();
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.setDefaultTimeout(15000);
  const visit=(game,token)=>page.goto(pathToFileURL(file(game,token)).href+'#romance');
  if(process.argv[2]==='--labs'){
   await labBrowser(page,visit,process.argv.slice(3));
   assert.deepEqual(errors,[]);
   return;
  }
  await visit('WOTR','Arueshalae');
  await page.locator('#savePanel input').setInputFiles([run.positiveSaveId,run.negativeSaveId1].map(id=>path.join(root,'saves',id+'.zks')));
  const search=page.locator('.reading .rollback').first();
  await search.locator('summary').click();
  await search.locator('input').setInputFiles([run.positiveSaveId,run.baseSaveId].map(id=>path.join(root,'saves',id+'.zks')));
  await search.getByText(/Ближайшие по времени/).waitFor();
  assert((await search.textContent()).includes(run.baseSaveId.slice(0,8).toLowerCase()));
  assert.match(await search.textContent(),/Более поздняя копия/);
  const fix=page.getByText('Проверенный вариант продолжения',{exact:false});
  await fix.click();
  await page.locator('#back').click();
  await fix.waitFor();
  await page.locator('#reverse').click();
  assert.equal(await fix.count(),0);
  await visit('WOTR','Daeran');
  await page.locator('.reading').waitFor();
  assert.equal(await fix.count(),0);
  await page.getByText('Сбросить',{exact:true}).click();
  assert.equal(await page.locator('.reading').count(),0);
  await page.locator('.branches > summary').click();
  await page.locator('.branches .decision summary').first().click();
  await page.locator('.branches .decision .jump').first().click();
  await page.locator('.returnStep').click();
  assert(await page.locator('.branches .decision[open]').count());
  for(const group of routes){
   const game=group==='KM'?'KM':'WOTR';
   const pairs=read(path.resolve(__dirname,'../src/Metadata/decisions_'+group+'.json'));
   for(const [token,rows] of Object.entries(pairs)){
    if(!rows.length)continue;
    await visit(game,token);
    const checked=await page.evaluate(()=>{
     const state={game:data.game,campaign:meta.campaign,gameId:'test',hash:'testdata',chapter:3,answers:{},answerLists:{},cues:{},dialogs:{},quests:{},objectives:{},flags:{},etudes:{}};
     const closed=meta.counter?{flags:{[meta.counter]:-1}}:{etudes:{[meta.active]:'Completed'}};
     const ok=meta.counter?{flags:{[meta.counter]:50}}:{etudes:{[meta.active]:'Playing'}};
     const results=[];
     if(meta.warning){
      const risk=data.decisions.find(p=>p.warningCue);
      commitSave({...state,answers:{[risk.bad]:true},cues:{[risk.warningCue]:true},
       etudes:{[meta.active]:'Playing',[meta.warning]:'Playing'}},null);
      const panel=detail.querySelector('.reading');
      results.push(panel.querySelector('h3').textContent==='Роман активен'&&panel.textContent.includes('Предупреждение Арушалай')&&
       !panel.querySelector('.rollback')&&!panel.querySelector('.decision[open]'));
     }
     for(const {bad,good} of data.decisions){
      commitSave({...state,...closed,answers:{[bad]:true}},state);
      const block=detail.querySelector('.reading .decision[data-bad="'+bad+'"]');
      const direct=R[bad].links?.some(([dst,rel,path,op])=>rel==='action'&&/\.OnSelect\.Actions\[\d+\]\.\w+$/.test(path)&&
       ((op==='RomanceLock'&&meta.counterId===dst)||(op==='CompleteEtude'&&[meta.start,meta.active].includes(dst))));
      results.push(!!block&&block.open===!!direct&&block.textContent.includes(say(bad))&&block.textContent.includes(say(good)));
      results.push(!block?.textContent.includes('Игра показывала общий список'));
      if(meta.final?.length){
       commitSave({...state,answers:{[bad]:true},etudes:{[meta.final[0]]:'Completed',[meta.active]:'Completed'}},null);
       results.push(!detail.querySelector('.reading .decision[open]')&&detail.querySelector('.reading h3').textContent==='Есть отметка финала');
      }
      for(const answers of [{[good]:true},{[good]:true,[bad]:true},null,{}]){
       commitSave({...state,...ok,answers},null);
       results.push(!detail.querySelector('.reading .decision[open]')&&!detail.querySelector('.reading').textContent.includes('Решения с прямым действием'));
      }
     }
     commitSave(null,null);
     return results;
    });
    assert(checked.every(Boolean),token);
   }
  }
  if(process.argv[2]){
   await visit('KM','Kanerah');
   const walk=process.argv[2]==='--walk';
   await page.locator('#savePanel input').setInputFiles(walk?process.argv.slice(3,5):process.argv.slice(2));
   await page.locator('.reading').waitFor();
   if(walk){
    const reading=await page.locator('.reading').textContent();
    assert.match(reading,/21 \/ 1 \/ 60 → -1 \/ -1 \/ -1/);
    assert.match(reading,/Игра показывала общий список ответов/);
    if(process.argv.length>5){
     const candidates=[process.argv[3],...process.argv.slice(5)];
     await search.locator('summary').click();
     for(const order of [candidates,[...candidates].reverse()]){
      await search.locator('input').setInputFiles(order);
      await search.getByText(/Ближайшие по времени/).waitFor();
      assert.match(await search.textContent(),/43 д. 22:27:28,547/);
      assert.match(await search.textContent(),/Область отличается.*Канера и торговец/);
      assert.equal(await search.getByText('Убрать').count(),5);
     }
     await search.getByText('Убрать').first().click();
     assert.doesNotMatch(await search.textContent(),/43 д. 22:27:28,547/);
     assert.equal(await search.getByText('Убрать').count(),4);
     const tmp=fs.mkdtempSync(path.join(root,'rollback-'));
     const nearest=candidates.find(f=>/^61320d8c/i.test(path.basename(f)));
     assert(nearest,'Expected the day 59 control (61320D8C)');
     const local=path.join(tmp,path.basename(nearest));
     try{
      fs.copyFileSync(nearest,local,fs.constants.COPYFILE_EXCL);
      await search.locator('input').setInputFiles([local,...candidates.filter(f=>f!==nearest)]);
      await search.getByText(/43 д\. 22:27:28,547/).first().waitFor();
      fs.unlinkSync(local);
      await page.evaluate(()=>window.dispatchEvent(new Event('focus')));
      await search.getByText(/Исключена удалённая/).waitFor({timeout:5000});
      assert.doesNotMatch(await search.textContent(),/43 д. 22:27:28,547/);
      assert.equal(await search.getByText('Убрать').count(),4);
     }finally{
      if(fs.existsSync(local))fs.unlinkSync(local);
      fs.rmdirSync(tmp);
     }
    }
   }else assert.match(await page.locator('#savePanel output').textContent(),/KM · глава 71/);
   if(await page.locator('.reading .decision[open]').count()){
    await page.locator('.reading .decision[open] .jump').first().click();
    await page.locator('.returnStep').click();
    assert(await page.locator('.reading .decision[open]').count());
   }
   await page.getByText('Сбросить',{exact:true}).click();
   assert.equal(await search.count(),0);
  }
  assert.deepEqual(errors,[]);
  console.log('PASS paired histories',count,'Bridge comparison, navigation, reset');
 }finally{await browser.close()}
}
browserTest().catch(e=>{console.error(e);process.exitCode=1});
