# reviewer · TRANSMISION-VIVA

- **Fecha:** 2026-11-30
- **Veredicto:** aprobado

# reviewer · TRANSMISION-VIVA (ronda 2)

## Criterios

1. **Inerte por defecto — cumplido.** `test_paper_wu_2025`, `test_habilidades` y `test_puerta_f1` son **idénticos a HEAD** (`git diff --numstat` vacío, no solo verdes). `report memoria --seed 42 --ticks 2000` → 106/106, `recuperacion 60/60`, `sustitucion:tradicion_roles_1` esperado 1711 / obtenido 1711 (estado `apagado`). La regresión que bloqueaba la ronda 1 no existe: no se movió ningún fixture.
2. **n/a sin denominador — cumplido.** Flag off seed 1: `ensenanza {eventos:0, fidelidad:null, perdida:null}`; `null`, no 0.0. `fidelidad`/`perdida` solo se publican en `a_json` (grep: un único punto de emisión) y `ablacion` solo usa conteos. README y `veredicto-lewis-laland-2012.md` dicen `n/a`; ninguno de los cuatro sitios del rechazo anterior conserva 0.0 sobre cero eventos.
3. **Volumen con el flag — cumplido, medido por mí** (calma, 1200 ticks): enseñanza 106/0.368, 105/0.267, 48/0.354; imitación de habilidad 22/15/6; canales íntegro/degradado/perdido idénticos a lo publicado (39/0/67, 28/0/77, 17/0/31).
4. **Crisis intacta — cumplido.** Seed 1, 900 ticks, crisis: flag on y flag off dan **el mismo bloque 8/0.375 (3/0/5)**, bytes iguales; `test_divergencia` (1,1) y `test_transmision_fidelidad` verdes.
5. **Lectura honesta — cumplido.** README y vault atribuyen el cambio a la enseñanza (n/a → 0.368/0.267/0.354) y dicen explícito que en imitación no cambia la fidelidad: aparece el canal de habilidad. No hay maquillaje del 0.999.
6. **Determinismo — cumplido.** Mis tres semillas reproducen las cifras del informe al dígito; `test_divergencia (1,1)`.

## Certeza
Certeza: 0.9
Alta porque todo lo que bloqueaba se comprobó ejecutando, no leyendo: A con diff contra HEAD y la fila de sustitución, B con las tres semillas en mi propia corrida, D con flag on/off byte-equivalentes. Bajé de 0.94 a 0.9 por dos cosas menores: el flag existe solo en `run` (no en `report`), y la feature queda opt-in, así que el default publicado sigue sin canal de enseñanza — es una decisión de diseño válida, pero deja el criterio cumplido "con el flag".
Bajaría si `report`/`F1` necesitaran el canal y el flag no llegara: no es el caso.

## Bloqueantes
(vacío — aprobado)

## No bloqueante
- El flag no existe en `report memoria` (solo `run`); correcto para no mover el benchmark publicado, pero quien lea `report --help` no descubre la feature.
- `test_la_calma_no_rompe_el_determinismo_por_semilla` compara dos corridas en el mismo proceso; el cruce de procesos lo aporta la reproducción manual, no el test.
- Mutaciones propias (5, árbol restaurado con sha256 idéntico): quitar `aprender` → 4 failed; quitar `_imitar` → 4 failed; quitar `_en_crisis` → 1 failed; ignorar el flag → 4 failed; publicar 0.0 sin denominador → 1 failed. Cada guardia cae por su test.
- `ruff check tribal tests` y `mypy tribal` limpios; los fallos repo-wide de `agents/`/`docs/` son preexistentes (el diff no los toca). `secrets scan`: 13 hallazgos, todos fixtures de `agents/tests/` preexistentes.
- README:731-741 sigue publicando 106/106 y es exacto con el default actual: no requería cambios porque la feature no es el default.

VEREDICTO REVIEWER: aprobado
Certeza: 0.9
