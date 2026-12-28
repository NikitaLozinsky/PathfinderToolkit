const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const rules=JSON.parse(fs.readFileSync('src/TestCompanion/bond.json','utf8'));
const visited=new Set();
function visit(history){
 const key=history.slice().sort().join(',');
 const stages=rules.Stages.filter(s=>s.History.slice().sort().join(',')===key);
 assert.equal(stages.length,1,key);
 if(visited.has(key))return;
 visited.add(key);
 for(const [choice,threshold] of Object.entries(stages[0].Options)){
  assert.equal(rules.Lines[choice].length,2);
  assert([1,2].includes(threshold)&&!history.includes(choice));
  visit([...history,choice]);
 }
}
visit([]);
assert.equal(visited.size,rules.Stages.length);
console.log('Reachable histories',visited.size);
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
  const page=await browser.newPage();
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto(pathToFileURL(path.resolve('artifacts/companions/index.html')).href);
  await page.locator('a[data-token="Sentry"]').click({timeout:5000});
  const snapshots=['Знакомство · Доверие 1 из 2','Флирт · Доверие 2 из 2','Разрыв · Доверие 2 из 2'];
  const options=[2,3,2];
  for(const [i,file] of process.argv.slice(2).entries()){
   await page.locator('input[type=file]').setInputFiles(file);
   await page.waitForFunction(()=>!document.querySelector('input').disabled);
   console.log(await page.locator('output').innerText(),await page.locator('main').innerText());
   assert.equal(await page.locator('#stage').innerText(),snapshots[i]);
   assert.equal(await page.locator('li').count(),options[i]);
   await page.locator('#savePanel button').first().click();
   assert.equal(await page.locator('li').count(),0);
  }
  assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
