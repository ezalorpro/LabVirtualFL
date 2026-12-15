# Respaldo y restauración

- **Estado:** implementado y probado sobre SQLite y artefactos.
- **Formato:** archivo `.tar.gz` con `manifest.json`, `labvirtual.sqlite3` y `artifacts/`.
- **Alcance:** base SQLite y artefactos de resultados. No incluye el código ni las imágenes de contenedor.

El manifiesto declara la versión del formato (`format_version: 1`), fecha, versión de la aplicación, checksum y tamaño de la base, y la lista de artefactos con su ruta relativa, tamaño y SHA-256. La base se copia con la API de respaldo SQLite, de modo que el archivo resultante es consistente aunque exista WAL.

## Procedimiento

Detén API y trabajador antes de respaldar o restaurar; así no hay escrituras concurrentes sobre la base ni artefactos en movimiento. Los comandos se ejecutan en un contenedor de la aplicación con el volumen `labvirtual-data` montado:

```sh
./scripts/compose.sh down

# Crear respaldo por defecto en /data/backups/labvirtual-<fecha>.tar.gz
./scripts/compose.sh run --rm --no-deps api python -m labvirtual.backup create

# O indicar un archivo de destino dentro del volumen
./scripts/compose.sh run --rm --no-deps api python -m labvirtual.backup create \
  --output /data/backups/antes-de-cambios.tar.gz

# Restaurar; sin --force se niega a sobrescribir datos existentes
./scripts/compose.sh run --rm --no-deps api python -m labvirtual.backup restore \
  /data/backups/antes-de-cambios.tar.gz --force

./scripts/compose.sh up -d
```

El archivo queda dentro del volumen persistente. Para conservarlo fuera del equipo, cópialo del contenedor o del volumen con las herramientas del motor; no se incluye un script específico para cada motor.

## Garantías y rechazos

- La restauración valida el manifiesto, el checksum y el tamaño de la base y de cada artefacto; si algo no coincide, no toca el destino.
- La extracción usa `tarfile.extractall(filter="data")` y el manifiesto rechaza rutas absolutas o con `..`.
- Sin `--force`, el comando falla si ya existe una base o si el directorio de artefactos no está vacío.
- La restauración reemplaza la base, elimina los archivos `-wal`/`-shm` obsoletos y reconstruye el directorio de artefactos desde el respaldo.
- Un archivo ausente, un manifiesto ilegible o una versión de formato no soportada devuelven un error en español y código de salida 1.

## Evidencia

- `backend/tests/test_backup.py` comprueba el ciclo completo: base y artefacto originales, respaldo, cambios posteriores, rechazo sin `--force`, restauración forzada y verificación de que el proyecto y el artefacto vuelven al estado respaldado. También cubre el rechazo de un archivo sin manifiesto.
