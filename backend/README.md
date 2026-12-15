# Backend de Laboratorio Virtual de Control con Lógica Difusa

Paquete Python del dominio difuso y de los esqueletos de servicios. El dominio
vive en `src/labvirtual/domain` y no depende de FastAPI, SQLAlchemy ni de
archivos. Las herramientas se ejecutan dentro del contenedor definido en
`../compose.yaml`; no se instalan en el host.
