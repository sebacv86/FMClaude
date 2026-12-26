# Distribución x64

Los dos lanzadores son plantillas del paquete portátil y van en la raíz de la distribución junto a Retorno, motor y python. Para trabajar desde Git seguí el README principal.

El paquete utiliza el ejecutable oficial de Godot 4.7.2 Standard x64 como motor/Godot.exe, la compilación Release de play.cpp como motor/play.exe y Python 3.12.10 embebido para Windows x64. En python/python312._pth deben figurar python312.zip, el directorio actual, packages, ../Retorno e import site, uno por línea. Instalá requirements.txt en python/packages con pip para Windows x64. El paquete incluye las licencias de los componentes distribuidos.

La compilación cruzada de play.exe usó LLVM-MinGW x64 UCRT con enlace estático, Ninja, C++20 y el parámetro de compilador `-include type_traits`. Al reconstruir con Visual Studio usá las instrucciones de la raíz.

`Simular.cmd --test` permite comprobar la generación y arrancar Godot en modo sin ventana. Las pruebas se registran en salida/pruebas.txt.
