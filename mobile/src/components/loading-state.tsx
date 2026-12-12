import { ActivityIndicator, Text, View } from 'react-native';
import { useTranslation } from 'react-i18next';
import { NAV_THEME } from '@/lib/theme';
import { useColorScheme } from 'nativewind';

export default function LoadingState({ message }: { message?: string }) {
  const { t } = useTranslation();
  const { colorScheme } = useColorScheme();
  const scheme = colorScheme === 'dark' ? 'dark' : 'light';

  return (
    <View className="flex-1 items-center justify-center bg-background">
      <ActivityIndicator size="large" color={NAV_THEME[scheme].colors.primary} />
      <Text className="mt-4 text-base text-foreground">{message ?? t('loading')}</Text>
    </View>
  );
}
