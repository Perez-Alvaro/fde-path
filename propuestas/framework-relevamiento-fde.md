# Framework de Trabajo FDE: Relevamiento y Diseño de Propuestas de IA

**Playbook operativo reutilizable · Forward Deployed Engineer (FDE)**

| Campo | Detalle |
| --- | --- |
| **Propósito** | Estandarizar el descubrimiento, validación, acotamiento y armado de propuestas de IA en producción |
| **Alcance** | Agnóstico de cliente e industria (ERP, RRHH, Operaciones, Soporte, Finanzas, Comercial) |
| **Horizonte típico de piloto** | 4 a 10 semanas (MVP medible contra línea de base, sin riesgo sobre sistemas productivos) |
| **Autor** | Álvaro Perez — Forward Deployed Engineer |

---

## 1. Propósito y Principios de Ingeniería FDE

Un Forward Deployed Engineer no empieza escribiendo código ni proponiendo modelos de lenguaje aislados: parte del dolor operativo, releva restricciones reales junto a quienes ejecutan el proceso y entrega un sistema en producción medible. Toda propuesta basada en este framework respeta seis principios no negociables:

1. **Impacto medible desde el día 1 (*Baseline* + KPIs):** no se construye sin medir primero cuánto tarda, cuesta o falla el proceso manual actual.
2. **Aprobación humana (*Human-in-the-Loop*, HITL):** la IA extrae, clasifica, consulta documentación y prepara borradores, pero ninguna acción crítica sobre un sistema del cliente se confirma sin validación humana explícita.
3. **Control de acceso por rol (RBAC):** separación estricta entre al menos dos perfiles de usuario (quien opera o solicita vs. quien audita, aprueba o accede a datos sensibles/financieros).
4. **Cálculos críticos determinísticos:** el LLM y el RAG interpretan lenguaje natural, formularios o documentos no estructurados; la aritmética, las reglas fijas y la validación de tipos corren en código determinístico con esquemas estrictos (*Pydantic*).
5. **Privacidad desde el diseño (*Privacy by Design*):** los pilotos se validan con entornos aislados (ej. contenedores Docker) y datos ficticios o anonimizados, sin exponer información sensible real.
6. **Observabilidad integral:** trazabilidad de qué documento consultó el asistente, qué estructura extrajo, qué propuso, cuánto tardó y qué corrigió o aprobó el revisor humano.

---

## 2. Fase 0 — Filtro Go / No-Go (Semáforo de Viabilidad 7+1)

Antes de invertir horas de arquitectura o redactar una propuesta formal, calificar la oportunidad contra los 7 requisitos obligatorios más el horizonte de entrega:

| # | Criterio de calificación | Pregunta de control rápido | Estado |
| --- | --- | --- | --- |
| **1** | **Proceso manual repetitivo** | ¿Alguien ejecuta esta tarea repetitivamente a mano hoy (copiar, transcribir, cruzar, clasificar)? | [Go / No-Go] |
| **2** | **Acceso a operador real** | ¿Podemos entrevistar al menos 20–30 min a una persona real que hoy hace o supervisa el trabajo? | [Go / No-Go] |
| **3** | **Base documental consultable** | ¿Existen manuales, políticas, convenios, contratos o fichas que el asistente deba consultar (RAG)? | [Go / No-Go] |
| **4** | **Acción con aprobación humana** | ¿Hay al menos una escritura/registro sobre un sistema o planilla que convenga validar antes de confirmar? | [Go / No-Go] |
| **5** | **Separación por roles (RBAC)** | ¿Existen al menos dos roles de usuario que no deberían ver la misma información o ejecutar las mismas acciones? | [Go / No-Go] |
| **6** | **Medibilidad actual (*Baseline*)** | ¿Se puede medir hoy cuánto tarda, cuánto cuesta o cuántos errores tiene el proceso? | [Go / No-Go] |
| **7** | **Seguridad de datos / Sandbox** | ¿Se puede desarrollar y probar con datos ficticios o anonimizados sin exponer datos sensibles reales? | [Go / No-Go] |
| **8** | **Horizonte acotado (<=10 sem.)** | ¿Existe un recorte MVP de alto impacto construible e integrable de punta a punta en <=10 semanas? | [Go / No-Go] |

*Regla de decisión:* si falla el punto 2 (sin acceso a usuario real), el 6 (imposible de medir) o el 7 (restricción insalvable de datos), reformular el alcance antes de comprometer una propuesta.

---

## 3. Fase 1 — Mapa de Stakeholders

No todos los interlocutores buscan lo mismo ni tienen la misma capacidad de habilitar o frenar un proyecto. Mapear siempre cinco perfiles antes de iniciar el relevamiento:

