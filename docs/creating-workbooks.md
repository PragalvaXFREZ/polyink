# Make a handwriting exercise

Use the [fractions workbook](../workbooks/fractions/workbook.json) for a short worked example or [Spanish greetings](../examples/spanish-greetings/workbook.json) for pronunciation guides. Both use [workbook format 1](../schema/workbook.schema.json). The Japanese starter has a separate generator for character diagrams and reading support.

## Try an edit

Set up the [demo](../demo/), then copy the fractions workbook to a new folder.

```sh
mkdir -p examples/my-first-workbook
cp workbooks/fractions/workbook.json examples/my-first-workbook/
```

In your copy, change the workbook ID to `shares` and its name to `Equal shares`. Give the checkpoint a new lesson ID. Replace its first row with this object.

```json
{
  "prompt": "Write one quarter in twelfths.",
  "write": "3/12",
  "meaning": "Multiply 1 and 4 by 3."
}
```

Check the file, then open it alongside Japanese.

```sh
.venv/bin/python tools/workbook.py examples/my-first-workbook
.venv/bin/python demo/study.py --workbook examples/my-first-workbook
```

Choose **Equal shares** during setup or in Profile. Open the checkpoint, write your answer, and tap the eye beside the first prompt. Only that answer should appear.

## Publish a workbook

Use a unique ID of two to eight lowercase letters. Japanese reserves `ja`. Keep the ID stable after you share the workbook. Use new lesson IDs if you change exercise meanings or order. Give the author and license in `credit`.

Use `words` for one item per page, `phrases` for several rows of practice, and `check` for hidden answers. End the chapter with the check. Each lesson takes one to ten rows.

Share the folder with its own README and license. A reader can load it with the same command. Only open workbooks from sources you trust. The current tablet trial loads the default Japanese export.
