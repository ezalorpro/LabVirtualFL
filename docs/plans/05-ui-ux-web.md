# 05 · Diseño de UI/UX web

- **Estado:** aprobado en Fase 0 (M0); flujo de la Fase 2, cobertura funcional de la Fase 3 con editor difuso multivariable, bloques híbridos, superficies, comparación y pruebas Playwright/axe implementados; **Fase 4 · Mejora final de UI/UX cerrada** (2026-12-17) con enfoque incremental y pendiente declarado de validación con usuarios/lector de pantalla (ver [docs/fase2-primera-entrega.md](../fase2-primera-entrega.md), [docs/fase3-analisis-clasico.md](../fase3-analisis-clasico.md), [docs/fase3-pruebas-ui.md](../fase3-pruebas-ui.md), [docs/fase4-mejora-ui-ux.md](../fase4-mejora-ui-ux.md) y [inventario de pendientes](../inventario-pendientes.md))
- **Fecha:** 2026-12-15
- **Documentos relacionados:** [00-plan-maestro](./00-plan-maestro.md), [03-arquitectura](./03-arquitectura-backend.md)

## Alcance

Define el producto desde el punto de vista del usuario: qué tareas debe completar, cómo se organizan las pantallas y qué criterios de usabilidad y accesibilidad deben cumplirse. Es un rediseño, no una traducción de la interfaz Qt5 a web ni una colección de formularios que replican los widgets originales.

## Objetivos

- Permitir que una persona comprenda, construya, pruebe y simule un controlador difuso sin conocer la estructura interna de la aplicación.
- Hacer visible qué está haciendo el sistema y por qué, especialmente al probar reglas y ejecutar simulaciones.
- Reducir errores de entrada y hacer que los errores sean recuperables.
- Cumplir un nivel de accesibilidad WCAG 2.2 AA en los flujos principales.
- Evitar la sobrecarga de pestañas anidadas y diálogos modales del legado.
- Servir como base para la aplicación completa: análisis clásico, sintonización, Mamdani, TSK, simulación, comparación y colaboración futura.

## Principios de experiencia

1. **El proyecto es el espacio de trabajo.** Las entidades se entienden por su relación con un proyecto, no por archivos sueltos.
2. **Primero el flujo, después las herramientas.** El usuario no debería adivinar si empieza por la planta, el controlador o la simulación.
3. **Lo numérico se edita como datos, no como código.** Los coeficientes, límites y parámetros tienen campos estructurados con unidad y validación; el texto tipo JSON no es la forma principal de entrada.
4. **La explicación es parte del producto.** Los resultados no son solo curvas: se muestra la configuración usada, los estados de ejecución y la traza de inferencia cuando se solicita.
5. **El error guía la corrección.** Se indica qué campo o regla falla, por qué y cómo resolverlo; no se muestran diálogos genéricos con códigos.
6. **El sistema no finge.** Si una función no está soportada o un resultado no es confiable, se dice de forma visible.
7. **Accesible por diseño.** Teclado, lectores de pantalla, contraste y alternativas textuales a las gráficas son requisitos, no mejoras posteriores.
8. **Sin copia de Qt.** No se reproducen ventanas maximizadas, pestañas anidadas, tablas de widgets sin contexto ni mensajes modales como mecanismo principal.

## Personas y tareas

Son supuestos a validar con el usuario, no investigaciones ya realizadas.

| Perfil | Necesidad principal | Escenario típico |
|---|---|---|
| Estudiante de control | Entender cómo las reglas y funciones de membresía producen una acción de control | Construye un PD difuso, prueba entradas, simula una planta sencilla y observa el efecto |
| Docente | Preparar demostraciones reproducibles y comparar configuraciones | Crea un ejemplo, guarda el proyecto, comparte los resultados en clase |
| Ingeniero o investigador | Probar y documentar diseños con mayor rigor | Define un sistema, ajusta reglas, simula, exporta datos y vuelve a ejecutar |

