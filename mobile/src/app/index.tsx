import { Redirect } from 'expo-router';
import { useAuth } from '@/lib/auth/AuthContext';
import LoadingState from '@/components/loading-state';

export default function Index() {
  const { isLoading, isAuthenticated } = useAuth();

  if (isLoading) return <LoadingState />;
  return <Redirect href={isAuthenticated ? '/settings' : '/login'} />;
}
