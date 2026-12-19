import { connection } from 'next/server'
import { env } from '@/lib/env'

/** The commit being run, for bin/deployed-commit. */
export async function GET() {
  await connection()
  return Response.json({ commit: env().RELEASE_COMMIT })
}
