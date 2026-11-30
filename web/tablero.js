"use strict";
const $ = id => document.getElementById(id);
const fuentes = {escenario:"Escenario inventado", prueba_github:"Prueba de GitHub", regla_jira:"Regla de Jira"};
const colores = ["#9db6c3","#89c1fa","#c9aff8","#f0c17b","#85e2c9"];
const fmt = new Intl.NumberFormat("es", {maximumFractionDigits:1});
const fecha = new Intl.DateTimeFormat("es", {timeZone:"UTC",day:"2-digit",month:"short",year:"numeric",hour:"2-digit",minute:"2-digit",hour12:false});
let model, busy=false, loaded=0;
const el = (tag,txt,cls) => {const x=document.createElement(tag); if(txt!=null)x.textContent=txt; if(cls)x.className=cls; return x;};
const enlace = (text,href) => {const a=el("a",text); a.href=href; return a;};
const ts = value => value?fecha.format(new Date(value))+" UTC":"—";
const phase = code => model.estados[code] || "Por conciliar";
function options(id,entries) {
  const select=$(id); const prev=select.value; const keep=select.querySelector('option[value=""]');
  select.replaceChildren(...(keep?[keep]:[]));
  for (const [k,v] of entries) { const opt=el("option",v); opt.value=k; select.append(opt); }
  if([...select.options].some(o=>o.value===prev)) select.value=prev;
}
function table(headers,rows,empty) {
  if(!rows.length)return el("p",empty,"vacio");
  const t=el("table",null,"tabla"), head=t.createTHead().insertRow(), body=t.createTBody();
  for(const [name,cls] of headers){const th=el("th",name,cls);th.scope="col";head.append(th);}
  for(const row of rows){const tr=body.insertRow(); row.forEach((entry,i)=>{const td=tr.insertCell(); if(headers[i][1])td.className=headers[i][1]; if(entry instanceof Node)td.append(entry);else td.textContent=entry;});}
  return t;
}
function mediana(vals) {
  if(!vals.length)return null;
  const sorted=vals.toSorted((a,b)=>a-b), mid=Math.floor(sorted.length/2);
  return sorted.length%2?sorted[mid]:(sorted[mid-1]+sorted[mid])/2;
}
function movimiento(e, ind) {
  const bit=el("span",fuentes[e.canal],"canal");
  const run=e.run?enlace("Ver ejecución ↗","https://github.com/Diego0106/orbita-bitacora/actions/runs/"+e.run):"—";
  const row=[ts(e.ocurrido)];
  if(ind) row.push(enlace(e.alias,"#historias/"+e.alias));
  row.push(phase(e.desde)+" → "+phase(e.hasta),bit,run);
  return row;
}
function resumen(){
  const historias=model.historias.filter(h=>(!$("sprint").value||h.sprint===$("sprint").value)&&(!$("modulo").value||h.modulo===$("modulo").value));
  const ids=new Set(historias.map(h=>h.alias)),movs=model.eventos.filter(e=>ids.has(e.alias));
  const duraciones=historias.filter(h=>h.ciclo_h!==null).map(h=>h.ciclo_h), ciclo=mediana(duraciones);
  $("corte").textContent=ts(model.generado);$("seleccion").textContent=historias.length+" de "+model.historias.length+" historias";
  const metrics=[["Trabajo en curso",historias.filter(h=>["curso","revision","listo"].includes(h.estado)).length,"Desarrollo, revisión o lista"],
    ["Entregadas",historias.filter(h=>h.estado==="hecho").length,"En su estado actual"],
    ["Ciclo mediano",ciclo===null?"—":fmt.format(ciclo)+" h",duraciones.length+" historias con ciclo completo"],
    ["Retornos a desarrollo",historias.reduce((n,h)=>n+h.retornos,0),"Desde revisión"]];
  $("kpis").replaceChildren(...metrics.map(([k,v,n])=>{const box=el("div",null,"kpi");box.append(el("p",k),el("strong",v),el("small",n));return box;}));
  let states=Object.entries(model.estados);
  if(historias.some(h=>!h.estado)) states.push([null,"Por conciliar"]);
  const totals=states.map(([key])=>historias.filter(h=>h.estado===key).length);
  $("barras").replaceChildren(...states.map(([key,label],i)=>{
    const b=el("div",null,"bar"),bar=el("meter");bar.min=0;bar.max=Math.max(1,...totals);bar.value=totals[i];bar.style.setProperty("--barra",colores[i]||"#aaa");bar.setAttribute("aria-label",label);b.append(el("span",label),bar,el("b",totals[i]));return b;}));
  $("fuentes").replaceChildren(...Object.entries(fuentes).map(([k,n])=>{const r=el("div",null,"row-src");r.append(el("span",n),el("b",movs.filter(e=>e.canal===k).length));return r;}));
  $("actividad").replaceChildren(table([["Fecha del cambio"],["Historia"],["Transición"],["Origen"],["Traza","aux"]],movs.slice(-8).reverse().map(e=>movimiento(e,true)),"No hay movimientos para esta selección."));
}
function story(){
  const h=model.historias.find(r=>r.alias===$("historia").value);
  if(!h)return;
  const pairs=[["Historia",h.titulo],["Estado actual",phase(h.estado)],["Módulo",model.modulos[h.modulo]],["Sprint y estimación",model.sprints[h.sprint]+" · "+h.puntos+" puntos"],["Reaperturas",h.reabiertas],["Calidad del historial",h.calidad==="continua"?"Cadena continua":"Requiere conciliación"]];
  $("detalle").replaceChildren(...pairs.flatMap(([k,v])=>[el("dt",k),el("dd",v)]));
  const moves=model.eventos.filter(e=>e.alias===h.alias).reverse();
  $("historial").replaceChildren(table([["Fecha del cambio"],["Transición"],["Origen"],["Traza","aux"]],moves.map(e=>movimiento(e,false)),"Historia en su estado inicial. Aún no tiene movimientos."));
  const visits=model.intervalos.filter(i=>i.alias===h.alias).reverse();
  $("intervalos").replaceChildren(table([["Estado"],["Entrada"],["Salida","aux"],["Duración"],["Intervalo"]],visits.map(i=>[phase(i.estado),ts(i.inicio),i.fin?ts(i.fin):"Abierto",i.horas==null?"—":fmt.format(i.horas)+" h",i.calidad]),"Aún no hay intervalos."));
}
function vista(){
  const [raw,alias]=location.hash.slice(1).split("/"),name=["historias","arquitectura"].includes(raw)?raw:"flujo";
  for(const n of ["flujo","historias","arquitectura"])$("seccion-"+n).hidden=n!==name;
  document.querySelectorAll("nav a").forEach(a=>{if(a.hash==="#"+name)a.setAttribute("aria-current","page");else a.removeAttribute("aria-current");});
  if(name==="historias"&&model){if(alias&&model.historias.some(h=>h.alias===alias))$("historia").value=alias;story();}
}
async function leer(){
  if(busy)return;busy=true;
  try {
    const url=new URL("./datos.json",location.href);url.searchParams.set("t",Math.floor(Date.now()/30000));
    const res=await fetch(url,{cache:"no-store"}); if(!res.ok)throw Error();
    const fresh=await res.json();
    if(fresh.version!==1||!Array.isArray(fresh.eventos))throw Error();
    if(!model||model.generado!==fresh.generado){
      model=fresh; options("sprint",Object.entries(model.sprints));options("modulo",Object.entries(model.modulos));
      options("historia",model.historias.map(h=>[h.alias,h.alias+" · "+h.titulo]));
      resumen();story();vista();
    }
    loaded=Date.now();$("aviso").textContent="";
  }catch{$("aviso").textContent=loaded?"La actualización falló. Se muestra el último cálculo disponible.":"No se pudo cargar el registro. Se reintentará automáticamente.";}
  finally{busy=false;}
}
for(const id of ["sprint","modulo"])$(id).addEventListener("change",resumen);
$("historia").addEventListener("change",()=>{location.hash="historias/"+$("historia").value;});
window.addEventListener("hashchange",vista);
document.addEventListener("visibilitychange",()=>{if(!document.hidden)leer();});
vista();leer();setInterval(()=>{if(!document.hidden)leer();},30000);
