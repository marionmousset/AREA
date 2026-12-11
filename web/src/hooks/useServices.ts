import { useQuery } from '@tanstack/react-query'
import { apiClient } from '../api/client'

export function useServices() {
  return useQuery({
    queryKey: ['catalog'],
    queryFn: async () => {
      const { data, error } = await apiClient.GET('/api/v1/catalog')
      if (error) throw error
      return data
    },
  })
}