"""Modelo reproducible de transiciones del observatorio. Solo biblioteca estándar."""
import csv
import hashlib
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CATALOGO = json.loads((DATA / "catalogo.json").read_text())
ESTADOS = CATALOGO["estados"]
HISTORIAS = {h["alias"]: h for h in CATALOGO["historias"]}
CANALES = {"escenario", "prueba_github", "regla_jira"}

def instante(value):
    if not isinstance(value, str) or len(value) > 40 or "T" not in value:
        raise ValueError("Se requiere una fecha ISO 8601 con zona horaria.")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("La fecha debe incluir zona horaria.")
    return dt.astimezone(timezone.utc)

def iso(dt):
    return dt.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")

def ahora():
    return iso(datetime.now(timezone.utc))

def datos_publicos(alias, desde, hasta, ocurrido):
    if alias not in HISTORIAS or desde not in ESTADOS or hasta not in ESTADOS or desde == hasta:
        raise ValueError("Alias o transición fuera del catálogo.")
    when = instante(ocurrido)
    if when < instante(HISTORIAS[alias]["inicio"]):
        raise ValueError("Transición anterior al inicio del escenario.")
    return {"alias":alias, "desde":desde, "hasta":hasta, "ocurrido":iso(when)}

def clave(row):
    identidad = [row[k] for k in ("alias","desde","hasta","ocurrido")]
    return hashlib.sha256(json.dumps(identidad, separators=(",",":")).encode()).hexdigest()

def leer_eventos():
    with (DATA / "escenario.csv").open(newline="") as f:
        rows = [dict(datos_publicos(**r), canal="escenario", procesado=None, run=None) for r in csv.DictReader(f)]
    for path in sorted((DATA / "eventos").rglob("*.json")):
        r = json.loads(path.read_text())
        safe = datos_publicos(*(r[k] for k in ("alias","desde","hasta","ocurrido")))
        if set(r) != {*safe, "canal", "procesado", "run"} or r["canal"] not in CANALES - {"escenario"}:
            raise ValueError("Esquema de evento no admitido.")
        if clave(safe) != path.stem or not isinstance(r["run"],str) or not r["run"].isascii() or not r["run"].isdigit():
            raise ValueError("Identidad de evento no válida.")
        rows.append(dict(safe,canal=r["canal"],procesado=iso(instante(r["procesado"])),run=r["run"]))
    ids = [clave(r) for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("Identidad repetida en el registro.")
    return sorted([dict(r,id=clave(r)) for r in rows], key=lambda r:(r["ocurrido"],r["alias"],r["id"]))

def horas(inicio,fin):
    return round((instante(fin)-instante(inicio)).total_seconds()/3600, 3)

def proyectar(catalogo,eventos,corte):
    historias,intervalos=[],[]
    for h in catalogo:
        alias=h["alias"]
        moves=sorted((r for r in eventos if r["alias"]==alias and r["ocurrido"]<=corte),key=lambda r:(r["ocurrido"],r["id"]))
        estado,desde="cola",iso(instante(h["inicio"]))
        first=None
        done=None
        reabiertas=retornos=0
        continua=True
        intervalos_h=[]
        pos=0
        while pos<len(moves):
            grupo=[moves[pos]]
            pos+=1
            while pos<len(moves) and moves[pos]["ocurrido"]==grupo[0]["ocurrido"]:
                grupo.append(moves[pos]); pos+=1
            t=grupo[0]["ocurrido"]
            # Las marcas empatadas se ordenan únicamente si hay un camino inequívoco.
            while grupo:
                matches=[e for e in grupo if e["desde"]==estado]
                if len(matches)!=1 and len(grupo)>1:
                    continua=False
                    intervalos_h.append({"alias":alias,"estado":estado,"inicio":desde,"fin":t,"horas":None,"calidad":"ambiguo"})
                    estado,desde=None,t
                    break
                ev=matches[0] if matches else grupo[0]
                seg=estado==ev["desde"]
                intervalos_h.append({"alias":alias,"estado":estado,"inicio":desde,"fin":t,"horas":horas(desde,t) if seg else None,"calidad":"continuo" if seg else "hueco"})
                continua=continua and seg
                if ev["hasta"]=="curso" and first is None: first=t
                if ev["hasta"]=="hecho": done=t
                if ev["desde"]=="hecho": reabiertas+=1
                if ev["desde"]=="revision" and ev["hasta"]=="curso": retornos+=1
                estado,desde=ev["hasta"],t
                grupo.remove(ev)
        intervalos_h.append({"alias":alias,"estado":estado,"inicio":desde,"fin":None,"horas":horas(desde,corte) if estado else None,"calidad":"abierto" if estado else "ambiguo"})
        intervalos.extend(intervalos_h)
        historias.append(dict(h, estado=estado, desde=desde, movimientos=len(moves), reabiertas=reabiertas, retornos=retornos,
                    ciclo_h=horas(first,done) if continua and estado=="hecho" and first and done else None,
                    calidad="continua" if continua else "revisar"))
    return historias,intervalos

def escribir_csv(path,rows,fields):
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f, fieldnames=fields,lineterminator="\n"); w.writeheader()
        for row in rows: w.writerow({k:row.get(k) for k in fields})

def construir():
    dest=ROOT/"dist"
    shutil.copytree(ROOT/"web",dest,dirs_exist_ok=True)
    now=ahora()
    events=leer_eventos()
    if any(x["ocurrido"]>now for x in events):
        raise ValueError("Hay un evento con fecha futura.")
    hs,ints=proyectar(HISTORIAS.values(),events,now)
    out={"version":1,"generado":now,"revision":os.environ.get("REVISION","local"),
         "estados":ESTADOS,"modulos":CATALOGO["modulos"],"sprints":CATALOGO["sprints"],"historias":hs,"eventos":events,"intervalos":ints}
    (dest/"datos.json").write_text(json.dumps(out,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    escribir_csv(dest/"historias.csv",hs,("alias","titulo","modulo","sprint","puntos","inicio","estado","desde","movimientos","reabiertas","retornos","ciclo_h","calidad"))
    escribir_csv(dest/"transiciones.csv",events,("id","alias","desde","hasta","ocurrido","canal","procesado","run"))
    escribir_csv(dest/"intervalos.csv",ints,("alias","estado","inicio","fin","horas","calidad"))
    print(f"{len(hs)} historias · {len(events)} transiciones · {len(ints)} intervalos")

if __name__=="__main__":
    construir()