En la versión 1.0 en modo local no hay cuentas ni compartición. "Compartir" puede significar exportar o mostrar el proyecto en la misma instalación; la colaboración formal queda para una fase posterior.

## Arquitectura de información

```text
Inicio / Proyectos
├── Nuevo proyecto
├── Proyecto
│   ├── Resumen
│   ├── Plantas
│   │   ├── Lista
│   │   └── Planta
│   ├── Controladores
│   │   ├── Lista
│   │   └── Controlador
│   │       ├── Estructura
│   │       ├── Sistema difuso (Mamdani o TSK)
│   │       │   ├── Variables y términos
│   │       │   ├── Reglas
│   │       │   └── Probar inferencia
│   │       └── Composición
│   ├── Herramientas clásicas
│   │   ├── Análisis
│   │   └── Sintonización PID
│   ├── Simulaciones
│   │   ├── Nueva simulación
│   │   └── Ejecución / resultados
│   ├── Comparación
│   └── Ajustes del proyecto
└── Ayuda y ejemplos
```

La navegación global tiene como máximo cuatro destinos primarios: **Proyectos**, **Proyecto actual**, **Ejecuciones** y **Ayuda**. Las herramientas clásicas forman parte del proyecto y no compiten con el flujo difuso. La consola Jupyter y los prototipos de `Main Console` están excluidos del producto; no tienen entrada ni vista.

### Reglas de navegación

- La ruta y el contexto actual son visibles (migas de pan o encabezado de proyecto).
- Cambiar de sección no pierde cambios sin guardar; se avisa antes de salir.
- Las acciones de lectura y simulación se pueden retomar desde el historial del proyecto.
- No se usan pestañas anidadas más de dos niveles; en el editor difuso se prefieren secciones con anclas o pestañas de primer nivel.
- La URL es compartible dentro de una instalación (por ejemplo, enlace a una ejecución concreta), aunque no haya autenticación en el modo local.

## Flujos principales

### Flujo 1 · Crear un proyecto y definir la planta

1. La persona llega a Proyectos y elige **Nuevo proyecto**, o parte de un ejemplo.
2. Completa nombre y descripción; el proyecto queda creado.
3. Añade una planta: selecciona dominio temporal y representación disponible.
4. Introduce coeficientes en campos separados o en una tabla de coeficientes; los ve validados y resumidos.
5. Guarda y vuelve al resumen, donde ve las piezas del proyecto.

Criterios de éxito: puede crear una planta válida sin escribir JSON y sin recibir un diálogo modal genérico.

### Flujo 2 · Diseñar un sistema difuso Mamdani o TSK

1. Crea un sistema difuso en el proyecto, desde cero, desde una plantilla o desde un ejemplo importado.
2. Elige el tipo de inferencia: **Mamdani** o **TSK**. La elección condiciona las salidas y los consecuentes.
3. Define entradas y salidas, sus universos, dominios y unidades.
4. Añade términos y ajusta funciones de membresía de las entradas; en Mamdani, también de las salidas. En TSK, las salidas son numéricas y no tienen términos.
5. Crea reglas:
   - Mamdani: "SI error es negativo … ENTONCES señal de control es baja", con peso.
   - TSK: "SI error es negativo … ENTONCES señal de control = c₀ + c₁·error + …", con coeficientes y peso.
6. El sistema valida referencias, rangos y reglas incompletas.
7. Guarda el sistema.

Criterios de éxito: una regla de cualquier tipo se puede crear y corregir con teclado; no hace falta arrastrar puntos para definir una función ni escribir fórmulas libres.

### Flujo 3 · Probar la inferencia

1. Abre **Probar inferencia** con los valores de entrada.
2. Ve el grado de pertenencia de cada término, las reglas activadas y su grado de disparo.
3. En Mamdani ve la contribución de cada consecuente y el conjunto agregado antes de defuzzificar; en TSK ve el valor de cada consecuente y el promedio ponderado.
4. Si no se activa ninguna regla o la suma de pesos TSK es cero, ve una explicación clara y no un valor cero sin contexto.
5. Puede cambiar un valor y volver a evaluar sin recargar la página.

