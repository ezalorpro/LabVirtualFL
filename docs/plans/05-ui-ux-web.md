# 05 · Diseño de UI/UX web

- **Estado:** propuesta para revisión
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
- Servir como base para un producto que pueda crecer a análisis clásico, más esquemas y colaboración.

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

En el MVP no hay cuentas ni compartición. "Compartir" puede significar exportar o mostrar el proyecto en la misma instalación; la colaboración formal queda para una fase posterior.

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
│   │       ├── Sistema difuso
│   │       │   ├── Variables y términos
│   │       │   ├── Reglas
│   │       │   └── Probar inferencia
│   │       └── Composición
│   ├── Simulaciones
│   │   ├── Nueva simulación
│   │   └── Ejecución / resultados
│   └── Ajustes del proyecto
└── Ayuda y ejemplos
```

La navegación global tiene como máximo cuatro destinos primarios: **Proyectos**, **Proyecto actual**, **Ejecuciones** y **Ayuda**. Las herramientas clásicas que se añadan en el futuro tendrán su propio espacio dentro del proyecto, no un nivel superior que compita con el flujo difuso.

### Reglas de navegación

- La ruta y el contexto actual son visibles (migas de pan o encabezado de proyecto).
- Cambiar de sección no pierde cambios sin guardar; se avisa antes de salir.
- Las acciones de lectura y simulación se pueden retomar desde el historial del proyecto.
- No se usan pestañas anidadas más de dos niveles; en el editor difuso se prefieren secciones con anclas o pestañas de primer nivel.
- La URL es compartible dentro de una instalación (por ejemplo, enlace a una ejecución concreta), aunque no haya autenticación en el MVP.

## Flujos principales

### Flujo 1 · Crear un proyecto y definir la planta

1. La persona llega a Proyectos y elige **Nuevo proyecto**, o parte de un ejemplo.
2. Completa nombre y descripción; el proyecto queda creado.
3. Añade una planta: selecciona dominio temporal y representación disponible.
4. Introduce coeficientes en campos separados o en una tabla de coeficientes; los ve validados y resumidos.
5. Guarda y vuelve al resumen, donde ve las piezas del proyecto.

Criterios de éxito: puede crear una planta válida sin escribir JSON y sin recibir un diálogo modal genérico.

### Flujo 2 · Diseñar un sistema difuso

1. Crea un controlador difuso en el proyecto, desde cero o desde una plantilla mínima.
2. Define entradas y salidas, sus universos y unidades.
3. Añade términos y ajusta funciones de membresía; ve la curva y sus valores numéricos.
4. Crea reglas en lenguaje natural estructurado ("SI error es negativo … ENTONCES …").
5. El sistema valida referencias, rangos y reglas incompletas.
6. Guarda el sistema.

Criterios de éxito: una regla se puede crear y corregir con teclado; no hace falta arrastrar puntos para definir una función.

### Flujo 3 · Probar la inferencia

1. Abre **Probar inferencia** con los valores de entrada.
2. Ve el grado de pertenencia de cada término, las reglas activadas, la contribución de cada consecuente y el valor nítido de salida.
3. Si no se activa ninguna regla, ve una explicación clara y no un valor cero sin contexto.
4. Puede cambiar un valor y volver a evaluar sin recargar la página.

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

En el MVP, el usuario revisa una ejecución y su configuración. La comparación lado a lado de dos ejecuciones y la superposición de curvas se planifican como una ampliación, porque son valiosas pero no imprescindibles para el primer corte.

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
- Advertencias claras para retardo continuo no soportado en el MVP.
- Validación en línea antes de guardar y también en servidor.

### 4. Editor de controlador

- **Estructura:** tipo de controlador y bloques. En el MVP, catálogo reducido claramente etiquetado.
- **Composición:** parámetros del bloque clásico (por ejemplo, Kp, Ki, Kd) y referencia al bloque difuso.
- **Resumen:** qué entradas del controlador existen y qué salida produce.
- Se evita un editor de nodos y conexiones en el MVP; se describe la composición y se podrá visualizar en un diagrama estático.

### 5. Editor de sistema difuso

La vista se organiza en un encabezado persistente con nombre, estado de validez y acciones **Guardar**, **Probar inferencia** y **Simular**. Debajo, secciones:

- **Variables:** lista de entradas y salidas; añadir, ordenar y editar.
- **Términos:** por variable, con gráfica, tabla de parámetros y tipo de función.
- **Reglas:** lista de reglas legibles y editor de una regla.
- **Resumen de inferencia:** operadores, resolución y política de entrada fuera de rango.

#### Variables y términos

- Formulario incompleto permitido mientras se edita, pero el estado de validez es visible.
- Cada término muestra nombre, tipo, parámetros y una muestra de la curva.
- La gráfica de funciones de membresía se puede explorar con teclado y tiene una tabla equivalente.
- Cambiar el tipo de función advierte que la transformación de parámetros puede no ser exacta; no se hace de forma silenciosa.
- Los colores no son el único indicador de una etiqueta; se usan nombre, patrón o etiqueta directa.
- Edición de parámetros mediante campos numéricos; el arrastre puede existir como mejora, nunca como único mecanismo.

#### Reglas

- Formato principal: una fila por regla con frase estructurada, conector, antecedentes, consecuentes, peso y estado habilitado.
- Editor de regla con selectores de variable/término y casilla de negación; no se escribe sintaxis libre en el MVP.
- Advertencia si una regla no puede dispararse por falta de términos o referencias.
- Una regla con múltiples consecuentes muestra cada peso por separado.
- Posibilidad de duplicar una regla para crear variantes sin reescribir todo.
- La matriz de reglas (entradas contra salidas) puede ofrecerse como vista auxiliar cuando haya una o dos entradas; no es el único editor ni la estructura de datos.

#### Prueba de inferencia

- Entradas numéricas con unidad y rango visibles.
- Paneles de: pertenencia, reglas activadas con su grado, salida agregada y valor nítido.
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
- Debajo o en panel accesible, tabla de datos (al menos resumen y primeras/últimas muestras) y descarga.
- La configuración usada es consultable aunque la planta o el controlador se hayan editado después.

### 8. Ayuda y ejemplos

- Glosario de términos en español.
- Ejemplo guiado de un controlador PD difuso y una planta sencilla.
- Explicación de operadores y métodos de defuzzificación.
- Advertencia sobre las limitaciones del MVP (por ejemplo, retardo continuo).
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

El objetivo del MVP es **WCAG 2.2 nivel AA** en los flujos principales. Como mínimo:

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

- **Prioridad MVP:** escritorio con ventana amplia, porque el editor de reglas y las gráficas requieren espacio.
- **Tableta:** consulta de proyectos, estado de ejecuciones y resultados; edición básica si la disposición lo permite.
- **Móvil:** consulta de estado y resultados; no se promete edición completa en el MVP.
- El layout no depende de un ancho fijo ni de arrastrar ventanas; se adapta con consultas de contenedor o recursos equivalentes.
- No se usa desplazamiento horizontal global para ocultar tablas mal diseñadas; se ofrecen vistas o desplazamiento local accesible.

## Decisiones de interfaz, alternativas y contrapartidas

### Alternativas

| Decisión | Alternativas | Recomendación | Contrapartida |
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

Antes de cerrar el MVP se propone:

- Probar el flujo completo con entre 3 y 5 personas del perfil objetivo, si es posible.
- Pedir que creen una planta, un controlador difuso, prueben una entrada y ejecuten una simulación.
- Registrar puntos de bloqueo, errores de terminología y tiempo aproximado por tarea.
- Revisar los resultados y corregir al menos los bloqueos críticos.
- No usar datos personales reales en las sesiones.

## Hitos y fases

1. **Mapa de flujos y wireframes de baja fidelidad** para proyecto, diseño difuso, prueba y resultado.
2. **Prototipo de interacción** de reglas y funciones de membresía con teclado.
3. **MVP de interfaz:** vistas mínimas conectadas a la API; estados vacíos, de error y de carga.
4. **Accesibilidad y responsive:** revisión WCAG, pruebas de teclado y lector de pantalla.
5. **Validación con usuarios:** sesiones moderadas y ajustes.
6. **Ampliaciones:** comparación de ejecuciones, análisis clásico, importación FIS y edición colaborativa, según prioridad.

## Tareas accionables

- Validar personas y escenarios con el usuario del proyecto.
- Acordar el mapa de navegación y los nombres en español.
- Diseñar wireframes de los cinco flujos principales.
- Definir el lenguaje de estados y errores de interfaz.
- Prototipar el editor de reglas y el editor de funciones de membresía para teclado.
- Especificar las alternativas textuales de las gráficas.
- Definir la política de guardado y de cambios sin guardar.
- Diseñar las vistas de ejecución en cola, ejecutando, fallo y éxito.
- Elegir librería de componentes y de gráficas con prueba de accesibilidad.
- Preparar una lista de verificación WCAG 2.2 AA por flujo.
- Realizar pruebas de usabilidad antes de añadir funciones fuera del MVP.

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| La edición de reglas se vuelve un editor de programación | Formularios estructurados; sintaxis libre fuera del MVP; validación guiada |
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
- Se ha probado el flujo con usuarios o, si no fue posible, se documenta la limitación y se compensa con revisión heurística.
- Las limitaciones del MVP son visibles y no se presentan como errores del usuario.

## Preguntas abiertas

1. ¿El público principal es estudiante, docente, investigador o una mezcla? ¿Qué nivel de conocimiento previo se asume?
2. ¿Se necesita edición completa en tableta o solo consulta?
3. ¿Se requiere idioma inglés además de español?
4. ¿Se desea un tema oscuro desde el MVP u otra preferencia visual?
5. ¿Qué nivel de comparación de resultados es prioritario después del MVP?
6. ¿Se alojará en una red institucional o en una máquina personal?
7. ¿Hay requisitos de marca, instituciones o accesibilidad adicionales?
