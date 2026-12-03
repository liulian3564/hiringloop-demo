// State/DOM integration harness. Network responses here are test fixtures only.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/index.html','utf8');
const script=html.split('<script>')[1].split('</script>')[0];
const ids=[...html.matchAll(/id="([^"]+)"/g)].map(x=>x[1]);
assert.equal(new Set(ids).size,ids.length);assert.equal((html.match(/<section /g)||[]).length,3);
assert(!html.includes('id="afterSection"'));
let passed=0;
async function setup(stored){
 const nodes=Object.fromEntries(ids.map(id=>[id,{value:'',textContent:'',innerHTML:'',hidden:false,disabled:false,scrollIntoView(){this.scrolled=true},focus(){this.focused=true}}]));
 const storage=new Map(stored?[['hiringloop-single-live',JSON.stringify(stored)]]:[]);
 const calls=[];let failSearch=false,failStorage=false;
 const recipe={id:'r1',active_version_id:'v1',selected_version:{id:'v1',content:{instructions:'fixture'}}};
 const cfg={jobs:{ai:{jd:'岗位',approved:'确认要求',feedback:'反馈',question:'问题'}},facts:[],offline_recipe:'离线示例'};
 const context=vm.createContext({document:{getElementById:id=>nodes[id]||null},sessionStorage:{getItem:k=>storage.get(k)||null,setItem(k,v){if(failStorage)throw Error('quota');storage.set(k,v)}},structuredClone,console,setTimeout:fn=>{fn()},fetch:async(url,opts)=>{
  if(!opts)return {json:async()=>cfg};
  const body=JSON.parse(opts.body);calls.push({url,body});if(url==='/api/search'&&failSearch)return {ok:false,status:502,text:async()=>JSON.stringify({error:'bad gateway'})};
  let result=url==='/api/search'?{result:{strategy:'fixture search',candidates:[]},trace:body.recipe?{recipe:{id:'r1',version:'v1'}}:{}}:url==='/api/status'?{status:'completed',recipe_id:'r1',recipe_version_id:'v1'}:recipe;
  return {ok:true,text:async()=>JSON.stringify(result)};
 }});
 vm.runInContext(script,context);await new Promise(setImmediate);
 return {nodes,calls,storage,context,eval:x=>vm.runInContext(x,context),failSearch:x=>failSearch=x,failStorage:x=>failStorage=x};
}
async function test(name,fn){await fn();passed++;console.log('PASS',name)}
(async()=>{
 await test('live remains default without credentials; no silent offline fallback',async()=>{const h=await setup();assert.equal(h.eval('mode'),'live')});
 await test('next round archives evidence, inherits experience, clears feedback and scrolls',async()=>{
  const h=await setup();h.eval(`s.initial={strategy:'round1'};s.confirmed={text:'确认',state:'committed'};s.recipeData={id:'r1',active_version_id:'v1',selected_version:{id:'v1'}};s.final={strategy:'修订'};s.execution='old';s.learningPending=false;`);h.nodes.feedback.value='本轮反馈';h.nodes.approved.value='确认';
  await h.nodes.again.onclick();assert.equal(h.eval('s.round'),2);assert.equal(h.eval('s.history[0].feedback'),'本轮反馈');assert.equal(h.eval('s.history[0].execution'),'old');assert.equal(h.nodes.feedback.value,'');assert.equal(h.eval('s.final'),null);assert.equal(h.eval('s.execution'),'');assert.equal(h.eval('s.usedRecipe.version'),'v1');assert(h.nodes.searchSection.scrolled&&h.nodes.searchSection.focused);assert.equal(h.calls.at(-1).body.local_approved,'确认');assert.equal(h.calls.at(-1).body.recipe_version,'v1');
 });
 await test('failed next-round search can retry without losing history or adding rounds',async()=>{
  const h=await setup();h.eval(`s.initial={strategy:'first'};s.confirmed={text:'确认',state:'unconfirmed'};s.recipeData={id:'r1',active_version_id:'v1',selected_version:{id:'v1'}}`);h.failSearch(true);await h.nodes.again.onclick();assert.equal(h.eval('s.round'),2);assert.equal(h.eval('s.initial'),null);assert.equal(h.eval('s.history.length'),1);assert.equal(h.calls.at(-1).body.memory,false);assert(h.nodes.again.disabled);h.failSearch(false);await h.nodes.search.onclick();assert.equal(h.eval('s.round'),2);assert.equal(h.eval('s.history.length'),1);assert(h.eval('!!s.initial'));
 });
 await test('storage failure prevents destructive transition',async()=>{const h=await setup();h.eval(`s.initial={};s.confirmed={text:'确认'};s.recipeData={id:'r1',active_version_id:'v1',selected_version:{id:'v1'}}`);h.nodes.feedback.value='保留';h.failStorage(true);await h.nodes.again.onclick();assert.equal(h.eval('s.round'),1);assert.equal(h.nodes.feedback.value,'保留');assert.equal(h.calls.length,0)});
 await test('V3.4 after result migrates to round two preserving old evidence',async()=>{const h=await setup({initial:{strategy:'old'},after:{strategy:'after'},usedRecipe:{id:'r1',version:'v1'},feedback:'old feedback',confirmed:{text:'confirmed'},final:{strategy:'revision'}});assert.equal(h.eval('s.round'),2);assert.equal(h.eval('s.initial.strategy'),'after');assert.equal(h.eval('s.history[0].initial.strategy'),'old');assert.equal(h.nodes.feedback.value,'');assert.equal(h.eval('s.usedRecipe.version'),'v1')});
 await test('V4 refresh preserves pending search round and history',async()=>{const h=await setup({schemaVersion:4,round:3,history:[{round:1},{round:2}],roundRecipe:{id:'r1',version:'v1'},confirmed:{text:'confirmed'},initial:null});assert.equal(h.eval('s.round'),3);await h.nodes.search.onclick();assert.equal(h.eval('s.history.length'),2);assert.equal(h.calls[0].body.recipe_version,'v1')});
 await test('poll resumes with older active Recipe already present',async()=>{const h=await setup({execution:'e1',learningPending:true,recipeData:{id:'r0',active_version_id:'v0',selected_version:{id:'v0'}}});await new Promise(setImmediate);assert(h.calls.some(x=>x.url==='/api/status'));assert.equal(h.eval('s.learningPending'),false);assert.equal(h.eval('s.recipeData.id'),'r1')});
 console.log(`${passed} frontend tests passed; 3 sections and unique DOM IDs verified.`);
})().catch(e=>{console.error(e);process.exitCode=1});
