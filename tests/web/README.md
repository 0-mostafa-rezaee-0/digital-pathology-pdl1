# tests/web

JavaScript tests. `npm install && npm test` in this folder. Without `npm install` the page test is skipped and the rest still runs with `node --test`.

- `scoring.test.mjs`: same answers as Python, and every shipped case scores as published
- `table.test.mjs`: cell tables and made-up cases
- `page.test.mjs`: the real page in jsdom: editing, counting, detector, files. It checks behaviour, not layout

`page.test.mjs` is skipped here: it uses the IGNITE cases and detector weights, which are not in this repository.
