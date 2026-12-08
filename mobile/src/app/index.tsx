import { Link } from 'expo-router';
import { Text, View } from 'react-native';

export default function Index() {
  return (
    <View className="flex-1 items-center justify-center bg-background">
      <Link href="/settings" className="text-accent font-semibold">
        Settings
      </Link>
    </View>
  );
}