Criterios de éxito: el usuario puede explicar por qué la salida cambió entre dos entradas.

### Flujo 4 · Configurar y ejecutar una simulación

1. Selecciona planta, controlador, referencia, horizonte y, si corresponde, paso y solucionador.
2. Revisa un resumen de la configuración efectiva y de las limitaciones aplicables.
3. Inicia la simulación.
4. La ejecución pasa a una cola; la persona puede salir de la vista sin perderla.
5. En la vista de ejecución ve estado, progreso, avisos y, al terminar, las gráficas y datos.
6. Puede cancelar mientras está en curso y descargar CSV/JSON al finalizar.

Criterios de éxito: la interfaz nunca se bloquea; el usuario sabe si la simulación está en cola, ejecutándose, terminó o falló.

### Flujo 5 · Revisar y comparar resultados

El usuario revisa una ejecución y su configuración, y puede comparar dos o más ejecuciones de un proyecto. La comparación lado a lado y la superposición de curvas forman parte de la versión 1.0; no se postergan como una función opcional.

### Flujo 6 · Analizar y sintonizar un sistema clásico

1. Elige una planta del proyecto o crea una específica.
2. Ejecuta el análisis requerido: escalón, impulso, Bode, Nyquist, lugar de las raíces o Nichols.
3. Para sintonización, elige ajuste manual, Ziegler-Nichols, Cohen-Coon o CSV.
4. Revisa parámetros, respuesta y avisos; guarda el resultado si quiere conservarlo.

## Pantallas y componentes

### 1. Inicio / lista de proyectos

- Lista con nombre, descripción, última actividad y estado.
- Búsqueda simple si el número de proyectos lo justifica.
- Estado vacío con explicación y acción principal.
- Acción **Nuevo proyecto** siempre visible.
- No se muestran métricas decorativas sin utilidad.

### 2. Resumen del proyecto

- Plantas, controladores y simulaciones recientes en tarjetas o listas.
- Siguiente acción sugerida según lo que falte (definir planta, crear controlador, ejecutar simulación).
- Estado de trabajos en curso.
- Guía breve de cómo funciona el flujo, ocultable.

### 3. Planta

- Formulario en secciones: identidad, dominio temporal, representación, parámetros y retardo.
- Coeficientes como filas editables con orden y signo claros; alternativa de pegar una lista solo si se valida.
- Resumen de la forma de la función de transferencia si es posible.
- Retardo continuo, dominios temporal y métodos de discretización disponibles en la versión 1.0; si una combinación no estuviera soportada, se explica antes de guardar.
- Validación en línea antes de guardar y también en servidor.

### 4. Editor de controlador

- **Estructura:** tipo de controlador y bloques. La versión 1.0 incluye el catálogo de esquemas del legado, presentado como composiciones legibles.
- **Composición:** parámetros del bloque clásico (por ejemplo, Kp, Ki, Kd) y referencia al bloque difuso.
- **Resumen:** qué entradas del controlador existen y qué salida produce.
- Se evita un editor libre de nodos y conexiones en la versión 1.0; se describe la composición y se puede visualizar en un diagrama estático.

### 5. Editor de sistema difuso

La vista se organiza en un encabezado persistente con nombre, estado de validez y acciones **Guardar**, **Probar inferencia** y **Simular**. Debajo, secciones:

- **Tipo:** Mamdani o TSK, con explicación de las diferencias; no se cambia de tipo sin conversión explícita.
- **Variables:** lista de entradas y salidas; añadir, ordenar y editar.
- **Términos:** por variable de entrada y, en Mamdani, por variable de salida, con gráfica, tabla de parámetros y tipo de función. En TSK, las salidas no muestran términos ni defuzzificación.
- **Reglas:** lista de reglas legibles y editor de una regla.
- **Resumen de inferencia:** operadores, resolución y política de entrada fuera de rango.

#### Variables y términos

