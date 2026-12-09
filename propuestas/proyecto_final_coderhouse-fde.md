# Proyecto final: IA Agéntica Integrada a Odoo

**Jemer (*Odoo Silver Partner* — Corporate Solutions & AI Readiness) | Córdoba, Argentina**
---

## 1. Objetivo y Alcance

Construir un **piloto práctico de IA agéntica conectada a Odoo** que genere valor medible sin riesgo operativo ni exposición de datos reales. Todo el desarrollo corre sobre una **instancia aislada de Odoo + PostgreSQL en Docker con datos 100% ficticios**, habilitando dos caminos complementarios:

- **Optimización interna (Track 1):** automatizar tareas administrativas/operativas repetitivas del área Odoo.
- **Acelerador comercial (Track 2):** dejar un entorno **"Odoo Demo + IA"** portable y listo para mostrar a clientes en instancias de *ERP Discovery* y *AI Readiness*.

---

## 2. El Rol del Forward Deployed Engineer (FDE)

Un **Forward Deployed Engineer (FDE)** une ingeniería de software, análisis funcional y arquitectura de IA para desplegar soluciones funcionando dentro de la operación real, midiendo impacto de negocio desde el día uno.

| Dimensión | Desarrollador Tradicional | Consultor Técnico | Arquitecto de Soluciones | Forward Deployed Engineer (FDE) |
| :--- | :--- | :--- | :--- | :--- |
| **Con quién trabaja** | PM de su equipo | Directivos del cliente | Equipos de infraestructura/IT | Negocio y equipo técnico en la operación |
| **Qué entrega** | Features genéricas | Diagnósticos y roadmaps | Diseño de alto nivel | **Sistema operativo end-to-end integrado al ERP** |
| **Responsabilidad** | Que el código funcione | La recomendación | Que el diseño escale | **El resultado operativo medible y seguro** |

**Reglas de ingeniería del piloto:**
- **Baseline + KPIs:** se mide tiempo/error actual antes de construir para demostrar retorno objetivo.
- **Human-in-the-Loop (HITL):** la IA prepara y propone, pero ninguna acción crítica en Odoo se confirma sin aprobación humana.
- **Permisos por rol (RBAC):** separación estricta de visibilidad entre perfiles operativos, comerciales y administrativos.
- **Cálculos determinísticos + observabilidad:** RAG y LLM interpretan/clasifican; Python + *Pydantic* ejecutan cálculos exactos y trazan cada paso.

```mermaid
flowchart LR
  U["Usuario según Rol (RBAC)"] --> A["Agente IA (LangGraph + Pydantic)"]
  A --> R["Documentación y Políticas (RAG)"]
  A --> H{"Aprobación Humana (HITL)"}
  H -->|"Aprobado"| O["Odoo en Docker (API / MCP · Datos Ficticios)"]
  H -->|"Corrige / Rechaza"| U
  A -.-> M["Observabilidad y Métricas"]
```

---

## 3. Track 1 — Optimización Administrativa y Operativa Interna (Odoo)

| Proceso / Módulos | Qué resuelve la IA + Acción en Odoo (con HITL) | Roles (RBAC) | KPI Principal |
| :--- | :--- | :--- | :--- |
| **1. Soporte y Mesa de Ayuda**<br>*(Helpdesk / Project / Timesheets)* | Lee el ticket, consulta manuales y contrato/SLA (RAG), diagnostica si está cubierto o es facturable y propone la tarea/horas en Odoo para aprobación. | Consultor Jr vs. Líder de Soporte | Minutos de triaje por ticket y detección de horas fuera de abono |
| **2. Preventa y Presupuestos**<br>*(CRM / Sales)* | Contrasta requerimientos del prospecto contra módulos estándar y matriz de estimación; genera borrador de cotización (estándar vs. custom) en Odoo Sales. | Preventa Técnica vs. Dirección Comercial | Días/horas entre *Discovery* y envío de propuesta |
| **3. Partes de Horas y Pre-Facturación**<br>*(Timesheets / Invoicing)* | Audita horas cargadas contra bolsas/contratos, detecta inconsistencias y arma el borrador de pre-factura en Odoo pendiente de visto bueno. | PM vs. Administración | Tiempo de cierre mensual y errores de facturación |
| **4. Facturas de Proveedores y Gastos**<br>*(Purchase / Accounting / Expenses)* | Extrae datos del comprobante, valida contra política de compras y Orden de Compra abierta; crea el borrador contable con alertas de desvío. | Solicitante vs. Administración / Contabilidad | Tiempo de carga por comprobante y tasa de error |

---

## 4. Track 2 — Acelerador "Odoo Demo + IA" (Activo Comercial para Clientes)

Entorno demo portable en Docker (datos ficticios) diseñado para mostrar en vivo cómo la IA opera sobre Odoo en verticales clave de Jemer (*Retail, E-commerce, CPG, Industria/Agro, Oil & Gas, Healthcare, Real Estate*):

- **Cotizador Comercial Asistido (*Sales + Inventory*):** consulta stock en vivo, listas de precios y políticas de descuento (RAG), y genera el borrador de presupuesto en Odoo para aprobación del vendedor o supervisor comercial.
- **Reposición y Compras Inteligentes (*Purchase + Inventory*):** cruza stock mínimo, consumo reciente y condiciones de proveedores, proponiendo Órdenes de Compra en borrador para aprobación del Jefe de Compras.
- **Postventa, Reclamos y Devoluciones (*Sales + Invoicing + Documents*):** verifica estado del pedido/factura en Odoo contra políticas de garantía/devolución, redacta respuesta y propone Nota de Crédito o reposición con aprobación humana.

---

## 5. Piloto en 4 Pasos y Próximo Paso

1. **Selección y Relevamiento (AS-IS):** elegir 1 caso (Track 1 o Track 2) y hacer una entrevista breve (20–30 min) para mapear el proceso y fijar el *baseline*.
2. **Entorno Docker Aislado:** levantar Odoo + PostgreSQL con datos y documentos ficticios, sin tocar producción.
3. **MVP Funcional:** integrar RAG documental, API de Odoo, aprobación humana (HITL), 2 roles (RBAC) y métricas.
4. **Demo con Métricas:** validar resultados frente al *baseline* y definir escalamiento a *staging*/producción o uso comercial.

**Para avanzar, solo definimos:** (1) si priorizar **Track 1** o **Track 2**, (2) versión de Odoo de referencia (*Community* o *Enterprise*) y (3) referente para coordinar el relevamiento inicial.

---

**Álvaro Perez** — Estudiante avanzado de Ingeniería en Sistemas de Información (UTN FRC)
[LinkedIn](https://www.linkedin.com/in/alvaro-perez-912439268/) · [Portafolio](https://alvaro-portfolio-delta.vercel.app/) · perezalvaroraul26@gmail.com · (+54) 299 608 6076
