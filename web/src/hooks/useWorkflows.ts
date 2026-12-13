import { useQuery } from '@tanstack/react-query'
import { apiClient } from '../api/client'

export function useWorkflows() {
    return useQuery({
        queryKey: ['workflows'],
        queryFn: async () => {
            const { data, error } = await apiClient.GET('/api/v1/workflows')
            if (error) throw error
            return data
        },
    })
}
