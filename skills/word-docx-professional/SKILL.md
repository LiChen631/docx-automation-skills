---
name: word-docx-professional
description: >-
  Use whenever a .docx/.dotx must be read, analysed, edited, created, formatted or audited
  (academic papers, school assignments, Chinese official documents 公文, batch processing).
  Drives the local docxengine MCP (pure OOXML, no Word needed) and the office-word MCP
  (native Microsoft Word COM). Covers anchor-addressed surgical edits, tables, headers/footers,
  page numbers, TOC, comments, tracked changes, Chinese/Latin mixed typography, layout audit,
  and the copy-then-edit + validate + diff workflow. Load before touching a Word file.
---

# Word / DOCX professional workflow

Two local MCP servers are installed. Pick by need; both are free, offline, and never upload
the document anywhere.

| Server | Engine | Use it when |
| --- | --- | --- |
| `docxengine` | Pure OOXML in Python (no Word) | Default. Reading structure, surgical edits, tracked changes, comments, validation, batch work, servers without Word, or when Word must not be involved. |
| `office-word` | Native Word via COM | You need Word's own layout engine: real pagination, TOC/page fields evaluation, PDF export, PDF-quality rendering, or the doc is already open in Word. Requires Microsoft Word. |

## Hard rules

1. **Never edit the user's original file.** Copy it first (`Copy-Item -LiteralPath ...`), edit the copy, and report both paths. Exception: the user explicitly asks to edit in place.
2. **Never silently rebuild a document.** Prefer anchored, surgical edits. Do not round-trip the whole file through a new document.
3. **Never delete images, equations, comments or tracked changes you were not asked to touch.** If a tool cannot preserve an element, stop and report it.
4. **Verify after every structural change**: `docx_validate` plus a re-read; then a diff/compare. A tool returning `ok` is not proof the file is correct.
5. If a capability is missing, say so. Do not claim a modification happened because a tool accepted the call.

## Standard procedure

1. **Identify** – confirm the path is readable; `docx_open` gives `n_paragraphs`, `has_tracked_changes`, `has_comments`. Native: `word_get_document`.
2. **Analyse** – `docx_outline` (heading tree), `docx_read` (`response_format:"detailed"` for the anchor projection), `docx_table`/`word_get_tables`, `word_get_styles`, `word_get_page_setup`, `word_get_headers_footers`, `word_get_comments`, `word_get_revisions`.
3. **Plan** – list the exact anchors/objects to change and which formatting must survive. Choose the smallest edit set.
4. **Execute** – copy first, then edit the copy through the MCP.
5. **Verify** – `docx_validate`; re-read; compare before/after (text diff, table cell diff, image count, section/header counts); confirm original hash unchanged.
6. **Report** – output path, what changed, what could not be done, and any compatibility caveat.

## docxengine anchors (critical)

`docx_read` returns a Markdown projection where every block carries a stable anchor:

```
[P1#4596 H1] 中文排版测试文档
[T1 3×3 @after:P3#983b] | 项目 | 数值 | ...
```

- Paragraph anchor: `P12#e7f8`. Table anchor: `T1`.
- Always obtain anchors from `docx_read` / `docx_search`; never invent them.
- Every mutation returns the fresh anchor(s) it produced.
- `docx_format` props: `size` (pt), `bold`, `italic`, `color` (#RRGGBB), `alignment` (left/center/right/justify), `spacing` (line-spacing multiplier).

## Known limitations (measured, do not re-discover)

- **`docx_search` and `docx_replace` do NOT scan table cells.** A value inside a table returns 0 matches / `Text not found`. Use `docx_table {op:"set_cells"}` with `{ref:"B2"}` instead.
- `docx_media insert` needs the argument name **`image`** (not `source`).
- `docx_media insert` used to emit `wp:`/`r:` prefixes with no namespace binding, which made Word refuse the file. **Patched locally** (namespaces now declared on `wp:inline`). Keep the patch when upgrading docxengine.
- `docx_replace` needs both `old` and (optionally) `search`.
- docxengine's own defaults are 11pt/left/single-spacing. For Chinese thesis layout you must apply typography explicitly, or use `word_fix_layout` / `word_format_document`.

## Chinese typography baseline (thesis / 公文)

Apply via native Word when available (`word_format_document`, `word_audit_layout`) or `docx_format` per paragraph:

- Body: 宋体 for CJK, Times New Roman for Latin, 12pt (小四), justified, exact line spacing 20–22pt, first-line indent 2 characters.
- Headings: numbered, bold, consistent sizes; no decorative lines under the title.
- Page: A4, margins 2.54cm top/bottom and 3.17cm left/right (or per the template).
- Tables: header row repeat on page break, fixed layout, borders consistent.
- Figures: caption below, table caption above, in-text reference before each.
- Never let a symbol table split across pages without repeating the header.

## Tool quick map (docxengine)

| Goal | Tool |
| --- | --- |
| create from Markdown | `docx_create` |
| outline / read / search | `docx_outline`, `docx_read`, `docx_search` |
| rewrite one paragraph | `docx_edit_paragraph` |
| find-and-replace | `docx_replace` (body paragraphs only) |
| insert / delete | `docx_insert`, `docx_delete` |
| character & paragraph formatting | `docx_format` |
| tables | `docx_table` (create/set_cells/insert_row/merge/style) |
| styles | `docx_style` (list/define/apply) |
| page setup, header, footer | `docx_section` |
| TOC / page number fields | `docx_field` |
| comments | `docx_comment` |
| tracked changes | `docx_revision` (list/accept/reject) |
| images | `docx_media` (insert/extract/replace) |
| template merge | `docx_template_fill` |
| validate / repair | `docx_validate`, `docx_repair` |
| convert | `docx_convert` (md/html in-engine; pdf/png need a renderer) |
| save to a new path | copy the file, or `docx_save` |

## Native Word quick map (office-word)

`word_get_document`, `word_read_full_text`, `word_get_outline`, `word_get_tables`,
`word_get_images`, `word_get_styles`, `word_get_page_setup`, `word_get_headers_footers`,
`word_get_comments`, `word_get_revisions`, `word_create_document`, `word_edit_content`
(insert/replace/delete), `word_format_document`, `word_manage_tables`, `word_manage_images`,
`word_manage_comments`, `word_manage_structure` (toc/header/footer/page number/footnote),
`word_audit_layout`, `word_fix_layout`, `office_export_pdf`.

Closing a document is destructive and requires `confirm=<document name>`.

## Batch processing

Iterate files, always writing to a separate output directory, and emit a per-file report:

```python
# pseudo-loop; run each call through the MCP
for src in glob("in/*.docx"):
    dst = Path("out") / src.name
    shutil.copy2(src, dst)                  # original untouched
    anchors = read(dst)                     # locate targets
    replace(dst, ...)                       # edit the copy
    validate(dst)                           # gate
    report.append({"file": src.name, "ok": ..., "changed": [...]})
```

Never let one failing file abort the batch silently: record the error and continue.
