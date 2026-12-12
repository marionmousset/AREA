import { Redirect, Tabs, useRouter } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/lib/auth/AuthContext';
import LoadingState from '@/components/loading-state';

const labelOnly = {
  tabBarIcon: () => null,
  tabBarIconStyle: { display: 'none' as const },
  tabBarLabelStyle: { fontSize: 14 },
  tabBarItemStyle: { justifyContent: 'center' as const },
};

export default function TabsLayout() {
  const { t } = useTranslation();
  const router = useRouter();
  const { isLoading, isAuthenticated, logout } = useAuth();

  if (isLoading) return <LoadingState />;
  if (!isAuthenticated) return <Redirect href="/login" />;

  return (
    <Tabs screenOptions={{ headerShown: false, ...labelOnly }}>
      <Tabs.Screen name="services" options={{ title: t('tabs.services') }} />
      <Tabs.Screen name="preferences" options={{ title: t('tabs.settings') }} />
      <Tabs.Screen
        name="logout"
        options={{ title: t('tabs.logout') }}
        listeners={{
          tabPress: (e) => {
            e.preventDefault();
            logout().finally(() => router.replace('/login'));
          },
        }}
      />
    </Tabs>
  );
}
