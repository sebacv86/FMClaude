# FMClaude

## Regla de oro

La fidelidad física y la independencia absoluta de la pelota tienen prioridad.
Jolt integra la pelota. Sus cambios de movimiento deben provenir de fuerzas
físicas y contactos. Nunca la pegues al jugador, corrijas su trayectoria para
cumplir una intención ni alteres su estado por posesión, animación o guion.
El controlador adapta el cuerpo a la pelota. Godot reproduce los resultados.

## Trabajo por tarea

1. Confirmá la raíz con `git rev-parse --show-toplevel` y revisá `git status -sb`.
   En esta máquina trabajá en `C:\GitRepo\FMClaude`. FMGPT es otro proyecto:
   se desarrolla por separado y nunca se modifica desde acá.
2. Antes de editar, creá una rama independiente `claude/<tarea>` desde
   `origin/main` actualizado, salvo que corresponda continuar una rama de
   trabajo o partir de otra base indicada por el usuario. Nunca edites,
   actualices, fusiones ni publiques en `main` sin autorización explícita.
3. Validá los cambios según su alcance. Revisá el diff y agregá al índice
   únicamente archivos de la tarea. Comprobá `git diff --cached --check`
   y revisá `git diff --cached` antes del commit.
4. Al finalizar una tarea validada con cambios, hacé automáticamente un
   commit descriptivo y push de la rama, sin pedir confirmación
   adicional. Confirmá primero que `git branch --show-current` devuelve la
   rama de la tarea. Usá `git push -u origin HEAD:refs/heads/<rama>` con
   su nombre completo y verificá el SHA remoto. Nunca fuerces el push.
5. Si falla una validación, investigá y corregí la causa antes de publicar.
   Informá cualquier bloqueo, las pruebas ejecutadas, la rama y el estado
   real del commit y del push. No mezcles otras tareas ni subas secretos,
   entornos locales, compilaciones o registros temporales.

## Desarrollo y validación

- La línea activa es `Enlace/` (rondo y 5 contra 5 en vivo). `Retorno/` es el duelo
  fuera de línea. Consultá los README de la raíz y de
  Retorno. Conservá `historia/` como referencia y `terceros/Jolt/` como
  dependencia. Los prototipos tienen verificadores y requisitos propios.
- Instalá `requirements.txt` en `.venv` y ejecutá `python -m pip check`.
  Corré `python verificar.py` dentro de Retorno para las tomas guardadas.
- Para cambios de simulación, compilá `play` en Release con CMake. Desde
  `salida/` ejecutá `python ../Retorno/jugadas.py <ruta-a-play.exe>` y
  `python ../Retorno/verificar.py`. La generación sobrescribe registros
  en el directorio actual. No regeneres sobre las referencias versionadas.
- Si cambia el visor, probá Godot con las tomas regeneradas y revisá la
  reproducción. El arranque sin ventana solo comprueba la carga.
- Para biodinámica, compará apoyos, deslizamiento del pie, continuidad de
  pelvis, longitudes, equilibrio y contactos antes y después. Agregá pruebas
  para los comportamientos nuevos. No relajes umbrales para ocultar fallos.
  Durante la caída y la incorporación actuales los botines están fuera de
  Jolt. Verificá la separación con la pelota en ese intervalo y distinguí
  las posturas asistidas de la dinámica simulada.
- Para el movimiento en vivo, corré las seis pruebas `prueba*.gd` de Enlace y
  `medir_movimiento.gd`, que mide el patinaje de los botines apoyados.
- Código y comentarios en inglés. Mensajes al usuario en español, cortos.
