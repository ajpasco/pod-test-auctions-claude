import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { join, relative } from 'node:path'
import { test } from 'node:test'
import { fileURLToPath } from 'node:url'
import { categories, categoryIcons } from '../lib/categories.ts'

const web = fileURLToPath(new URL('..', import.meta.url))
const seven = ['Watches', 'Cameras', 'Design', 'Fashion', 'Cars', 'Music', 'Other']

test('the one list is the seven categories in order', () => {
  assert.deepEqual([...categories], seven)
})

test('each category has its own icon, as the mockup draws it', () => {
  assert.deepEqual(categoryIcons, {
    Watches: 'watch',
    Cameras: 'camera',
    Design: 'chair',
    Fashion: 'shirt',
    Cars: 'car',
    Music: 'note',
    Other: 'more',
  })
})

/** Type checks these files, each a module, against the front end's settings. Returns tsc's output. */
function typeCheck(files: Record<string, string>) {
  const folder = mkdtempSync(join(web, '.categories-check-'))
  try {
    for (const [name, text] of Object.entries(files)) writeFileSync(join(folder, name), text)
    writeFileSync(
      join(folder, 'tsconfig.json'),
      JSON.stringify({
        extends: relative(folder, join(web, 'tsconfig.json')),
        compilerOptions: { incremental: false, plugins: [] },
        include: Object.keys(files),
      }),
    )
    try {
      execFileSync(join(web, 'node_modules/.bin/tsc'), ['--noEmit', '-p', folder], { encoding: 'utf8' })
      return ''
    } catch (error) {
      return String((error as { stdout?: string }).stdout)
    }
  } finally {
    rmSync(folder, { recursive: true, force: true })
  }
}

test('a component with its own category list fails the type check', () => {
  const output = typeCheck({
    'old-names.tsx':
      "import { type Category } from '@/lib/categories'\n" +
      "export const mine = ['Watches', 'Furniture'] as const satisfies readonly Category[]\n",
    'missing-one.tsx':
      "import { everyCategory } from '@/lib/categories'\n" +
      "export const mine = everyCategory(['Watches', 'Cameras', 'Design', 'Cars', 'Music', 'Other'])\n",
    'extra-one.tsx':
      "import { everyCategory } from '@/lib/categories'\n" +
      "export const mine = everyCategory(['Watches', 'Cameras', 'Design', 'Fashion', 'Cars', 'Music', 'Other', 'Boats'])\n",
    'all-seven.tsx':
      "import { everyCategory } from '@/lib/categories'\n" +
      "export const mine = everyCategory(['Watches', 'Cameras', 'Design', 'Fashion', 'Cars', 'Music', 'Other'])\n",
  })
  assert.match(output, /old-names\.tsx/)
  assert.match(output, /missing-one\.tsx/)
  assert.match(output, /extra-one\.tsx/)
  // The check itself compiles: only the wrong lists fail.
  assert.doesNotMatch(output, /all-seven\.tsx/)
  assert.doesNotMatch(output, /lib\/categories\.ts/)
})
