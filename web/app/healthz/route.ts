import { connection } from 'next/server'

/** Answers when the front end can serve. The API's own /healthz checks the database. */
export async function GET() {
  await connection()
  return Response.json({ status: 'ok' })
}