- Formulario incompleto permitido mientras se edita, pero el estado de validez es visible.
- En TSK, las salidas muestran su dominio y unidad, no una biblioteca de términos ni un método de defuzzificación.
- Cada término muestra nombre, tipo, parámetros y una muestra de la curva.
- La gráfica de funciones de membresía se puede explorar con teclado y tiene una tabla equivalente.
- Cambiar el tipo de función advierte que la transformación de parámetros puede no ser exacta; no se hace de forma silenciosa.
- Los colores no son el único indicador de una etiqueta; se usan nombre, patrón o etiqueta directa.
- Edición de parámetros mediante campos numéricos; el arrastre puede existir como mejora, nunca como único mecanismo.

#### Reglas

- Formato principal: una fila por regla con frase estructurada, conector, antecedentes, consecuentes, peso y estado habilitado.
- Editor de regla con selectores de variable/término y casilla de negación; no se escribe sintaxis libre.
- En TSK, el editor de consecuente muestra el valor constante y un coeficiente por variable de entrada, con controles numéricos. No es un campo de fórmula libre.
- El editor de una regla TSK deja claro que no se aplica defuzzificación y que la salida es un promedio ponderado.
- Advertencia si una regla no puede dispararse por falta de términos o referencias.
- Una regla con múltiples consecuentes muestra cada peso por separado; en TSK, cada salida tiene su propia función constante o lineal.
- Posibilidad de duplicar una regla para crear variantes sin reescribir todo.
- La matriz de reglas (entradas contra salidas) puede ofrecerse como vista auxiliar cuando haya una o dos entradas; no es el único editor ni la estructura de datos.

#### Prueba de inferencia

- Entradas numéricas con unidad y rango visibles.
- Paneles de: pertenencia, reglas activadas con su grado y, según el tipo, salida agregada y valor nítido (Mamdani) o valores de consecuentes y promedio ponderado (TSK).
- Explicación cuando no hay reglas activas o la salida no está definida.
- El resultado se actualiza tras una acción explícita o con una pequeña demora controlada; no se dispara una petición por cada pulsación sin límite.
- La traza no se muestra por defecto en simulaciones largas; es una herramienta de inspección.

### 6. Nueva simulación

- Formulario en secciones: planta y controlador, referencia y horizonte, dominio temporal y solucionador, bloques opcionales.
- Las opciones no soportadas se explican y se deshabilitan; no se ofrecen y luego fallan.
- Resumen de la configuración efectiva antes de ejecutar.
- Validación de que planta y controlador son compatibles.
- La acción **Ejecutar** envía el trabajo y navega a la vista de la ejecución.

### 7. Vista de ejecución y resultados

- Cabecera: nombre, estado, fecha, versión de motor y acciones (cancelar, exportar, volver).
- Estados: en cola, ejecutando, completada, fallida, cancelada; el estado nunca depende solo del color.
- Progreso cuando sea fiable; si no, un mensaje de fase en lugar de un porcentaje inventado.
- Errores con causa, configuración relevante y acción sugerida.
- Resultados: gráfica de señales con ejes, unidades, leyenda y acceso a los datos subyacentes.
- Resultados explicables: tipo de inferencia, operadores, resolución Mamdani y versión de motores.
- Debajo o en panel accesible, tabla de datos (al menos resumen y primeras/últimas muestras) y descarga.
- La configuración usada es consultable aunque la planta o el controlador se hayan editado después.

### 8. Herramientas clásicas

- **Análisis:** selección de planta, dominio temporal, tipo de análisis y opciones de retardo/discretización; resultados en gráfica y tabla.
- **Sintonización PID:** ajuste manual, Ziegler-Nichols, Cohen-Coon y flujo de importación CSV; parámetros calculados, respuesta y advertencias.
- Los resultados del análisis y la sintonización pueden guardarse como ejecuciones o exportarse.

### 9. Comparación de ejecuciones

- Selección de dos o más ejecuciones del proyecto.
- Superposición de señales con colores, patrones y leyendas diferenciadas.
- Tabla de configuración y métricas comparadas, incluidas versiones y tipo de controlador.
- Exportación del conjunto comparado y de las gráficas.

