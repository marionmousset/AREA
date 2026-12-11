import { Text, View, Pressable } from 'react-native';

export default function EmptyState({
  title,
  description,
  actionLabel,
  onAction,
}: {
  title: string;
  description?: string;
  actionLabel?: string;
  onAction?: () => void;
}) {
  return (
    <View className="flex-1 items-center justify-center bg-background">
      <Text className="text-lg font-semibold text-foreground">{title}</Text>
      {description && <Text className="mt-2 text-center text-muted-foreground">{description}</Text>}
      {onAction && actionLabel && (
        <Pressable
          className="mt-4 rounded-md bg-primary px-4 py-2"
          onPress={onAction}
          accessibilityRole="button"
        >
          <Text className="text-base font-medium text-primary-foreground">{actionLabel}</Text>
        </Pressable>
      )}
    </View>
  );
}
