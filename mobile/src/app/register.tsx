import { useTranslation } from 'react-i18next';
import { useState } from 'react';
import { ActivityIndicator, Text, View, TextInput, Pressable, ScrollView } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Link } from 'expo-router';
import { AuthError, useAuth } from '@/lib/auth/AuthContext';

export default function Register() {
  const { t } = useTranslation();
  const { register } = useAuth();
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);

  function handleChangeUsername(text: string) {
    setUsername(text);
  }
  function handleChangeEmail(text: string) {
    setEmail(text);
  }
  function handleChangePassword(text: string) {
    setPassword(text);
  }
  async function handleSubmit() {
    setLoading(true);
    setError('');
    setSuccess(false);
    await register(username, email, password)
      .then(() => {
        setLoading(false);
        setSuccess(true);
      })
      .catch((err: AuthError) => {
        setLoading(false);
        if (err.code === 'INVALID_CREDENTIALS') {
          setError(t('register.error'));
        } else {
          setError(err.message);
        }
      });
  }
  return (
    <SafeAreaView className="flex-1 bg-background">
      <ScrollView contentContainerClassName="flex-grow justify-center px-10 py-6">
        <View className="gap-5">
          <Text className="text-2xl font-bold text-center text-foreground">{t('register.title')}</Text>
          <View className='gap-1.5'>
            <Text className="text-base text-muted-foreground">{t('register.email.label')}</Text>
            <TextInput
              className="w-full rounded-md border border-input bg-background h-12 px-4 text-base text-foreground focus:border-ring"
              placeholder={t('register.email.placeholder')}
              placeholderTextColor="hsl(208 12% 38%)"
              value={email}
              onChangeText={handleChangeEmail}
              autoCapitalize="none"
              autoCorrect={false}
              keyboardType="email-address"
            />
          </View>
          <View className='gap-1.5'>
            <Text className="text-base text-muted-foreground">{t('register.username.label')}</Text>
            <TextInput
              className="w-full rounded-md border border-input bg-background h-12 px-4 text-base text-foreground focus:border-ring"
              placeholder={t('register.username.placeholder')}
              placeholderTextColor="hsl(208 12% 38%)"
              value={username}
              onChangeText={handleChangeUsername}
              autoCapitalize="none"
              autoCorrect={false}
            />
          </View>
          <View className='gap-1.5'>
            <Text className="text-base text-muted-foreground">{t('register.password.label')}</Text>
            <TextInput
              className="w-full rounded-md border border-input bg-background h-12 px-4 text-base text-foreground focus:border-ring"
              placeholder={t('register.password.placeholder')}
              placeholderTextColor="hsl(208 12% 38%)"
              value={password}
              onChangeText={handleChangePassword}
              autoCapitalize="none"
              autoCorrect={false}
              secureTextEntry
            />
          </View>
          <Pressable
            className="items-center rounded-md bg-primary px-4 h-12 justify-center active:opacity-80 disabled:opacity-50 mt-2"
            onPress={handleSubmit}
            disabled={loading === true}
            accessibilityRole="button"
          >
            {loading === true ? (
              <ActivityIndicator color="hsl(76 35.5% 93.9%)" />
            ) : (
              <Text className="font-semibold text-primary-foreground">
                {t('register.button')}
              </Text>
            )}
          </Pressable>
          {loading === true && (
            <Text className="text-sm text-muted-foreground" accessibilityLiveRegion="polite">
              {t('settings.adress.loading')}
            </Text>
          )}
          {success && (
            <Text className="text-sm text-foreground" accessibilityLiveRegion="polite">
              {t('register.success')}
            </Text>
          )}
          {error !== '' && (
            <Text className="text-sm text-destructive" accessibilityLiveRegion="assertive">
              {error}
            </Text>
          )}
          <Link href="/login" asChild>
            <Pressable accessibilityRole="link">
              <Text className="text-sm text-primary text-center">{t('register.link')}</Text>
            </Pressable>
          </Link>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}
