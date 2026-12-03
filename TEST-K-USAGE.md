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

## Límites observados

El módulo expone una función Python que recibe texto; no se observa una interfaz de línea de comandos, lectura de archivos, esquema JSON, recuperación de múltiples errores ni formato de salida serializado. Las ubicaciones se refieren a caracteres de la cadena decodificada, no a bytes UTF-8. La suite local comprueba casos representativos, pero el contrato no promete comportamiento adicional para entradas arbitrariamente profundas.

## Pendiente para una futura extensión

Cuando se acuerde la extensión, confirmar su interfaz de entrada y salida, si debe incluirse una CLI, y qué compatibilidad de diagnósticos se desea. Esta guía cubre solamente la API comprobable actual.
