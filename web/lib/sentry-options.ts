/** What Sentry may collect, in the browser and on the server: no personal data (REQ-16 AC9). */
export const dataCollection = {
  userInfo: false,
  cookies: false,
  httpBodies: [],
  httpHeaders: { request: { allow: ['content-type', 'user-agent'] }, response: false },
  urlQueryParams: false,
}