### 10. Ayuda y ejemplos

- Glosario de términos en español.
- Ejemplo guiado de un controlador PD difuso Mamdani y de un controlador TSK equivalente.
- Explicación de operadores, métodos de defuzzificación y promedio ponderado TSK.
- Catálogo de ejemplos del legado revisados y explicados.
- Limitaciones declaradas de la versión 1.0 y de las extensiones.
- No sustituye documentación de referencia; debe enlazarla.

## Criterios de usabilidad

- Una persona nueva puede completar el flujo de ejemplo sin leer código ni documentación externa.
- Las etiquetas y mensajes usan el vocabulario del dominio, con unidades y contexto.
- Los campos no usan el valor por defecto como sustituto del consentimiento: si el usuario no eligió un operador, se muestra cuál se aplica y se puede cambiar.
- Las acciones destructivas o irreversibles piden confirmación y explican el efecto; las reversibles no llenan la interfaz de modales.
- Los formularios distinguen errores de campo, errores de dominio y fallos del sistema.
- No se pierde trabajo por navegar; hay estado de cambios sin guardar y aviso de salida.
- Las gráficas no son la única representación de los datos.
- La interfaz muestra claramente cuándo un resultado es histórico y cuándo la definición subyacente cambió.

## Accesibilidad

El objetivo de la versión 1.0 es **WCAG 2.2 nivel AA** en los flujos principales. Como mínimo:

- Toda la funcionalidad es operable por teclado; no hay trampas de foco.
- El foco es visible y el orden de tabulación sigue una secuencia lógica.
- Los controles tienen etiquetas programáticas; los errores se asocian a sus campos y se anuncian.
- Contraste suficiente para texto, controles, foco y estados.
- El color no es el único medio para distinguir series, estados o etiquetas. Se usan texto, patrones, marcadores o tablas.
- Las gráficas tienen resumen textual, leyenda accesible y una tabla de datos equivalente o exportable.
- Se respeta la preferencia de movimiento reducido; no hay animaciones imprescindibles.
- La aplicación funciona con zoom del 200 % sin pérdida de contenido esencial.
- Los mensajes de estado y los resultados asíncronos se anuncian de forma adecuada.
- No se exige tiempo límite para completar un formulario.
- Los controles tienen un tamaño objetivo adecuado y no dependen de gestos complejos.
- Los textos alternativos y nombres accesibles se revisan para las gráficas de funciones de membresía.

### Estrategia de verificación

- Revisión semántica y de teclado en cada vista.
- Pruebas automatizadas con axe o equivalente en integración.
- Pruebas manuales con lector de pantalla en los flujos principales.
- Prueba manual con zoom y contraste.
- Revisión con al menos una persona que use tecnología de asistencia, si es posible en el equipo.

## Responsive y dispositivos

- **Prioridad de la versión 1.0:** escritorio con ventana amplia, porque el editor de reglas y las gráficas requieren espacio.
- **Tableta:** consulta de proyectos, estado de ejecuciones y resultados; edición básica si la disposición lo permite.
- **Móvil:** consulta de estado y resultados; no se promete edición completa en la versión 1.0.
- La disposición no depende de un ancho fijo ni de arrastrar ventanas; se adapta con consultas de contenedor o recursos equivalentes.
- No se usa desplazamiento horizontal global para ocultar tablas mal diseñadas; se ofrecen vistas o desplazamiento local accesible.

## Decisiones de interfaz aprobadas, alternativas y contrapartidas

### Alternativas

