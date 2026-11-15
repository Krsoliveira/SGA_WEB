const KEY = 'sga.access_token'
export const readAccessToken = () => sessionStorage.getItem(KEY)
export const writeAccessToken = (t: string) => sessionStorage.setItem(KEY, t)
export const clearAccessToken = () => sessionStorage.removeItem(KEY)