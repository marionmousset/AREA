import { useTranslation } from 'react-i18next';
import { Text, View, Pressable } from 'react-native';

export default function ErrorState({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  const { t } = useTranslation();

  return (
    <View className="flex-1 items-center justify-center bg-background">
      <Text className="text-lg font-bold text-foreground">{t('error')}</Text>
      <Text className="mt-2 text-center text-destructive">{message}</Text>
      {onRetry && (
        <Pressable
          className="mt-4 rounded-md bg-primary px-4 py-2"
          onPress={onRetry}
          accessibilityRole="button"
        >
          <Text className="text-base font-medium text-primary-foreground">{t('retry')}</Text>
        </Pressable>
      )}
    </View>
  );
}