| Decisión | Alternativas | Decisión aprobada | Contrapartida |
|---|---|---|---|
| Modelo de renderizado | SPA React/TS; aplicación con plantillas y HTMX; marco integral | **SPA React + TypeScript + Vite** | Mejor para edición interactiva y estado local; requiere cuidar accesibilidad y rendimiento del paquete de la interfaz |
| Sistema de componentes | Biblioteca accesible; componentes propios; kit visual sin accesibilidad | Biblioteca con primitivas accesibles y capa de estilo propia | Menos trabajo de accesibilidad; hay que evitar que el estilo imponga comportamientos incorrectos |
| Gráficas | Plotly; uPlot; D3; SVG propio para funciones | Evaluar Plotly/uPlot para series y D3/SVG para el editor de membresía | Plotly es rico pero pesado; uPlot es rápido pero de interacción más básica |
| Estado del cliente | Store global; estado por vista + caché de servidor | Estado de servidor con caché y estado local de edición | Menos sincronización manual; hay que definir claramente qué es caché y qué es borrador |
| Formularios y validación | Validación solo servidor; validación cliente duplicada | Esquema de cliente para UX + validación autoritativa en servidor | Esquema duplicado en parte, pero mejor experiencia y necesaria la autoridad |

Las librerías concretas se decidirán al iniciar la implementación, no en esta fase. Cualquiera que se elija debe demostrar accesibilidad, soporte de teclado y coherencia con los criterios anteriores.

### Reglas de implementación de UI

- La UI no replica fórmulas de inferencia ni resolverá conflictos de dominio por su cuenta.
- Los tipos del contrato se generan desde la API para reducir divergencias.
- Las validaciones de cliente son de conveniencia; los errores de servidor se muestran con suficiente contexto.
- Las acciones de guardado y ejecución no duplican envíos al hacer doble clic.
- No se guarda estado crítico solo en memoria del navegador.

## Pruebas de usabilidad

Antes de cerrar la versión 1.0 se propone:

- Probar el flujo completo con entre 3 y 5 personas del perfil objetivo, si es posible.
- Pedir que creen una planta, un controlador difuso, prueben una entrada y ejecuten una simulación.
- Registrar puntos de bloqueo, errores de terminología y tiempo aproximado por tarea.
- Revisar los resultados y corregir al menos los bloqueos críticos.
- No usar datos personales reales en las sesiones.

## Hitos y fases

1. **Mapa de flujos y wireframes de baja fidelidad** para proyecto, diseño Mamdani/TSK, prueba, simulación, análisis clásico y comparación.
2. **Prototipo de interacción** de reglas, consecuentes TSK y funciones de membresía con teclado.
3. **Primera interfaz operativa:** vistas conectadas a la API para el flujo principal; estados vacíos, de error y de carga.
4. **Cobertura de pantallas:** análisis clásico, sintonización, esquemas, FIS/JSON, comparación y superficies.
5. **Accesibilidad y responsive:** revisión WCAG, pruebas de teclado y lector de pantalla.
6. **Validación con usuarios:** sesiones moderadas y ajustes antes de cerrar la versión 1.0.
7. **Mejora final de UI/UX (Fase 4):** bloque dedicado, después de la cobertura funcional y antes de la versión 1.0, para agrupar la experiencia para usuarios, unificar el sistema visual y cerrar la revisión de accesibilidad y usabilidad.

## Fase 4 · Mejora final de UI/UX

- **Momento:** después de cerrar la cobertura funcional de la Fase 3 y antes del endurecimiento de la versión 1.0.
- **Alcance:** arquitectura de información, agrupación de áreas y navegación por tareas; sistema visual coherente (jerarquía, tipografía, espaciado, color, componentes); estados vacíos, de carga, de error y de trabajo; formularios, tablas y gráficas; ayuda y textos; accesibilidad WCAG 2.2 AA; pruebas de teclado, lector de pantalla, axe/Lighthouse y revisión heurística o sesiones moderadas con usuarios.
- **No incluye:** capacidades funcionales nuevas, cambios de dominio, nuevos motores ni cálculo en cliente. La UI sigue consumiendo la API y no reimplementa fórmulas.
- **Estado de implementación (2026-12-17):** cerrada con mejora incremental; el detalle de cambios, heurística, verificación y pendientes está en [docs/fase4-mejora-ui-ux.md](../fase4-mejora-ui-ux.md).
- **Criterios de salida:**
  1. mapa de pantallas y agrupación revisado contra los flujos principales de usuario;
  2. todas las pantallas principales usan un sistema visual consistente y un lenguaje de estados común;
  3. flujos principales completables solo con teclado y con foco visible;
  4. gráficas con alternativa textual/tabular y estados que no dependen solo del color;
  5. pruebas automatizadas de accesibilidad y build sin regresiones;
  6. revisión heurística documentada y, si es posible, validación con usuarios;
  7. funcionalidades existentes sin regresiones y sin nuevas funciones fuera de alcance.

