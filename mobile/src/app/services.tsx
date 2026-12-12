import { useEffect, useState } from 'react';
import { Alert, FlatList, Pressable, Text, View } from 'react-native';
import * as WebBrowser from 'expo-web-browser';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useTranslation } from 'react-i18next';
import { useAuthedApiClient } from '@/api/client';
import LoadingState from '@/components/loading-state';
import ErrorState from '@/components/error-state';
import EmptyState from '@/components/empty-state';
import { getErrorMessage } from '@/lib/errors';
import type { components } from '@area/api-client/schema';

type Service = components['schemas']['ServiceDescription'];

export default function ServicesScreen() {
  const api = useAuthedApiClient();
  const { t } = useTranslation();
  const [services, setServices] = useState<Service[]>([]);
  const [connected, setConnected] = useState<Set<string>>(new Set());
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);

  // Change de valeur à chaque « Réessayer » : relance l'effet.
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let cancelled = false; // évite de mettre à jour un écran déjà quitté

    Promise.all([api.GET('/about.json'), api.GET('/api/v1/subscriptions')])
      .then(([about, subs]) => {
        if (about.error) throw about.error;
        if (subs.error) throw subs.error;
        if (cancelled) return;
        setServices(about.data.services);
        setConnected(new Set(subs.data.filter((s) => s.connected).map((s) => s.service_id)));
      })
      .catch((e) => {
        if (!cancelled) setError(getErrorMessage(e, t));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [api, t, reloadKey]);

  const retry = () => {
    setLoading(true);
    setError(null);
    setReloadKey((k) => k + 1);
  };

  async function connect(serviceId: string) {
    setBusyId(serviceId);
    try {
      // Le serveur renvoie l'URL de la page de connexion du fournisseur.
      const { data, error } = await api.GET('/api/v1/subscriptions/{service_id}/authorize', {
        params: { path: { service_id: serviceId }, query: { format: 'json' } },
      });
      if (error) throw error;
      const { url } = data as unknown as { url: string };
      // Ouvre le navigateur ; il se ferme tout seul au retour sur mobile://services.
      await WebBrowser.openAuthSessionAsync(url, 'mobile://services');
      setReloadKey((k) => k + 1); // recharge l'état des connexions
    } catch (e) {
      Alert.alert(t('error'), getErrorMessage(e, t));
    } finally {
      setBusyId(null);
    }
  }

  async function disconnect(serviceId: string) {
    setBusyId(serviceId);
    try {
      const { error } = await api.DELETE('/api/v1/subscriptions/{service_id}', {
        params: { path: { service_id: serviceId } },
      });
      if (error) throw error;
      setReloadKey((k) => k + 1);
    } catch (e) {
      Alert.alert(t('error'), getErrorMessage(e, t));
    } finally {
      setBusyId(null);
    }
  }

  if (loading) return <LoadingState />;
  if (error) return <ErrorState message={error} onRetry={retry} />;
  if (services.length === 0) return <EmptyState title={t('services.empty')} />;

  return (
    <SafeAreaView className="flex-1 bg-background">
      <FlatList
        data={services}
        keyExtractor={(s) => s.id}
        contentContainerClassName="gap-3 p-4"
        renderItem={({ item }) => (
          <View className="rounded-md border border-border p-4">
            <Text className="text-lg font-semibold text-foreground">{item.id}</Text>
            <Text className="text-muted-foreground">
              {!item.oauth
                ? t('services.noAuthNeeded')
                : connected.has(item.id)
                  ? t('services.connected')
                  : t('services.notConnected')}
            </Text>
            {item.oauth && (
              <Pressable
                className="mt-3 h-11 items-center justify-center rounded-md bg-primary active:opacity-80 disabled:opacity-50"
                accessibilityRole="button"
                disabled={busyId === item.id}
                onPress={() => (connected.has(item.id) ? disconnect(item.id) : connect(item.id))}
              >
                <Text className="font-medium text-primary-foreground">
                  {connected.has(item.id) ? t('services.disconnect') : t('services.connect')}
                </Text>
              </Pressable>
            )}
          </View>
        )}
      />
    </SafeAreaView>
  );
}
