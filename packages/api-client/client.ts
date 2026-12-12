import createClient from 'openapi-fetch'
import type { paths } from './schema.d.ts'

export type ApiClientOptions = {
  // The web client authenticates with an HttpOnly cookie and needs 'include'.
  // The mobile client sends a Bearer token and passes 'omit'.
  credentials?: RequestCredentials
}

export function createApiClient(baseUrl: string, { credentials = 'include' }: ApiClientOptions = {}) {
  return createClient<paths>({ baseUrl, credentials })
}
