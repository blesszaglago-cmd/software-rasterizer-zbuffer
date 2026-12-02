"use strict";
const $ = id => document.getElementById(id);
const help = {flat:"One normal and one lighting value per triangle.",gouraud:"Lighting calculated at vertices, then interpolated.",phong:"Lighting calculated at each visible pixel."};
const sceneHelp = {teapot:"The historic Utah teapot, rendered from its triangles.",cube:"A closed mesh for testing transforms, depth, and culling.",triangle:"A single triangle with interpolated red, green, and blue corners.",overlap:"Intersecting triangles. The nearest surface wins at each pixel.",checkerboard:"Toggle perspective correction to compare the receding checkerboard.",clipping:"The upper vertex crosses the near plane. Clipping creates a new boundary."};
let images = null, depthView = false, busy = false, rotating = false, customOBJ = null;
let queueRender = false;

function payload(){return {scene:$("scene").value,angle:Number($("angle").value),obj:customOBJ,options:{shading:$("shading").value,lights:$("lights").value,backend:$("backend").value,cull:$("cull").checked,perspective_correct:$("correct").checked}};}
function status(message,error=false){$("status").textContent=message;$("status").classList.toggle("error",error);}
function display(){if(!images)return;$("rendered").src="data:image/png;base64,"+(depthView?images.depth:images.image);$("rendered").alt=depthView?"Depth buffer, nearer surfaces shown brighter":"Python-rendered "+images.model;$("color-view").classList.toggle("active",!depthView);$("depth-view").classList.toggle("active",depthView);$("color-view").setAttribute("aria-pressed",String(!depthView));$("depth-view").setAttribute("aria-pressed",String(depthView));}
function setBusy(value,message="Rendering scene") {busy=value;$("busy").hidden=!value;$("busy-text").textContent=message;$("render").disabled=value;$("export").disabled=value;$("save").disabled=value;}
async function post(route,data){const response=await fetch(route,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});const result=await response.json();if(!response.ok)throw new Error(result.error||"Request failed.");return result;}

async function renderScene(){
  if(busy){queueRender=true;return;}
  setBusy(true);queueRender=false;
  const settings=payload();
  $("shading-help").textContent=help[settings.options.shading];
  $("scene-help").textContent=customOBJ?"Your imported OBJ, positioned and shaded by the Python renderer.":sceneHelp[settings.scene];
  try{
    images=await post("/api/render",settings);display();
    const s=images.stats;
    $("time").textContent=s.render_ms.toFixed(1)+" ms";
    $("triangles").textContent=s.input_triangles.toLocaleString();
    $("culled").textContent=s.culled_triangles.toLocaleString();
    $("pixels").textContent=s.visible_pixels.toLocaleString();
    status(`${images.model} · ${s.rasterized_triangles.toLocaleString()} rasterized triangles · ${s.clipped_triangles} clipped`);
  }catch(error){stopRotation();status(error.message+" Keep the Python terminal running.",true);}
  finally{setBusy(false);}
  if(queueRender){queueRender=false;renderScene();return;}
  if(rotating)setTimeout(()=>{if(!rotating)return;let angle=Number($("angle").value)+5;if(angle>180)angle=-180;$("angle").value=angle;$("angle-value").textContent=angle+"°";renderScene();},40);
}
function stopRotation(){rotating=false;$("rotate").textContent="↻ Rotate";$("rotate").setAttribute("aria-pressed","false");}
function toggleRotation(){rotating=!rotating;$("rotate").textContent=rotating?"Ⅱ Pause":"↻ Rotate";$("rotate").setAttribute("aria-pressed",String(rotating));if(rotating&&!busy)renderScene();}
$("render").addEventListener("click",renderScene);
$("rotate").addEventListener("click",toggleRotation);
for(const id of ["scene","shading","lights","cull","correct","backend"]){$(id).addEventListener("change",()=>{stopRotation();if(id==="scene"){$("angle").value=(["teapot","cube"].includes($(id).value)?-20:0);$("angle-value").textContent=$("angle").value+"°";}renderScene();});}
$("angle").addEventListener("input",()=>{$("angle-value").textContent=$("angle").value+"°";});
$("angle").addEventListener("change",()=>{stopRotation();renderScene();});
$("color-view").addEventListener("click",()=>{depthView=false;display();});
$("depth-view").addEventListener("click",()=>{depthView=true;display();});
$("save").addEventListener("click",()=>{if(!images)return;const a=document.createElement("a");a.href=$("rendered").src;a.download=(depthView?"depth-buffer":"rendered-scene")+".png";a.click();});
$("obj").addEventListener("change",async()=>{const file=$("obj").files[0];if(!file)return;if(file.size>6*1024*1024){status("Choose an OBJ file smaller than 6 MB.",true);return;}stopRotation();customOBJ=await file.text();$("obj-name").textContent=file.name;$("clear-obj").hidden=false;$("scene").disabled=true;renderScene();});
$("clear-obj").addEventListener("click",()=>{customOBJ=null;$("obj").value="";$("obj-name").textContent="";$("clear-obj").hidden=true;$("scene").disabled=false;renderScene();});
document.querySelectorAll("[data-shading]").forEach(card=>card.addEventListener("click",()=>{stopRotation();customOBJ=null;$("obj").value="";$("obj-name").textContent="";$("clear-obj").hidden=true;$("scene").disabled=false;$("scene").value="teapot";$("shading").value=card.dataset.shading;$("angle").value=-20;$("angle-value").textContent="−20°";renderScene();window.scrollTo({top:0,behavior:"smooth"});}));
$("export").addEventListener("click",async()=>{if(busy)return;stopRotation();setBusy(true,"Generating 36 animation frames");status("Generating your turntable GIF. This can take a few seconds.");try{const result=await post("/api/turntable",payload());const a=document.createElement("a");a.href=result.url;a.download="turntable.gif";a.click();status(`Saved turntable GIF · ${result.report.frames} frames · ${result.report.playback_seconds} seconds`);}catch(error){status(error.message,true);}finally{setBusy(false);if(queueRender)renderScene();}});
document.addEventListener("keydown",event=>{if(event.code==="Space"&&!/INPUT|SELECT|BUTTON|TEXTAREA/.test(document.activeElement.tagName)){event.preventDefault();toggleRotation();}});
renderScene();
