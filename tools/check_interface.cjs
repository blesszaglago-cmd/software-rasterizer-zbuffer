/* Optional controller integration check. Requires Node 18+ and a running demo.
 * This is a DOM test harness, not a browser layout or visual test.
 * Run: node tools/check_interface.cjs http://127.0.0.1:8000
 */
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const root = path.resolve(__dirname, "..");
const base = process.argv[2] || "http://127.0.0.1:8000";
const html = fs.readFileSync(path.join(root, "web/index.html"), "utf8");
const elements = new Map();
class Element {
  constructor() { this.value=""; this.checked=false; this.hidden=false; this.disabled=false; this.textContent=""; this.listeners={}; this.attributes={}; this.dataset={}; this.classList={toggle(){}}; }
  addEventListener(event, handler) { this.listeners[event]=handler; }
  setAttribute(key, value) { this.attributes[key]=value; }
  click() { if(this.listeners.click)return this.listeners.click(); }
}
for(const match of html.matchAll(/id="([^"]+)"/g))elements.set(match[1],new Element());
for(const [id,value] of Object.entries({scene:"teapot",shading:"phong",lights:"both",backend:"numpy",angle:"-20"}))elements.get(id).value=value;
elements.get("cull").checked=true;
elements.get("correct").checked=true;
const cards=["flat","gouraud","phong"].map(shading=>{const e=new Element();e.dataset.shading=shading;return e;});
const context={console,setTimeout,clearTimeout,fetch:(route,opts)=>fetch(new URL(route,base),opts),window:{scrollTo(){}},document:{
  getElementById(id){assert(elements.has(id),`Missing HTML element: ${id}`);return elements.get(id);},
  querySelectorAll(){return cards;},createElement(){return new Element();},addEventListener(){},activeElement:{tagName:"BODY"}
}};
vm.createContext(context);
vm.runInContext(fs.readFileSync(path.join(root,"web/app.js"),"utf8"),context);
const evaluate=expression=>vm.runInContext(expression,context);
async function settled(){const limit=Date.now()+15000;while(Date.now()<limit){if(!evaluate("busy"))return;await new Promise(resolve=>setTimeout(resolve,20));}throw new Error("Controller request did not finish.");}
async function change(id,value){elements.get(id).value=value;await elements.get(id).listeners.change();await settled();}
(async()=>{
  await settled();
  assert.equal(elements.get("triangles").textContent,"2,256",elements.get("status").textContent);
  const shaded=elements.get("rendered").src;
  elements.get("depth-view").click();
  assert.notEqual(elements.get("rendered").src,shaded);
  elements.get("color-view").click();
  assert.equal(elements.get("rendered").src,shaded);
  await change("scene","checkerboard");
  const correct=elements.get("rendered").src;
  elements.get("correct").checked=false;
  await elements.get("correct").listeners.change();await settled();
  assert.notEqual(elements.get("rendered").src,correct);
  await change("scene","teapot");
  await change("shading","gouraud");
  const gouraud=elements.get("rendered").src;
  await change("shading","phong");
  assert.notEqual(elements.get("rendered").src,gouraud);
  await change("lights","point");
  assert.equal(evaluate("images.stats.lights"),"point");
  await change("backend","scalar");
  assert.equal(evaluate("images.stats.backend"),"scalar");
  assert.equal(evaluate("rotating"),false);
  elements.get("rotate").click();await settled();
  elements.get("rotate").click();
  assert.equal(evaluate("rotating"),false);
  console.log("PASS: initial render, depth toggle, perspective toggle, shading, lights, backend, rotation controls, and HTML element references.");
})().catch(error=>{console.error(error);process.exitCode=1;});
