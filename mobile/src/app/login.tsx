import { useTranslation } from 'react-i18next';
import { useState } from 'react';
import { ActivityIndicator, Text, View, TextInput, Pressable, ScrollView } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Link, useRouter } from 'expo-router';
import { useAuth } from '@/lib/auth/AuthContext';
import { getErrorMessage } from '@/lib/errors';

export default function Login() {
  const { t } = useTranslation();
  const router = useRouter();
  const { login } = useAuth();
  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  function handleChangeIdentifier(text: string) {
    setIdentifier(text);
  }
  function handleChangePassword(text: string) {
    setPassword(text);
  }
  async function handleSubmit() {
    await login(identifier, password)
      .then(() => {
        setLoading(false);
        setError('');
        router.replace('/');
      })
      .catch((err: unknown) => {
        setLoading(false);
        setError(getErrorMessage(err, t));
      });
  }
  return (
    <SafeAreaView className="flex-1 bg-background">
      <ScrollView contentContainerClassName="flex-grow justify-center px-10 py-6">
        <View className="gap-5">
          <Text className="text-center text-2xl font-bold text-foreground">{t('login.title')}</Text>
          <View className="gap-1.5">
            <Text className="text-base text-muted-foreground">{t('login.email.label')}</Text>
            <TextInput
              className="h-12 w-full rounded-md border border-input bg-background px-4 text-base text-foreground focus:border-ring"
              placeholder={t('login.email.placeholder')}
              placeholderTextColor="hsl(208 12% 38%)"
              value={identifier}
              onChangeText={handleChangeIdentifier}
              autoCapitalize="none"
              autoCorrect={false}
              keyboardType="email-address"
            />
          </View>
          <View className="gap-1.5">
            <Text className="text-base text-muted-foreground">{t('login.password.label')}</Text>
            <TextInput
              className="h-12 w-full rounded-md border border-input bg-background px-4 text-base text-foreground focus:border-ring"
              placeholder={t('login.password.placeholder')}
              placeholderTextColor="hsl(208 12% 38%)"
              value={password}
              onChangeText={handleChangePassword}
              autoCapitalize="none"
              autoCorrect={false}
              secureTextEntry
            />
          </View>
          <Pressable
            className="mt-2 h-12 items-center justify-center rounded-md bg-primary px-4 active:opacity-80 disabled:opacity-50"
            onPress={handleSubmit}
            disabled={loading === true}
            accessibilityRole="button"
          >
            {loading === true ? (
              <ActivityIndicator color="hsl(76 35.5% 93.9%)" />
            ) : (
              <Text className="font-semibold text-primary-foreground">{t('login.button')}</Text>
            )}
          </Pressable>
          {loading === true && (
            <Text className="text-sm text-muted-foreground" accessibilityLiveRegion="polite">
              {t('settings.adress.loading')}
            </Text>
          )}
          {error !== '' && (
            <Text className="text-sm text-destructive" accessibilityLiveRegion="assertive">
              {t('settings.adress.unreachable')}
            </Text>
          )}
          <Link href="/register" asChild>
            <Pressable accessibilityRole="link">
              <Text className="text-center text-sm text-primary">{t('login.link')}</Text>
            </Pressable>
          </Link>
          <Link href="/settings" asChild>
            <Pressable accessibilityRole="link">
              <Text className="text-center text-sm text-primary">Changer de serveur</Text>
            </Pressable>
          </Link>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}
