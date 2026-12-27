/** The address of a page of a profile's listings. The admin's ratings take `page`. */
export const listingsPage = (path: string, page: number) => (page === 1 ? path : `${path}?listings=${page}`)
