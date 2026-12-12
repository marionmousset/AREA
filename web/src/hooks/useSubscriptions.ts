import {  useQuery} from "@tanstack/react-query";
import { apiClient } from "../api/client";

export function useSubscriptions() {
    return useQuery({
        queryKey: ['subscriptions'],
        queryFn: async () => {
            const { data, error } = await apiClient.GET('/api/v1/subscriptions')
            if (error)
              throw error;
            return data;
        }
    })
}
