const fs=require('node:fs'), path=require('node:path'), save=require('./save.js');
async function run(){
 const [game,...paths]=process.argv.slice(2);
 const states=[];
 for(const file of paths){
  const bytes=fs.readFileSync(file);
  states.push(await save.read(new File([bytes],path.basename(file)),game));
 }
 const changes=save.compare(...states);
 const copies=states.map(({hash,chapter,version,versions,campaign,answers,cues,dialogs})=>
  ({hash,chapter,version,versions,campaign,unavailable:Object.entries({answers,cues,dialogs}).filter(x=>!x[1]).map(x=>x[0])}));
 console.log(JSON.stringify({copies,changes}));
}
run().catch(e=>{console.error(e.message);process.exitCode=1});