| Rol en el cliente | Qué le importa | Qué obtenés en la entrevista | Riesgo si se lo ignora |
| --- | --- | --- | --- |
| **Economic Sponsor** *(Gerencia / Dirección)* | ROI, ahorro operativo, reducción de riesgo y tiempo de retorno. | Presupuesto, prioridad estratégica y KPI de negocio objetivo. | Proyecto sin sponsor ni decisión de escalar tras el piloto. |
| **Product Owner (PO)** *(Líder funcional)* | Cumplimiento de reglas, prioridades de negocio y adopción del área. | Alcance MVP, criterios de aceptación y validación de alternativas. | Construir funciones secundarias y desalinear el flujo real. |
| **SME / Operador** *(Quien hace el trabajo hoy)* | Reducir carga manual, evitar errores y no sumar fricción diaria. | Proceso AS-IS real (atajos, papel, excepciones y cuellos de botella). | Solución teórica que falla en el campo o nadie adopta. |
| **Data Owner / IT** *(Dueño de sistemas y datos)* | Estabilidad del ERP/sistema destino, APIs y calidad de datos. | Esquemas, permisos de lectura/escritura, formatos de entrada/salida. | Bloqueo técnico tardío por falta de API o acceso a tablas. |
| **Seguridad / Compliance / DPO** | Privacidad, soberanía de datos, auditoría y validez legal/gremial. | Restricciones de nube/PII, requisitos de firmas y anonimización. | Cancelación a mitad de camino (causa #1 de freno en IA). |

---

## 4. Fase 2 — Protocolo de Entrevista Deep Dive

### Agenda estándar (versión compacta 30 min · versión extendida 60 min)

| Bloque | Compacto (30 min) | Extendido (60 min) | Objetivo principal |
| --- | --- | --- | --- |
| **1. Proceso AS-IS y Roles** | Min 0–5 | Min 0–12 | Mapear flujo real en <=8 pasos, identificar operador real y roles RBAC. |
| **2. Dolor cuantificado y Baseline** | Min 5–13 | Min 12–25 | Medir volumen, tiempos, tasas de error y localizar el cuello de botella con datos. |
| **3. Reglas (RAG), Contrato y HITL** | Min 13–20 | Min 25–40 | Levantar documentos fuente, tipos de datos, casos grises y punto de aprobación humana. |
| **4. Alternativas, Riesgos y Alcance** | Min 20–26 | Min 40–52 | Contrastar alternativas (Valor vs. Viabilidad), barreras culturales/legales y recorte MVP. |
| **5. Cierre, Shadowing e Insumos** | Min 26–30 | Min 52–60 | Pedir muestras reales anonimizadas, reglas escritas y planilla/sistema destino. |

### Banco de preguntas clave específicas para IA

- **Desbloqueo de fricción:** *"¿Cuál es la tarea que más tiempo les quita en cada cierre y por qué todavía no la automatizaron?"*
- **Incertidumbre y HITL:** *"¿Qué tan grave es que el asistente se equivoque en este paso? ¿Qué debe quedar siempre pendiente de aprobación humana?"*
- **Casos grises:** *"¿Existen casos donde dos especialistas del equipo interpretan distinto una misma novedad o regla?"*
- **Casos fallidos históricos:** *"¿Qué pasa cuando llega un insumo incompleto, tachado, ilegible o sin firma? ¿Cuáles son los errores más caros?"*
- **Intentos previos:** *"¿Ya intentaron resolver esto con una app, planilla o consultora? ¿Qué funcionó y qué trabó la adopción?"*
- **Restricciones de datos (*Privacy by Design*):** *"¿Qué datos no pueden salir nunca sin anonimizar y qué roles tienen restringida su visualización?"*

---

## 5. Fase 3 — De la Entrevista a los Artefactos de Diseño

Todo relevamiento se traduce inmediatamente en seis artefactos estructurados antes de escribir código de aplicación:

### 5.1 Mapa AS-IS (<=8 pasos) y Cuello de Botella con Dato

1. Documentar el flujo real ("tal como es", incluyendo atajos y soporte en papel o correo) en **máximo 8 pasos**: `Paso | Actividad | Responsable | Entrada/Herramienta | Salida | Tiempo / ¿Cuello?`.
2. Respaldar el cuello de botella principal con un **dato cuantitativo verificable** (minutos/caso, horas/cierre, % de retrabajo) y su **fuente**, nunca con una opinión subjetiva.

### 5.2 Contrato de Datos Tentativo desde el Día 1 (`Pydantic`)

Convertir cada hallazgo del negocio en restricciones explícitas de tipo, rango y validación cruzada antes de diseñar prompts:
- Definir modelos **Pydantic** para la entidad de entrada/extracción (ej. enums para estados o convenios, rangos numéricos `ge/le`, expresiones regulares para identificadores, flags de firmas/aprobaciones y validadores cruzados de coherencia).
- Definir el contrato de chunks para RAG (contenido textual + metadatos planos filtrables para evitar alucinaciones fuera de período, sector o normativa).

### 5.3 Historias de Usuario Verificables + Definition of Done (DoD) de IA

- Redactar al menos **2 historias** (`"Como [rol], quiero [acción], para [beneficio]"`) cubriendo explícitamente los roles RBAC diferenciados.
- Exigir **3 criterios de aceptación binarios (Sí / No)** por historia, complementados con metas cuantitativas de IA en producción:
  - **Precisión / Accuracy:** umbral mínimo de extracción o clasificación correcta sobre set de evaluación.
  - **Latencia:** tiempo máximo aceptable de procesamiento por caso o lote.
  - **Costo por inferencia:** techo de costo operativo por unidad procesada.
  - **Gobernanza:** prohibición de envío de PII sin anonimizar y obligatoriedad de revisión HITL antes de confirmar escritura.

### 5.4 Sistema Dual de KPIs (Negocio <-> Técnico)

| Tipo | Qué mide | Campos obligatorios | Coherencia |
| --- | --- | --- | --- |
| **KPI de negocio** | Impacto operativo o económico (tiempo de ciclo, horas ahorradas, errores de liquidación/carga). | Unidad, Valor actual (*Baseline*), Meta (*Target*), Método de medición. | Debe derivarse directamente de la mejora técnica del asistente. |
| **KPI técnico** | Desempeño del sistema (precisión de extracción, exactitud contra regla normativa, latencia, tasa de derivación correcta). | Unidad, Valor actual / referencia, Meta (*Target*), Método y set de prueba. | Garantiza que el sistema sea confiable antes de escalar. |

### 5.5 Matriz de Valor vs. Viabilidad y Negociación 80/20

Evaluar siempre **3 alternativas** (ej. reemplazo completo de hábito/app vs. asistente IA integrado al soporte actual vs. automatización rígida sin IA) clasificándolas en:
- **Quick Wins (Alto Valor, Alta Viabilidad):** prioridad absoluta para el MVP de 4–10 semanas.
- **Proyectos Estratégicos (Alto Valor, Baja Viabilidad):** diferir a fases posteriores (ej. cambios culturales profundos o integraciones legacy complejas).
- **Tareas de Relleno:** descartar.

*Regla de negociación 80/20:* frente a pedidos de "100% de automatización perfecta", proponer un MVP que resuelva automáticamente el 80% de los casos estándar con cálculo determinístico y derive explícitamente el 20% ambiguo o con datos incompletos a revisión humana (HITL).

### 5.6 Alcance Acotado, 3 Riesgos y Decisiones de Diseño

Fijar una tabla explícita de **Incluido (In-Scope)** vs. **Fuera de alcance (Out-of-Scope)**, documentar **3 riesgos** (técnico, datos/calidad y adopción/compliance) con su plan de mitigación y justificar por escrito por qué la alternativa elegida maximiza valor y viabilidad en el plazo comprometido.

---

## 6. Fase 4 — Empaquetado en Propuesta Piloto de Bajo Riesgo

Al convertir el relevamiento en una propuesta comercial o interna para un cliente, estructurar la ejecución en 4 pasos secuenciales:

| Paso del piloto | Qué se ejecuta | Entregable al cliente |
| --- | --- | --- |
| **1. Relevamiento AS-IS** | Entrevista de 30 min + muestras anonimizadas + documento normativo + planilla/API destino. | Ficha de diseño, mapa <=8 pasos, contrato Pydantic tentativo y *baseline* acordado. |
| **2. Sandbox Aislado** | Despliegue en Docker (sistema/ERP de prueba + base vectorial) con datos 100% ficticios. | Entorno portable desacoplado de producción, cero riesgo operativo. |
| **3. MVP Funcional Medido** | Flujo end-to-end: ingesta + RAG normativo + cálculo determinístico + HITL + RBAC + logs. | Prototipo operando sobre casos de prueba y métricas registradas contra *baseline*. |
| **4. Demo con ROI y Decisión** | Demostración en vivo comparando tiempos y errores actuales vs. sistema propuesto. | Decisión informada para pasar a *staging*/producción o empaquetar como activo comercial. |

---

## 7. Checklist Anti-Errores Comunes del FDE

| Error frecuente | Consecuencia | Regla de mitigación en este framework |
| --- | --- | --- |
| **Ignorar restricciones de datos / Compliance al inicio** | Bloqueo tardío por PII, secretos o validez legal de firmas. | Validar anonimización, roles y requisitos de firma en la primera reunión (Fase 0 y Bloque 4). |
| **Aceptar requerimientos vagos ("que sea inteligente")** | Imposible de probar o aceptar en producción. | Exigir criterios binarios (Sí/No), contratos Pydantic y KPIs con unidad y método. |
| **Omitir análisis de *Edge Cases*** | El piloto funciona en el caso feliz y falla ante tachaduras o faltantes. | Preguntar siempre por los casos fallidos históricos y exigir al menos 1 muestra difícil. |
| **Automatizar un proceso caótico sin reglas claras** | La IA escala errores a alta velocidad. | Confirmar documento normativo fuente (RAG) y separar interpretación IA de cálculo determinístico. |
| **Forzar cambio de hábito donde hay barrera cultural** | Rechazo del usuario final (ej. imponer app donde rige firma en papel). | Adaptar la IA al soporte existente (foto/PDF de formulario) cuando el cambio de hábito no sea viable en 10 semanas. |
