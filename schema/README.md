# Workbook format

A workbook is a folder with one `workbook.json`. It holds a course of written exercises in any language the tablet font can show. [`workbook.schema.json`](workbook.schema.json) defines format 1. The [Spanish example](../examples/spanish-greetings/workbook.json) is a complete workbook.

```json
{
  "polyink": 1,
  "id": "es",
  "name": "Spanish",
  "native": "Español",
  "chapters": [
    {
      "title": "Greetings",
      "lessons": [
        {
          "id": "greetings-words",
          "type": "words",
          "title": "Hello and goodbye",
          "rows": [{ "write": "hola", "meaning": "hello", "say": "OH-lah" }]
        }
      ]
    }
  ]
}
```

## Lessons

Each row needs `write`, the exact text the learner writes, and its English `meaning`. `say` adds a pronunciation line and `note` adds a short hint.

| Type | The learner sees |
| --- | --- |
| `words` | One row per page, its meaning and pronunciation, then ruled lines with the word printed to trace. |
| `phrases` | A sheet of sentences, each with a band to trace and write it again. |
| `check` | A sheet of situations. Every row needs a `prompt`. The learner writes each answer from memory, then reveals it. A check must be the last lesson of its chapter. |

A lesson has from one to ten rows. Ids use lowercase letters, digits and hyphens. Ids that start with `reading-` are reserved.

## Keep saved work attached

The course `id` prefixes every save key, so it can never change. It must be 2 to 8 lowercase letters, and `ja` belongs to the built-in Japanese workbook. Within a course, ink and progress follow the lesson id, the row position and the `write` text. Once people use a lesson, add rows at the end and leave those three alone.

## Check and run a workbook

```sh
python3 tools/workbook.py examples/spanish-greetings
python3 tools/workbook.py --json examples/spanish-greetings
.venv/bin/python demo/study.py --workbook examples/spanish-greetings
```

The first command lists every problem it finds. The second prints the lessons the UI receives. Only the standard library is needed. The [demo guide](../demo/) covers the rest.

## Extend the format

An unknown field is an error, so a misspelt field is caught instead of ignored. To add a field or a lesson type, add it to the schema, then teach `compile_lesson` in [`tools/workbook.py`](../tools/workbook.py) what it becomes. The validator reads the schema itself and stops on any schema keyword it does not enforce, so the two cannot disagree. Raise `polyink` to 2 only when an existing workbook would change meaning.
