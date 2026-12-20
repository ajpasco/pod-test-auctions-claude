import type { PhotoIn } from './generated/types.gen.ts'

/** What to call a file's type. The API decides whether it may be added. */
export function photoType({ name, type }: File): PhotoIn['content_type'] {
  // Many browsers do not know an iPhone's photos, and some call them HEIF.
  const heic = type === 'image/heif' || (!type && /\.hei[cf]$/i.test(name))
  return (heic ? 'image/heic' : type) as PhotoIn['content_type']
}

/** Sends a file to its signed address, outside the API. False when it did not all arrive. */
export async function sendPhoto(address: string, file: File, type: string): Promise<boolean> {
  try {
    const { ok } = await fetch(address, {
      method: 'PUT',
      body: file,
      headers: { 'Content-Type': type },
      // Long enough for 10 MB on a slow phone.
      signal: AbortSignal.timeout(120_000),
    })
    return ok
  } catch {
    return false
  }
}
