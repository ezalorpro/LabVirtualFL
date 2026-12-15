# 0001 · Producto local monousuario para la versión 1.0

- **Estado:** aprobada
- **Fecha:** 2026-12-15
- **Ámbito:** producto, seguridad, modelo de datos

## Contexto

El laboratorio original era una aplicación de escritorio sin cuentas. La reimaginación web puede instalarse en una máquina personal, en un aula o en un servidor institucional, pero el modelo de usuarios y el despliegue no estaban decididos. Incorporar autenticación, compartición y administración desde el inicio aumenta el alcance y obliga a diseñar antes de tiempo una política de acceso que aún no se conoce.

## Alternativas

1. **Multiusuario desde la versión 1.0:** cuentas, roles y compartición desde el primer día. Aumenta seguridad y pruebas, pero también el alcance y el tiempo hasta una entrega utilizable.
2. **Local monousuario en la versión 1.0, con migración posterior:** sin autenticación en la instalación local; el modelo de datos no impide añadir propietario y autorización más adelante.
3. **Local sin ninguna previsión multiusuario:** más simple, pero si se necesita más adelante obliga a rediseñar el modelo.

## Decisión

Se aprueba la alternativa 2. La versión 1.0 se instala y utiliza en modo local monousuario, sin cuentas ni compartición. El diseño evitará suponer que los datos son globales o inseparables de un único usuario, de modo que el modo servidor pueda incorporarse más adelante con una migración de esquema y autorización.

## Consecuencias

- La versión 1.0 no implementa registro, inicio de sesión ni permisos.
- La API no se expone por defecto a la red; exponerla exige autenticación y TLS.
- En una fase posterior se añadirán cuentas, propietario de proyectos, reglas de autorización y migración de datos.
- El alcance de la interfaz no incluye compartición ni administración de usuarios.
- El trabajo de multiusuario se planifica como evolución y no como deuda oculta.

## Referencias

- [Plan maestro](../plans/00-plan-maestro.md)
- [Persistencia y usuarios](../plans/04-persistencia-sqlite.md)
