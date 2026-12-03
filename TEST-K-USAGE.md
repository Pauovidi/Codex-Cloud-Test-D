# TEST-K: uso de `json_validator`

Esta guía describe el comportamiento que se puede comprobar en `json_validator.py` en la base actual. No requiere paquetes externos: el módulo usa la biblioteca estándar de Python.

## Contrato

Importa `validate_json(text)` para validar un documento JSON:

- Si el argumento es una cadena con un documento JSON válido, devuelve `None`.
- Si el argumento es una cadena inválida, devuelve un `ValidationError` con el primer diagnóstico del decodificador.
- Si el argumento no es una cadena, devuelve `ValidationError("Expected a string")`; sus campos de ubicación son `None`.
- `ValidationError` es una dataclass inmutable (`frozen=True`) con `message` y campos opcionales `line`, `column` y `position`.
- Las líneas y columnas son base 1. `position` es un desplazamiento de carácter base 0 en la cadena Python.
- Los enteros y números decimales válidos no se convierten a valores numéricos durante la validación. `NaN`, `Infinity` y `-Infinity` se rechazan porque no son constantes JSON.
- Si el parser alcanza su límite de recursión, el resultado es `ValidationError("JSON nesting exceeds the parser limit")`; no se fija públicamente una profundidad numérica.

El texto del diagnóstico procede de `json.JSONDecodeError` de la versión de Python instalada. No se debe asumir que la redacción de `message` será idéntica entre versiones de Python.

## Ejemplos

```python
from json_validator import ValidationError, validate_json

assert validate_json('{"nombre": "Pau", "activo": true}') is None

error = validate_json('{"nombre": }')
assert isinstance(error, ValidationError)
assert error.line == 1
assert error.column == 12
assert error.position == 11

assert validate_json(b"null") == ValidationError("Expected a string")
```

Para procesar el diagnóstico sin depender del texto del parser:

```python
error = validate_json("[1,]")
if error is None:
    print("JSON válido")
else:
    print(f"{error.line}:{error.column}: {error.message}")
```

## Ejecución sin instalación

Desde el directorio del repositorio, con Python 3:

```sh
python3 --version
python3 -c 'from json_validator import validate_json; print(validate_json("{\"ok\": true}"))'
```

La segunda orden imprime `None` cuando la entrada es válida. Para ejecutar la suite de pruebas existente sin instalar dependencias:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v
```

## Validación de archivos UTF-8

La extensión disponible en el commit `c2b5fb298c84399771bd8a53f2304cd7e43ebc4c` añade `validate_json_file(path: str | os.PathLike[str]) -> FileValidationResult`. Puedes pasar una ruta como cadena o como `pathlib.Path`. El archivo se lee como bytes y se decodifica con UTF-8 estricto; el texto decodificado se valida sin quitarle el BOM.

`FileValidationResult` es inmutable y contiene `status`, `error` y `byte_position`, además de la propiedad `is_valid`:

| Estado (`status.value`) | Significado | Diagnóstico |
| --- | --- | --- |
| `valid` | El archivo se pudo leer, decodificar y validar. | `error` y `byte_position` son `None`; `is_valid` es `True`. |
| `read_error` | No se pudo leer o abrir la ruta. | `error` contiene el mensaje; no hay coordenadas de texto. |
| `encoding_error` | Los bytes no son UTF-8 válido. | `error.message` contiene el motivo y `byte_position` es el desplazamiento base 0 del primer error de UTF-8. |
| `format_error` | El texto es UTF-8, pero no JSON válido. | `error` contiene el diagnóstico de `validate_json`, con coordenadas de texto base 1 para línea/columna y base 0 para posición; `byte_position` es `None`. |

Ejemplo:

```python
from pathlib import Path
from json_validator import validate_json_file

result = validate_json_file(Path("document.json"))
if result.is_valid:
    print("JSON válido")
elif result.status.value == "encoding_error":
    print(f"UTF-8 inválido desde el byte {result.byte_position}")
else:
    print(result.status.value, result.error)
```

Un BOM UTF-8 se decodifica como carácter U+FEFF y produce `format_error` (no se elimina automáticamente). Los errores de formato conservan las coordenadas del texto decodificado, incluso con finales de línea CRLF; no son desplazamientos de bytes.

## Interfaz de línea de comandos

Desde el directorio del repositorio, ejecuta el comando con un único argumento de ruta.

```sh
python -m json_validator documento.json
```

El comando escribe un único objeto JSON en la salida estándar, incluidos los errores de uso. Un archivo válido produce `{"status": "valid", "diagnostic": null}`. Para un error, `diagnostic` contiene `message`. Cuando hay coordenadas de texto, también incluye `line`, `column` y `position`. Un error de UTF-8 incluye `byte_position`. Se aplican las mismas bases de coordenadas que en la API de archivos.

| Estado | Código de salida |
| --- | --- |
| `valid` | `0` |
| `format_error` | `1` |
| `read_error`, `encoding_error` o `usage_error` | `2` |

## Límites observados

El módulo valida el formato JSON e informa el primer error. La profundidad máxima del parser depende de Python.
