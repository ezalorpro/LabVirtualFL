# Fase 3 · Pruebas de UI automatizadas

- **Estado:** implementadas y verificadas el 2026-12-16.
- **Tecnología:** Playwright 1.49.0 y `@axe-core/playwright` 4.10.0, dentro del contenedor de pruebas; no se instalan Node ni navegadores en el host.

## Infraestructura

- `frontend/package.json` y `frontend/pnpm-lock.yaml` fijan `@playwright/test@1.49.0` y `@axe-core/playwright@4.10.0` como dependencias de desarrollo.
- `frontend/Dockerfile` define el objetivo `e2e` sobre la imagen oficial `mcr.microsoft.com/playwright:v1.49.0`, que ya incluye Chromium y las dependencias del sistema; instala pnpm 12.29.0 e instala las dependencias del frontend con el lockfile.
- `compose.yaml` define el servicio `e2e` bajo el perfil `e2e`, con `depends_on` sobre `api` (sana), `worker` y `frontend` (sana), y `LABVIRTUAL_E2E_BASE_URL=http://frontend:5173`.
- `frontend/vite.config.ts` permite los hosts `frontend`, `localhost` y `127.0.0.1` para que el contenedor E2E acceda al servidor Vite por la red de Compose.
- `scripts/test-ui.sh` levanta el entorno, espera a que API y frontend respondan, construye la imagen `e2e`, ejecuta Playwright y detiene el entorno al terminar. Si la espera supera 60 intentos, falla con un mensaje explícito.
- `frontend/playwright.config.ts` usa un trabajador, reintentos desactivados por defecto, traza ante fallo y captura de pantalla ante fallo.

## Comandos

```sh
# Ejecutar toda la suite de UI (levanta y detiene el entorno)
./scripts/test-ui.sh

# Ejecutar solo un archivo o prueba
./scripts/test-ui.sh features.spec.ts
./scripts/test-ui.sh features.spec.ts -g "superficie"

# Equivalente manual si ya se está trabajando con el stack levantado
./scripts/compose.sh up -d --build
./scripts/compose.sh --profile e2e build e2e
./scripts/compose.sh --profile e2e run --rm --no-deps e2e pnpm exec playwright test
```

Desde el host, con el stack levantado, el frontend queda en `http://127.0.0.1:15173` y la API en `http://127.0.0.1:18080`.

## Cobertura automatizada

### `frontend/tests/e2e/features.spec.ts`

1. **Flujo de proyecto y cobertura funcional:**
   - crear proyecto desde la UI;
   - crear planta continua con retardo en segundos;
   - crear planta en espacio de estados;
   - discretizar la planta continua con ZOH y comprobar el aviso y la nueva planta;
   - ejecutar respuesta en frecuencia, guardar el análisis como «Bode E2E» y verlo en «Análisis guardados»;
   - crear un sistema Mamdani, editarlo, añadir una segunda entrada y actualizarlo;
   - importar por archivo un JSON heredado con vista previa, comprobar el informe de resolución 501 y confirmar la importación;
   - evaluar el sistema editado con sus dos entradas;
   - crear un controlador híbrido con la plantilla PID con saturación;
   - crear y encolar una simulación con actuador, esperar el estado `succeeded`, abrirla y comprobar la columna «Control aplicado».
2. **Superficie y comparación:**
   - preparar por API un proyecto con un sistema TSK de tres entradas, una planta discreta, un controlador difuso y dos simulaciones terminadas;
   - calcular desde la UI una superficie 2D con `e3` fija, comprobar entradas fijas, mapa de calor SVG accesible y tabla equivalente;
   - comparar las dos simulaciones terminadas, comprobar la gráfica de superposición;
   - descargar la comparación en JSON y CSV y verificar los nombres de archivo.

### `frontend/tests/e2e/accessibility.spec.ts`

- Crea un proyecto desde la UI, espera a que se muestre «Plantas» y ejecuta `axe-core` sobre la página completa con Playwright. La prueba falla si aparecen violaciones de impacto `moderate`, `serious` o `critical`.

## Resultado de la última ejecución

- **3 pruebas E2E superadas** en ~9 segundos sobre el stack de Compose con Podman sin root.
- La auditoría axe de la pantalla principal no reportó violaciones moderadas, graves ni críticas.
- Las pruebas no copian datos del legado: el JSON heredado se construye dentro de la prueba con estructura sintética mínima.

## Actualización de la Fase 4 (2026-12-17)

La Fase 4 amplió la suite sin cambiar su tecnología:

- se adaptó `features.spec.ts` a la navegación por secciones y se añadió la comprobación de que el estado de carga del detalle desaparece;
- se añadió `ui.spec.ts` para navegación, enlaces profundos, teclado, foco visible, enlace de salto, `prefers-reduced-motion` y estados de carga con rutas retardadas;
- `accessibility.spec.ts` audita las ocho secciones y una vista con resultado de Bode, no solo la pantalla inicial;
- `scripts/test-ui.sh` espera también a que Vite sirva `src/main.tsx` y `src/App.tsx` antes de lanzar Playwright.

Resultado de la ejecución de cierre de Fase 4: **6 pruebas E2E superadas**; tras las ampliaciones visuales posteriores fueron **10 pruebas E2E**, y con el rediseño Workbench IDE, Corte 3, Corte 4 y regresiones de revisión (ADR 0012) la suite vigente queda en **15 pruebas E2E superadas** sobre el stack Compose (temas oscuro y claro). Se añadió `helpers.ts` para abrir la aplicación y reintentar una recarga ante el arranque en frío de Vite. El detalle está en [docs/fase4-mejora-ui-ux.md](fase4-mejora-ui-ux.md).