## Tareas accionables

- Validar personas y escenarios con el usuario del proyecto.
- Acordar el mapa de navegación y los nombres en español.
- Diseñar wireframes de los cinco flujos principales.
- Definir el lenguaje de estados y errores de interfaz.
- Prototipar el editor de reglas y el editor de funciones de membresía para teclado.
- Prototipar el editor de consecuentes TSK de orden 0 y 1 y su probador de inferencia.
- Especificar las alternativas textuales de las gráficas.
- Definir la política de guardado y de cambios sin guardar.
- Diseñar las vistas de ejecución en cola, ejecutando, fallo y éxito.
- Diseñar las vistas de análisis clásico, sintonización y comparación.
- Elegir librería de componentes y de gráficas con prueba de accesibilidad.
- Preparar una lista de verificación WCAG 2.2 AA por flujo.
- Realizar pruebas de usabilidad en cada hito de entrega.

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| La edición de reglas o de consecuentes TSK se vuelve un editor de programación | Formularios estructurados; sin sintaxis libre; validación guiada |
| El editor de funciones depende del ratón | Campos numéricos y tabla; arrastre opcional; pruebas de teclado |
| Las gráficas ocultan información a usuarios con discapacidad | Tablas equivalentes, resúmenes textuales y contraste |
| Se replica la estructura de pestañas de Qt | Revisión de arquitectura de información y pruebas de tareas |
| La UI promete funciones no implementadas | Estados deshabilitados con explicación y alcance visible |
| El cliente y el servidor validan de forma distinta | Tipos generados, validación del servidor autoritativa y pruebas de contrato |
| Guardar o simular duplica acciones | Estados de envío, idempotencia local y mensajes claros |
| El diseño se vuelve una colección de tarjetas sin foco | Priorizar tareas, jerarquía y una acción principal por vista |

## Criterios de verificación y aceptación

- Existentes wireframes o prototipos de los flujos 1 a 4.
- Una tarea de ejemplo se puede completar de principio a fin sin usar el ratón como único dispositivo.
- Los errores de validación aparecen junto al campo o regla afectada y no en un diálogo genérico.
- Las gráficas principales tienen alternativa textual/tabular y no dependen del color.
- Hay pruebas automatizadas de accesibilidad en las vistas principales.
- La UI distingue estados de trabajo y no bloquea la navegación durante una simulación.
- El estado de cambios sin guardar está definido y probado.
- La interfaz no reutiliza ni imita literalmente la disposición de la ventana Qt.
- La interfaz permite crear, probar y simular un sistema TSK sin mostrar términos de salida ni controles de defuzzificación.
- Las herramientas de análisis clásico y sintonización están accesibles desde el proyecto y no compiten con el editor difuso.
- Se ha probado el flujo con usuarios o, si no fue posible, se documenta la limitación y se compensa con revisión heurística.
- Las limitaciones conocidas del producto son visibles y no se presentan como errores del usuario.

## Preguntas abiertas no bloqueantes

1. ¿El público principal es estudiante, docente, investigador o una mezcla? ¿Qué nivel de conocimiento previo se asume?
2. ¿Se necesita edición completa en tableta o solo consulta?
3. ¿Se requiere idioma inglés además de español?
4. ¿Se desea un tema oscuro desde la versión 1.0 u otra preferencia visual?
5. ¿Qué métricas y visualizaciones de comparación son prioritarias dentro de la versión 1.0?
6. ¿Se alojará en una red institucional o en una máquina personal?
7. ¿Hay requisitos de marca, instituciones o accesibilidad adicionales?
