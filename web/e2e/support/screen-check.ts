import { expect, type Page } from '@playwright/test'

/**
 * The check every visible story runs on each of its screens, at each width and in light and dark:
 * nothing scrolls sideways, every control is at least 44 pixels and has a name, and every text is
 * at least 4.5:1 against what is behind it. With a dialog open, it checks the dialog.
 *
 * It cannot see the colours of a photo, so look at text over one by eye.
 */
export async function checkScreen(page: Page) {
  expect(await screenProblems(page)).toEqual([])
}

/** What is wrong with the screen, one line for each problem. */
export function screenProblems(page: Page): Promise<string[]> {
  return page.evaluate(() => {
    type Colour = [red: number, green: number, blue: number, alpha: number]
    const problems: string[] = []
    const dialogs = document.querySelectorAll('dialog:modal')
    const root = dialogs[dialogs.length - 1] ?? document.body
    const elements = [root, ...root.querySelectorAll('*')].filter((element) =>
      element.checkVisibility({ visibilityProperty: true }),
    )
    const describe = (element: Element) =>
      `<${element.tagName.toLowerCase()}> "${(element.textContent || element.getAttribute('aria-label') || '').trim().slice(0, 40)}"`

    // Sideways scroll, of the page or of anything inside a dialog.
    const page = document.documentElement
    if (page.scrollWidth > page.clientWidth) {
      problems.push(`sideways scroll: ${page.scrollWidth} in ${page.clientWidth}`)
    }
    if (root !== document.body) {
      for (const element of elements) {
        const scrolls = /auto|scroll/.test(getComputedStyle(element).overflowX)
        if (scrolls && element.scrollWidth > element.clientWidth) {
          problems.push(`sideways scroll in the dialog: ${describe(element)}`)
        }
      }
    }

    // Controls: their size and name.
    const textOf = (node: Node): string => {
      if (node instanceof Text) return node.data
      if (!(node instanceof Element) || node.getAttribute('aria-hidden') === 'true') return ''
      const own = node.getAttribute('aria-label') ?? node.getAttribute('alt')
      return own ?? [...node.childNodes].map(textOf).join(' ')
    }
    const nameOf = (element: Element) => {
      const ids = element.getAttribute('aria-labelledby')?.split(/\s+/) ?? []
      const named = ids.map((id) => document.getElementById(id)).filter((found) => found !== null)
      const labels = 'labels' in element ? [...((element.labels as NodeList | null) ?? [])] : []
      const isField = element.matches('input, select, textarea')
      return (
        named.map(textOf).join(' ').trim() ||
        element.getAttribute('aria-label')?.trim() ||
        labels.map(textOf).join(' ').trim() ||
        (isField ? '' : textOf(element).trim()) ||
        element.getAttribute('title')?.trim()
      )
    }
    const controls =
      'a[href], button, input:not([type=hidden]), select, textarea, summary, [role=button], [tabindex="0"]'
    for (const element of elements.filter((each) => each.matches(controls))) {
      if (!nameOf(element)) problems.push(`no name: ${element.outerHTML.slice(0, 120)}`)
      // Choosing the label of a tick box, or of the pill around a search field, counts too.
      const label = element.matches('input')
        ? element.matches('[type=checkbox], [type=radio]')
          ? ((element as HTMLInputElement).labels?.[0] ?? null)
          : element.closest('label')
        : null
      const boxes = [element, ...(label ? [label] : [])].map((each) => each.getBoundingClientRect())
      const width = Math.max(...boxes.map((box) => box.width))
      const height = Math.max(...boxes.map((box) => box.height))
      if (width < 43.9 || height < 43.9) {
        problems.push(`target of ${Math.round(width)} by ${Math.round(height)}: ${describe(element)}`)
      }
    }
    for (const image of elements.filter((each) => each.matches('img, [role=img]'))) {
      const isDecoration = image.getAttribute('alt') === '' || image.closest('[aria-hidden=true]')
      if (!isDecoration && !nameOf(image)) problems.push(`no name: ${image.outerHTML.slice(0, 120)}`)
    }

    // Contrast of every text against the colours behind it. The browser turns any colour into RGB.
    const context = document.createElement('canvas').getContext('2d', { willReadFrequently: true })!
    const parse = (colour: string): Colour => {
      context.clearRect(0, 0, 1, 1)
      context.fillStyle = colour
      context.fillRect(0, 0, 1, 1)
      const [red, green, blue, alpha] = context.getImageData(0, 0, 1, 1).data
      return [red, green, blue, alpha / 255]
    }
    const over = (top: Colour, bottom: Colour): Colour => {
      const mix = (index: 0 | 1 | 2) => top[index] * top[3] + bottom[index] * (1 - top[3])
      return [mix(0), mix(1), mix(2), 1]
    }
    const opacityOf = (element: Element | null): number =>
      element ? Number(getComputedStyle(element).opacity) * opacityOf(element.parentElement) : 1
    const canvas = parse(getComputedStyle(document.body).backgroundColor)
    const behind = (element: Element | null): Colour => {
      if (!element) return over(canvas, [255, 255, 255, 1])
      const own = parse(getComputedStyle(element).backgroundColor)
      return own[3] === 1 ? own : over(own, behind(element.parentElement))
    }
    const luminance = (colour: Colour) => {
      const [red, green, blue] = colour.slice(0, 3).map((value) => {
        const part = value / 255
        return part <= 0.04045 ? part / 12.92 : ((part + 0.055) / 1.055) ** 2.4
      })
      return 0.2126 * red + 0.7152 * green + 0.0722 * blue
    }
    const checkText = (element: Element, colour: string, what: string) => {
      const background = behind(element)
      const [red, green, blue, alpha] = parse(colour)
      const text = over([red, green, blue, alpha * opacityOf(element)], background)
      const [light, dark] = [luminance(text), luminance(background)].sort((a, b) => b - a)
      const ratio = (light + 0.05) / (dark + 0.05)
      if (ratio < 4.5) problems.push(`contrast of ${Math.floor(ratio * 100) / 100}: ${what}`)
    }
    for (const element of elements) {
      const { color } = getComputedStyle(element)
      const isField = element.matches('input, textarea, select')
      const hasText = [...element.childNodes].some((node) => node instanceof Text && node.data.trim())
      if (isField || hasText) checkText(element, color, describe(element))
      if (element.matches('[placeholder]')) {
        checkText(element, getComputedStyle(element, '::placeholder').color, `placeholder of ${describe(element)}`)
      }
    }
    return problems
  })
}
