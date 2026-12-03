# TEST-G

- Directorio y raíz Git: `/workspace/Codex-Cloud-Test-D`
- Rama inicial: `work`
- Commit inicial: `15729b2ab6695d07ff84f11bbea7657df7671d6f`
- Rama de trabajo: `test-g-pipu`
- Remoto `origin` para lectura y escritura: `github.com/Pauovidi/Codex-Cloud-Test-D`
- Versión de Python: `Python 3.12.14`

## Comprobaciones

```sh
pwd -P
git rev-parse --show-toplevel
git status --short --branch
git branch --show-current
git rev-parse --verify HEAD
git worktree list --porcelain
git check-ref-format --branch test-g-pipu
git show-ref --verify --quiet refs/heads/test-g-pipu
git ls-files
git remote
git remote get-url --all origin
git remote get-url --all --push origin
GIT_TERMINAL_PROMPT=0 git ls-remote --symref origin HEAD refs/heads/test-g-pipu
git switch -c test-g-pipu 15729b2ab6695d07ff84f11bbea7657df7671d6f
python --version
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v
```

El checkout estaba limpio. `git show-ref` devolvió código 1 para la rama local solicitada y `git ls-remote` mostró `HEAD` en `main` sin coincidencia para `test-g-pipu`. Las salidas de las consultas al remoto se filtraron antes de mostrarlas.

## Pruebas

La primera ejecución corrió 15 pruebas en 0.004 s y devolvió código 1. Falló `test_excessive_nesting` porque el decodificador aceptó la profundidad elegida a partir de `sys.getrecursionlimit()`. La suite final comprueba el anidamiento con una entrada real y la respuesta a `RecursionError` con un error simulado del decodificador.

La ejecución final desde la raíz corrió 16 pruebas en 0.003 s y devolvió código 0.

```text
test_empty_containers_and_string (test_json_validator.JsonValidatorTests.test_empty_containers_and_string) ... ok
test_empty_document (test_json_validator.JsonValidatorTests.test_empty_document) ... ok
test_large_numbers (test_json_validator.JsonValidatorTests.test_large_numbers) ... ok
test_missing_value_coordinates (test_json_validator.JsonValidatorTests.test_missing_value_coordinates) ... ok
test_nested_array_with_unicode_and_whitespace (test_json_validator.JsonValidatorTests.test_nested_array_with_unicode_and_whitespace) ... ok
test_nested_arrays (test_json_validator.JsonValidatorTests.test_nested_arrays) ... ok
test_non_string_input (test_json_validator.JsonValidatorTests.test_non_string_input) ... ok
test_nonfinite_constant_after_escaped_string (test_json_validator.JsonValidatorTests.test_nonfinite_constant_after_escaped_string) ... ok
test_nonfinite_constants (test_json_validator.JsonValidatorTests.test_nonfinite_constants) ... ok
test_object (test_json_validator.JsonValidatorTests.test_object) ... ok
test_parser_recursion_error (test_json_validator.JsonValidatorTests.test_parser_recursion_error) ... ok
test_scalar_values (test_json_validator.JsonValidatorTests.test_scalar_values) ... ok
test_trailing_data_coordinates (test_json_validator.JsonValidatorTests.test_trailing_data_coordinates) ... ok
test_unescaped_control_character (test_json_validator.JsonValidatorTests.test_unescaped_control_character) ... ok
test_unterminated_string (test_json_validator.JsonValidatorTests.test_unterminated_string) ... ok
test_whitespace_only_document (test_json_validator.JsonValidatorTests.test_whitespace_only_document) ... ok

----------------------------------------------------------------------
Ran 16 tests in 0.003s

OK
Código de retorno: 0
```
