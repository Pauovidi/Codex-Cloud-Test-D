# TEST-K · Auditoría funcional de validate_json

En la base `6c71c86cdf536362f32f1dc0fe989c694f4a85ab`, las 16 pruebas existentes pasaron. Las 9 pruebas independientes de esta rama también pasaron al invocar `validate_json(text)` desde su módulo público. Los dos hallazgos afectan a los diagnósticos de entradas rechazadas.

## Hallazgos y pendientes

| Gravedad | Evidencia observada en Python 3.12.14 | Propuesta |
| --- | --- | --- |
| Baja · Línea y columna con un retorno de carro aislado | Con el literal Python `"[0,\r]"`, el error de sintaxis queda en línea 1, columna 5, posición 4. Con `"[0,\rNaN]"` sucede lo mismo en la ruta de constantes. Un editor que trate CR como salto mostrará ambos errores en línea 2, columna 1. Con CRLF, ambos diagnósticos ya dan línea 2, columna 1, posición 5. | Acordar la convención de líneas. Si se quieren coordenadas de editor, calcularlas a partir del desplazamiento original contando CR, LF y CRLF y fijar ambos casos con pruebas. Si se mantienen las de Python, documentar que LF inicia línea. |
| Baja · Mensaje para un exponente incompleto | `1e+` devuelve `Extra data` en la posición 1. Para `[1e]`, el mensaje en la posición 2 es `Expecting ',' delimiter`. En ambos casos falta un dígito del exponente. | Si el diagnóstico debe guiar la corrección, identificar el exponente incompleto junto al carácter señalado y probar el mensaje tanto en la raíz como dentro de una lista. |

La elección sobre nombres de objeto duplicados sigue abierta. Como evidencia, `validate_json('{"a": 0, "a": 1}')` devuelve `None`. La función comprueba sintaxis. Si el consumidor necesita nombres únicos, conviene especificar esa condición por separado antes de fijarla en una prueba.

## Cobertura

La suite de base ya cubría valores escalares, estructuras anidadas, números largos, constantes no finitas y varios diagnósticos. Las nuevas pruebas comprueban formas numéricas válidas e incompletas en dos contextos, espacios permitidos y rechazados entre tokens, escapes Unicode, claves y separadores, texto sobrante después de CRLF y desplazamientos con un carácter fuera del plano básico. También comprueban que el validador localice la constante real después de nombres y valores entrecomillados y que señale el primer error cuando hay dos distintos.

## Reproducción

Checkout cloud `/workspace/Codex-Cloud-Test-D`, remoto `github.com/Pauovidi/Codex-Cloud-Test-D`. El estado inicial fue `## work`, limpio y en la base indicada. Se creó `test-k-audit` desde ese SHA. Comandos desde la raíz, con Python 3.12.14 y la biblioteca estándar:

| Momento | Comando | Pruebas | Salida |
| --- | --- | ---: | ---: |
| Antes de añadir pruebas | `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v` | 16 | 0 |
| Suite de auditoría aislada | `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_json_validator_audit` | 9 | 0 |
| Descubrimiento completo | `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v` | 25 | 0 |

Para comprobar el primer hallazgo desde la misma raíz:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -c 'from json_validator import validate_json; print(validate_json("[0,\r]"), validate_json("[0,\r\n]"), sep="\n")'
```

El alcance verificado es el módulo de la base en esta versión de Python. Los resultados de esta rama no incluyen cambios paralelos de otros agentes.
