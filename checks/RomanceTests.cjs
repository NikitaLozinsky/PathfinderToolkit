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
const flag='1'.repeat(32);
const record={logic:{ShowConditions:{Conditions:[{$type:'Conditions.FlagInRange, Assembly-CSharp',Flag:'Blueprint:'+flag+':Test',MinValue:2,MaxValue:5}]}}};
assert.equal(save.availability(record,{game:'KM',flags:{[flag]:1}}),false);
assert.equal(save.availability(record,{game:'KM',flags:{[flag]:2}}),true);
assert.equal(save.availability({logic:{ShowOnceCurrentDialog:true}},{}),null);
assert.equal(save.availability({unverified:true},{}),null);
assert.equal(save.availability({logic:{ShowOnce:true}},{answers:{used:true}},'used'),false);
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
  await visit('WOTR','Arueshalae');
  await page.locator('#savePanel input').setInputFiles([run.positiveSaveId,run.negativeSaveId1].map(id=>path.join(root,'saves',id+'.zks')));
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
     const state={game:data.game,gameId:'test',hash:'testdata',chapter:3,answers:{},cues:{},dialogs:{},quests:{},objectives:{},flags:{},etudes:{}};
     const closed=meta.counter?{flags:{[meta.counter]:-1}}:{etudes:{[meta.active]:'Completed'}};
     const ok=meta.counter?{flags:{[meta.counter]:50}}:{etudes:{[meta.active]:'Playing'}};
     const results=[];
     for(const {bad,good} of data.decisions){
      commitSave({...state,...closed,answers:{[bad]:true}},state);
      const block=detail.querySelector('.reading .decision[data-bad="'+bad+'"]');
      results.push(!!block&&block.open&&block.textContent.includes(say(bad))&&block.textContent.includes(say(good)));
      results.push(!block?.textContent.includes('Игра показывала общий список'));
      if(meta.final?.length){
       commitSave({...state,answers:{[bad]:true},etudes:{[meta.final[0]]:'Completed',[meta.active]:'Completed'}},null);
       results.push(!detail.querySelector('.reading .decision[open]')&&detail.querySelector('.reading h3').textContent==='Есть отметка финала');
      }
      for(const answers of [{[good]:true},null,{}]){
       commitSave({...state,...ok,answers},null);
       results.push(!detail.querySelector('.reading .decision[open]')&&!detail.querySelector('.reading').textContent.includes('Выбранные ответы с прямым действием'));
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
   await page.locator('#savePanel input').setInputFiles(process.argv.slice(walk?3:2));
   await page.locator('.reading').waitFor();
   if(walk){
    const reading=await page.locator('.reading').textContent();
    assert.match(reading,/21 \/ 1 \/ 60 → -1 \/ -1 \/ -1/);
    assert.match(reading,/Игра показывала общий список ответов/);
   }else assert.match(await page.locator('#savePanel output').textContent(),/KM · глава 71/);
   if(await page.locator('.reading .decision[open]').count()){
    await page.locator('.reading .decision[open] .jump').first().click();
    await page.locator('.returnStep').click();
    assert(await page.locator('.reading .decision[open]').count());
   }
   await page.getByText('Сбросить',{exact:true}).click();
  }
  assert.deepEqual(errors,[]);
  console.log('PASS paired histories',count,'Bridge comparison, navigation, reset');
 }finally{await browser.close()}
}
browserTest().catch(e=>{console.error(e);process.exitCode=1});
