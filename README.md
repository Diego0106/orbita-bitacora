# Órbita · bitácora de historias

Observatorio de producto para una web ficticia de reservas astronómicas. El catálogo, sus módulos, puntos, sprints y títulos son inventados. Las personas pueden leer el [dashboard público](https://diego0106.github.io/orbita-bitacora/) y descargar los CSV desde [Arquitectura](https://diego0106.github.io/orbita-bitacora/#arquitectura). El panel muestra el origen de los movimientos. Una prueba manual en GitHub usa su propio canal.

## Arquitectura

```mermaid
flowchart LR
  subgraph J["Jira Cloud · proyecto de ejercicio"]
    A["Una persona cambia el estado"] --> B["Work item transitioned"]
    B --> C{"¿Historia y etiqueta de demo permitidas?"}
    C -->|Sí| D["Asignar alias y traducir estados con tablas locales"]
    C -->|No| X["Finalizar"]
  end
  D -->|"HTTPS POST con autenticación · alias, desde, hasta, ocurrido"| G["GitHub API · workflow_dispatch · jira.yml"]
  T["Prueba manual · simular.yml"] --> V
  G --> V["Runner de GitHub · validar catálogo y fecha UTC"]
  V --> I{"¿Existe la huella del movimiento?"}
  I -->|Nuevo| L["Git · un archivo por evento y commit"]
  I -->|Reenvío| P
  L --> P["Runner · revisar última versión de main"]
  K["Catálogos y escenario inventados"] --> P
  P --> M["Ordenar por tiempo del cambio · estados, intervalos, devoluciones y ciclo"]
  M --> H["GitHub Pages · HTML + JSON + CSV"]
  H --> U["Navegador · consulta cada 30 s"]
```

La clave de la historia, el sitio de Jira, el texto de trabajo y la identidad de quien la mueve pertenecen al entorno de origen. El mensaje público tiene exactamente cuatro campos. Toda persona con acceso al sitio público puede descargar el modelo completo.

## Conectar Jira

1. Selecciona un proyecto de ejercicio en el que puedas administrar automatizaciones. Crea una historia inventada que comience en el estado equivalente a `cola`. Ponle la etiqueta `orbita-demo` y asígnale el alias público `LUNA-12` en tu configuración. Esa historia parte del estado pendiente en el catálogo.
2. Crea una regla de proyecto con el disparador **Work item transitioned** para cualquier par de estados. Agrega una condición JQL restringida a la clave de la historia de ejercicio y a `labels = "orbita-demo"`. Puedes incluir varias claves autorizadas y usar una tabla de equivalencias para sus alias.
3. Agrega la acción **Create lookup table** con nombre `estadosPublicos`. Usa los identificadores de los cinco estados reales como claves locales. Sus valores públicos permitidos son `cola`, `curso`, `revision`, `listo` y `hecho`. Para un flujo de tres estados basta mapear `cola`, `curso` y `hecho`. Comprueba en tu regla los valores de `changelog.status.from` y `changelog.status.to`.
4. En **Send web request** elige **POST**, cuerpo **Custom data**, URL `https://api.github.com/repos/Diego0106/orbita-bitacora/actions/workflows/jira.yml/dispatches`. Configura `Content-Type: application/json`, `Accept: application/vnd.github+json` y `Authorization: Bearer <credencial dedicada>`. Activa **Hidden** sobre el valor de Authorization antes de guardar. Un token detallado de GitHub puede limitarse a este único repositorio con **Actions · Read and write**. Define una expiración y renueva el secreto en Jira antes de ella. Restringe la edición de la regla a quienes administran esta integración.
5. Para la historia de ejercicio usa este cuerpo. Las cadenas entre comillas en la tabla son códigos cerrados. Un estado sin correspondencia provoca un rechazo en el validador. Para una regla con varias historias, sustituye el alias fijo por una consulta a una segunda tabla de alias y mantén la condición de claves permitidas.

```json
{
  "ref": "main",
  "inputs": {
    "alias": "LUNA-12",
    "desde": "{{estadosPublicos.get(changelog.status.from)}}",
    "hasta": "{{estadosPublicos.get(changelog.status.to)}}",
    "ocurrido": "{{issue.updated.jiraDateTime}}"
  }
}
```

6. Activa la regla y mueve la historia manualmente. Revisa el **Audit log** de Jira, el workflow **Recibir transición de Jira**, el archivo nuevo en Git y la fila de `LUNA-12` con origen **Regla de Jira** en Pages. La fecha del campo `ocurrido` es la actualización de Jira presente en el evento de transición. Una respuesta exitosa de la API confirma aceptación del envío. El resultado de la ejecución y el nuevo archivo de Pages confirman el procesamiento y el despliegue.

## Probar exclusivamente en GitHub

En **Actions → Probar movimiento en GitHub → Run workflow**, introduce el alias de prueba `LUNA-11`, su estado actual como `desde`, el nuevo estado como `hasta` y una fecha ISO 8601 con zona. Cada prueba queda con origen **Prueba de GitHub**. Los reintentos deben conservar los mismos cuatro campos, especialmente la fecha original. El acceso de lectura al sitio es público. Despachar un workflow requiere permiso de escritura apropiado.

## Modelo

| Archivo o entidad | Granularidad y uso |
| --- | --- |
| `data/catalogo.json` | Una historia por alias, con alta ficticia en estado pendiente, módulo, sprint y puntos. Los tres últimos atributos son fijos en este escenario. |
| `data/escenario.csv` | Movimientos de un escenario escrito a mano. |
| `data/eventos/AAAA-MM/<huella>.json` | Un movimiento recibido. Identidad SHA-256 de alias, estado de origen, destino e instante UTC normalizado a milisegundos. Registra canal, instante de procesamiento en el runner y ejecución inicial. Un reenvío conserva la primera recepción. |
| `historias.csv` | Estado conocido al corte, última entrada, volumen de movimientos, reaperturas, retornos, horas de ciclo y calidad. |
| `transiciones.csv` | Una fila por movimiento de cualquier canal. Une con historias por alias y con una ejecución por `run`. |
| `intervalos.csv` | Una visita a un estado. Incluye inicio, fin, horas corridas y calidad. El intervalo abierto se mide al corte. Un salto de estado o un empate ambiguo deja la duración afectada vacía. |
| `datos.json` | Tablas y dimensiones públicas más versión del modelo, revisión Git y hora UTC de generación. |

**Métricas.** WIP cuenta historias actualmente en curso, en revisión o listas para entregar. Entregadas cuenta historias cuyo último estado conocido es hecho. El ciclo mediano se calcula sobre ciclos completos y continuos, desde la primera entrada en curso hasta la última entrega. Una reapertura sale del estado hecho. Un retorno pasa de revisión a curso. El rendimiento por período se puede calcular sobre `transiciones.csv` contando alias distintos que llegan a hecho en ese período. Un mismo alias puede entregarse de nuevo en otro período. El esfuerzo registrado en horas requeriría una fuente de worklogs.

**Tiempo y cobertura.** La historia parte de un alta sintética. El registro de Jira empieza con la activación de su regla. Un salto marca un tramo con historial incompleto. Dos transiciones perdidas que vuelvan al mismo estado pueden pasar inadvertidas. Los eventos tardíos se reordenan por su hora de origen. Para un histórico anterior, una conciliación requiere acceso autorizado al changelog de las historias seleccionadas. La información de sprint y puntos solo puede analizarse históricamente si se capturan también sus cambios.

## Operación y permisos

| Recurso | Acceso requerido |
| --- | --- |
| Jira | Quien prueba necesita mover la historia. Quien configura necesita administrar la automatización del proyecto, realizar un envío web y, si se aplica una lista de destinos autorizados, permitir `api.github.com`. |
| GitHub | Dueño o administrador configura Actions y Pages con fuente **GitHub Actions**. La credencial de Jira requiere Actions de escritura limitada a este repo. |
| Runner | GitHub emite el token efímero de cada trabajo. El de registro usa Contents de escritura en `main`. El publicador usa Contents de lectura, Pages e ID token de escritura. Las políticas de la rama deben permitir los commits del bot. |
| Lectores | Abrir Pages o descargar los datos es público. El navegador solo consulta archivos públicos de esta demo. |

El registro reintenta las colisiones de escritura y reconoce un envío repetido. Los despliegues se serializan y leen la última revisión. Si falla solo la publicación, ejecuta **Publicar observatorio** para reconstruir desde Git. Ante un evento faltante, revisa primero la auditoría de Jira y reenvía desde la fuente los cuatro valores originales. Un `401/403` suele exigir revisar el secreto, los permisos o las políticas de la organización. Un `404` puede indicar destino, rama o acceso incorrectos. Un workflow fallido conserva una traza en Actions. Las cuotas, colas, conectividad y tiempos de despliegue impiden garantizar actualización instantánea o entrega absoluta.

**Costos.** La demo usa un repositorio público con runner Linux estándar de GitHub, GitHub Pages y la cuota de Jira Automation. La configuración prescinde de servidores propios, base de datos y servicios de IA. La administración de Jira puede revisar el consumo efectivo en Automation → Usage. Revisa los límites vigentes al llevarla a otro plan. [GitHub Actions](https://docs.github.com/en/actions/concepts/billing-and-usage) · [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) · [Pasos de Jira Automation](https://support.atlassian.com/cloud-automation/docs/how-is-my-usage-calculated/)

**Documentación del envío.** [GitHub workflow dispatch](https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event) · [Acciones y valores ocultos en Jira](https://support.atlassian.com/cloud-automation/docs/jira-automation-actions/) · [Valores del changelog](https://support.atlassian.com/cloud-automation/docs/jira-smart-values-issues/)

## Compilar

```sh
python3 -m unittest discover -s scripts -p 'test_*.py'
python3 scripts/modelo.py
python3 -m http.server --directory dist 8080
```
