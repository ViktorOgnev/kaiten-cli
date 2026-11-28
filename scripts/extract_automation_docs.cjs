/* Extract the portal's modal tables; no browser, profile, or tenant calls.
 * The portal builds these tables from constants and four collection helpers.
 * Run only on a reviewed local bundle. Unknown layouts fail closed.
 */
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(process.argv[2], 'utf8');
// Match reviewed slices and bindings. New bundle layouts require explicit review.
const layouts = [
 {
  start: 'is="on_action"',
  end: ',oO=e=>({tableName:"Automation types and attributes"',
  create: ['oC', 'oA', 'ox'],
  update: ['ok', 'oR', 'ow'],
  conditions: 'aW',
  actions: 'oy',
  eventTriggers: 'oE',
  dateTriggers: 'oS',
  collectionHelper: 'el',
 },
 {
  start: 'aJ="on_action"',
  end: ',s5=e=>',
  create: ['sX', 's0', 's1'],
  update: ['s2', 's4', 's3'],
  conditions: 'sv',
  actions: 'sQ',
  eventTriggers: 's$',
  dateTriggers: 'sZ',
  collectionHelper: 'nT',
 },
];
const layout = layouts.find(candidate => {
 const begin = source.indexOf(candidate.start);
 return begin >= 0 && source.indexOf(candidate.end, begin) > begin;
});
const operators = source.match(/29001:e=>\{"use strict";e.exports=(\{[^}]+\})/);
if (!layout || !operators) throw new Error('Unknown automation bundle layout');
const start = source.indexOf(layout.start);
const expression = source.slice(start, source.indexOf(layout.end, start));
const prelude = `const ops=${operators[1]}; const n=()=>ops; n.n=x=>()=>x;
const values=x=>Array.isArray(x)?x:Object.values(x);
const ${layout.collectionHelper}=()=>({join:(x,s)=>x.join(s),forEach:(x,f)=>values(x).forEach(f),map:(x,f)=>values(x).map(f),reject:(x,f)=>values(x).filter(v=>!f(v)),without:(x,...items)=>x.filter(v=>!items.includes(v))});`;
const output = `JSON.stringify({
 create:[${layout.create}].map(x=>({name:x.name,schema:{columns:x.schema.columns,data:x.schema.data}})),
 update:[${layout.update}].map(x=>({name:x.name,schema:{columns:x.schema.columns,data:x.schema.data}})),
 conditions:Object.values(${layout.conditions}), actions:${layout.actions},
 triggers:[...${layout.eventTriggers},...${layout.dateTriggers}].map(x=>({type:x.type,name:x.name,attributes:x.attributes,conditions:x.conditions,actions:x.actions.schema.data.map(x=>x.key),automationType:${layout.dateTriggers}.includes(x)?'on_date':'on_action'}))
})`;
try {
 const result = vm.runInNewContext(prelude + 'let ' + expression + ';' + output,
  Object.create(null), {timeout:1000,contextCodeGeneration:{strings:false,wasm:false}});
 process.stdout.write(result);
} catch (error) {
 // Never print the downloaded program in an exception trace.
 process.stderr.write('Automation extraction failed: ' + error.message + '\n');
 process.exitCode = 1;
}
