"""Guarda un movimiento por identidad y resuelve carreras con otros envíos."""
import json
import os
import random
import subprocess
import time

from modelo import DATA, ROOT, ahora, clave, datos_publicos, leer_eventos

def git(*args, check=True):
    return subprocess.run(["git", *args], cwd=ROOT, check=check, stdout=subprocess.DEVNULL).returncode

def registrar():
    channel=os.environ["CANAL"]
    if channel not in {"regla_jira","prueba_github"}:
        raise ValueError("Canal no admitido.")
    inputs=json.loads(open(os.environ["GITHUB_EVENT_PATH"]).read())["inputs"]
    if set(inputs)!={"alias","desde","hasta","ocurrido"}:
        raise ValueError("Esquema de entrada no admitido.")
    row=datos_publicos(**inputs)
    processed=ahora()
    if row["ocurrido"]>processed:
        raise ValueError("Fecha de origen posterior a la recepción.")
    identity=clave(row)
    path=DATA/"eventos"/row["ocurrido"][:7]/f"{identity}.json"
    row.update(canal=channel,procesado=processed,run=os.environ["GITHUB_RUN_ID"])
    git("config","user.name","github-actions[bot]")
    git("config","user.email","41898282+github-actions[bot]@users.noreply.github.com")
    for attempt in range(12):
        git("fetch","--quiet","origin","main")
        git("checkout","--quiet","--detach","FETCH_HEAD")
        if any(e["id"]==identity for e in leer_eventos()):
            print("Evento ya registrado. Se conserva el primer registro.")
            return
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(row,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        git("add","--",str(path.relative_to(ROOT)))
        git("commit","--quiet","-m",f"Registrar movimiento de {row['alias']}")
        if not git("push","--quiet","origin","HEAD:refs/heads/main",check=False):
            print(f"Movimiento registrado para {row['alias']}.")
            return
        time.sleep(random.uniform(0.3,1.2)*(1+attempt))
    raise SystemExit("No se pudo actualizar el registro. Reejecuta este envío con los mismos datos.")

if __name__=="__main__":
    registrar()
