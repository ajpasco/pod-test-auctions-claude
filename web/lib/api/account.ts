import { type Answer, call } from './client.ts'
import { deleteAccount as callDeleteAccount } from './generated/sdk.gen.ts'

/**
 * Deletes the signed-in person's account, from the browser. A refusal says why: a wrong password
 * (`wrong_password`, with the field's message) or something left to settle (`account_unsettled`).
 */
export function deleteAccount(password: string, csrfToken: string): Promise<Answer<null>> {
  return call(async (options) => {
    const { error, response } = await callDeleteAccount({
      ...options,
      headers: { 'X-CSRF-Token': csrfToken },
      body: { password },
    })
    // A 204 has no body, so its data is empty: it is still an answer.
    return { error, response, data: response?.ok ? null : undefined }
  })
}
