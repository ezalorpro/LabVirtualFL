# 0007 · Entorno contenedor desde el inicio con Docker o Podman

- **Estado:** aprobada
- **Fecha:** 2026-12-15
- **Ámbito:** entorno de desarrollo, operación, empaquetado

## Contexto

El proyecto necesita Python moderno, dependencias numéricas, Node, `uv`, `pnpm`, pruebas y herramientas de calidad. Instalar todo en cada máquina hace que aparezcan diferencias de versiones, binarios y permisos; el proyecto legado es un ejemplo de ese problema. El equipo dispone de Docker y Podman, y quiere usar el que esté disponible para montar la aplicación y trabajar con las mismas herramientas.

El plan anterior dejaba los contenedores como opcionales y proponía ejecutar el entorno directamente en el host. Eso no cumple el requisito de trabajo desde el inicio.

## Alternativas

1. **Herramientas en el host con contenedores opcionales:** menos requisitos en la máquina, pero dos caminos de entorno que mantener.
2. **Entorno contenedor desde la Fase 1, compatible con Docker y Podman:** el host solo necesita Git, un motor de contenedores y Compose; las herramientas viven en las imágenes.
3. **Devcontainer o Nix:** reproducibilidad fuerte, pero ata el flujo a una herramienta concreta y añade una dependencia que no se necesita para el alcance actual.

## Decisión

Se aprueba la alternativa 2:

- El desarrollo, las pruebas y la ejecución local se hacen con contenedores desde la Fase 1.
- Se admiten **Docker o Podman**, el que esté disponible. El proyecto no dependerá de una característica exclusiva de uno; la sesión registra el motor y la versión usados.
- El host solo necesita Git, el motor y soporte de Compose. Python, `uv`, Node, `pnpm`, pytest y las herramientas de calidad se ejecutan dentro de las imágenes.
- La definición usará `compose.yaml` y nombres estándar de imágenes/archivos (`Dockerfile`) para que ambos motores los consuman con el menor ajuste posible.
- Los servicios previstos son API, trabajador y frontend. SQLite y los artefactos se guardan en volúmenes persistentes; no se añade un contenedor de base de datos ni Redis.
- Los contenedores se ejecutan sin privilegios, sin el socket del motor montado y sin secretos en la imagen. Se prefiere Podman sin root cuando esté disponible.
- Las versiones base, dependencias y bloqueos se fijan dentro de las imágenes. El CI usa las mismas definiciones y, cuando sea posible, se verifica el otro motor en hitos.
- Los contenedores no cambian la arquitectura de dominio, la persistencia SQLite ni la separación API/trabajador.

## Consecuencias

- El onboarding requiere un motor de contenedores, pero no una instalación local de Python o Node.
- Desaparece la doble vía de ejecución "host o contenedor": el camino documentado será el contenedor.
- La primera construcción es más lenta y hay que cuidar cachés, tamaños de imagen y permisos de los volúmenes.
- Los datos persistentes se respaldan y restauran desde sus volúmenes; el procedimiento debe documentarse.
- Docker y Podman no son idénticos en todos sus detalles; se usarán funciones comunes y se documentará cualquier diferencia encontrada.
- El CI y las pruebas deben ejecutarse dentro de la imagen para que "funciona en mi máquina" deje de ser una variable.

## Referencias

- [Infraestructura y despliegue](../plans/07-infraestructura-despliegue-evolucion.md)
- [Arquitectura del backend](../plans/03-arquitectura-backend.md)
- [Persistencia SQLite](../plans/04-persistencia-sqlite.md)
- [ADR 0003: pila tecnológica](./0003-pila-tecnologica-y-ejecucion.md)
