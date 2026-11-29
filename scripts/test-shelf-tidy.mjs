// Static checks for the reader shelf tidy: no Sefaria wording in the shelf descriptions and one Beit Yaakov shelf card.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {tidyShelf, SHELF_TIDY_MARKER} from './shelf-tidy.mjs';
const root = process.argv[2] || 'dist/library';
const html = fs.readFileSync(`${root}/index.html`, 'utf8');
const start = html.indexOf('const INFO = {');
assert(!/Sefaria/.test(html.slice(start, html.indexOf('\n};', start))), 'Sefaria wording left in the shelf descriptions');
assert(!html.includes('linked Sefaria sources'), 'Meshiv notice still names Sefaria');
assert.equal(html.split(SHELF_TIDY_MARKER).length, 2, 'One Beit Yaakov shelf card function');
assert(html.includes('${shelfCards(list)}'), 'Shelf uses the grouped cards');
assert(!html.includes('Lech Lecha · earlier study DOCX'), 'Lech Lecha labels restored');
assert.equal(tidyShelf(html), html, 'Tidy is stable');
assert(html.includes(`"Ne'ot Deshe": {d:'Rabbi Shmuel Dov Asher Leiner of Biskovitz, son of the Mei HaShiloach`), 'Ne\'ot Deshe description names its author');
console.log('Reader shelf tidy checks out.');
